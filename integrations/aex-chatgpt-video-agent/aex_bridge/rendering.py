"""Local FFmpeg assembly of generated AEX scene videos and optional audio."""
from __future__ import annotations

import shutil
import subprocess
import uuid
from pathlib import Path

from .production import InvalidProjectData, ProjectNotFound


class RenderingError(RuntimeError):
    """A local FFmpeg render failed."""


class FFmpegRenderer:
    def __init__(self, workspace):
        self.workspace = workspace
        self.root = workspace.root

    def _run(self, command: list[str]) -> None:
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=7200, check=False)
        except subprocess.TimeoutExpired as exc:
            raise RenderingError("FFmpeg render exceeded the 2-hour limit.") from exc
        if result.returncode != 0:
            raise RenderingError("FFmpeg failed: " + (result.stderr or "unknown error")[-2000:])

    @staticmethod
    def _concat_line(path: Path) -> str:
        return "file '" + str(path).replace("'", "'\\''") + "'"

    def render_project(self, project_id: str, width: int = 1280, height: int = 720, fps: int = 30) -> dict:
        for name, value, allowed in (
            ("width", width, range(320, 4097)),
            ("height", height, range(240, 4097)),
            ("fps", fps, range(12, 61)),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value not in allowed:
                raise InvalidProjectData(f"{name} is outside the supported range.")
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RenderingError("FFmpeg executable was not found on PATH.")
        project = self.workspace.get_project(project_id)
        scenes = {scene["scene_number"]: scene for scene in project["scenes"]}
        sequence = project.get("edit_plan", {}).get("sequence") or sorted(scenes)
        if not sequence:
            raise RenderingError("Project has no scenes to render.")
        clips, audio_tracks = [], []
        all_scenes_have_audio = True
        for number in sequence:
            scene = scenes.get(number)
            if scene is None:
                raise ProjectNotFound(f"Edit plan references missing scene {number}.")
            def locate(asset_type: str):
                assets = [asset for asset in scene.get("assets", []) if asset.get("type") == asset_type]
                if not assets:
                    return None
                candidate = (self.root / assets[-1]["path"]).resolve()
                if not candidate.is_relative_to(self.root) or not candidate.is_file():
                    raise RenderingError(f"Scene {number} {asset_type} asset is missing or outside the workspace.")
                return candidate
            clip = locate("video")
            if clip is None:
                raise RenderingError(f"Scene {number} has no registered generated video asset.")
            clips.append(clip)
            audio = locate("audio")
            if audio is None:
                all_scenes_have_audio = False
            else:
                audio_tracks.append(audio)
        export_dir = self.root / project_id / "exports"
        export_dir.mkdir(parents=True, exist_ok=True)
        output = export_dir / f"aex-final-{uuid.uuid4().hex[:12]}.mp4"
        silent_output = export_dir / f".silent-{uuid.uuid4().hex}.mp4"
        audio_output = export_dir / f".audio-{uuid.uuid4().hex}.m4a"
        filters, labels = [], []
        for index in range(len(clips)):
            label = f"v{index}"
            filters.append(
                f"[{index}:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,fps={fps},setsar=1,"
                f"format=yuv420p[{label}]"
            )
            labels.append(f"[{label}]")
        filters.append("".join(labels) + f"concat=n={len(clips)}:v=1:a=0[outv]")
        video_command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
        for clip in clips:
            video_command.extend(["-i", str(clip)])
        video_command.extend([
            "-filter_complex", ";".join(filters), "-map", "[outv]", "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-movflags", "+faststart", str(silent_output),
        ])
        try:
            self._run(video_command)
            audio_included = all_scenes_have_audio and len(audio_tracks) == len(clips)
            if audio_included:
                audio_filters, audio_labels = [], []
                audio_command = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
                for index, track in enumerate(audio_tracks):
                    audio_command.extend(["-i", str(track)])
                    label = f"a{index}"
                    audio_filters.append(
                        f"[{index}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[{label}]"
                    )
                    audio_labels.append(f"[{label}]")
                audio_filters.append("".join(audio_labels) + f"concat=n={len(audio_tracks)}:v=0:a=1[aout]")
                audio_command.extend(["-filter_complex", ";".join(audio_filters), "-map", "[aout]",
                                      "-c:a", "aac", "-b:a", "192k", str(audio_output)])
                self._run(audio_command)
                self._run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                           "-i", str(silent_output), "-i", str(audio_output),
                           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                           "-c:a", "aac", "-af", "apad", "-shortest", "-movflags", "+faststart", str(output)])
            else:
                silent_output.replace(output)
            if not output.is_file() or output.stat().st_size == 0:
                raise RenderingError("FFmpeg did not produce a non-empty MP4.")
        except Exception:
            output.unlink(missing_ok=True)
            raise
        finally:
            silent_output.unlink(missing_ok=True)
            audio_output.unlink(missing_ok=True)
        return {"project_id": project_id, "output": output.relative_to(self.root).as_posix(),
                "bytes": output.stat().st_size, "scene_count": len(clips), "width": width,
                "height": height, "fps": fps, "execution_status": "COMPLETED",
                "audio_status": "INCLUDED" if all_scenes_have_audio else "OMITTED_INCOMPLETE_SCENE_AUDIO"}
