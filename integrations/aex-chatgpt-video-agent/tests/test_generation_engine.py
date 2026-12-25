"""Offline tests for local media generation and FFmpeg rendering."""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from aex_bridge.generation import ComfyUIClient, GenerationError, LocalMediaGenerationEngine
from aex_bridge.rendering import FFmpegRenderer, RenderingError
from aex_bridge.production import ProductionWorkspace


class FakeComfyHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length))
        self.server.workflow = payload["prompt"]
        self.server.media_kind = payload["prompt"].get("99", {}).get("inputs", {}).get("kind", "image")
        body = json.dumps({"prompt_id": "f1a7e000-0000-4000-8000-000000000001"}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path == "/redirect":
            self.send_response(302); self.send_header("Location", "http://example.com/"); self.end_headers()
        elif self.path == "/history/f1a7e000-0000-4000-8000-000000000001":
            kind = self.server.media_kind
            key, suffix = {"image": ("images", "png"), "video": ("videos", "mp4"), "audio": ("audio", "wav")}[kind]
            body = json.dumps({"f1a7e000-0000-4000-8000-000000000001": {"outputs": {"9": {key: [
                {"filename": "result." + suffix, "subfolder": "", "type": "output"}
            ]}}}}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path.startswith("/view?"):
            body = b"PNG-FIXTURE"
            self.send_response(200); self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body)
        else:
            self.send_error(404)

    def log_message(self, *args):
        pass


class FakeWorkspace:
    def __init__(self, root):
        self.root = Path(root)
        self.project = {"project_id": "a" * 32, "status": "approved_for_generation",
                        "approval": {"generation": True}, "edit_plan": {"sequence": [1]},
                        "scenes": [{"scene_number": 1, "status": "approved_for_generation",
                                    "image_prompt": "A cinematic test", "video_prompt": "Slow camera move",
                                    "audio_prompt": "Soft ambience", "negative_prompt": "text", "assets": []}]}
        self.registered = []
        self.statuses = []

    def get_project(self, project_id):
        return self.project

    def register_generated_scene_asset(self, project_id, scene_number, kind, path, description):
        self.registered.append((kind, path, description))
        self.project["scenes"][0]["assets"].append({"type": kind, "path": path})

    def record_scene_status(self, project_id, scene_number, status, note):
        self.statuses.append(status)
        self.project["scenes"][0]["status"] = status


class GenerationTests(unittest.TestCase):
    def test_rejects_remote_comfyui_host(self):
        with self.assertRaises(GenerationError):
            ComfyUIClient("http://example.com:8188")

    def test_local_comfyui_end_to_end_queues_and_downloads_asset(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeComfyHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); workflow_dir = root / "workflows"; workflow_dir.mkdir()
                (workflow_dir / "image.json").write_text(json.dumps({
                    "schema": "AEX-COMFYUI-WORKFLOW-V1", "media_kind": "image",
                    "workflow": {"6": {"inputs": {"text": "old"}}},
                    "bindings": {"positive_prompt": {"node_id": "6", "input": "text"}}
                }))
                workspace = FakeWorkspace(root)
                with patch.dict(os.environ, {"AEX_WORKFLOW_DIR": str(workflow_dir),
                    "AEX_COMFYUI_URL": f"http://127.0.0.1:{server.server_port}"}):
                    result = LocalMediaGenerationEngine(workspace).generate_scene_asset(
                        "a" * 32, 1, "image", "image", timeout_seconds=10)
                    self.assertEqual(len(workspace.registered), 1)
                    second = LocalMediaGenerationEngine(workspace).generate_scene_asset(
                        "a" * 32, 1, "image", "image", timeout_seconds=10)
                self.assertEqual(result["execution_status"], "COMPLETED")
                self.assertEqual(server.workflow["6"]["inputs"]["text"], "A cinematic test")
                self.assertEqual(workspace.statuses, ["generated", "generated"])
                self.assertEqual((root / workspace.registered[0][1]).read_bytes(), b"PNG-FIXTURE")
                # A single scene may generate multiple media assets sequentially.
                self.assertEqual(second["execution_status"], "COMPLETED")
                self.assertEqual(len(workspace.registered), 2)
        finally:
            server.shutdown(); thread.join(timeout=5); server.server_close()


    def test_local_comfyui_generates_video_and_audio_files(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeComfyHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); workflow_dir = root / "workflows"; workflow_dir.mkdir()
                for kind in ("video", "audio"):
                    (workflow_dir / (kind + ".json")).write_text(json.dumps({
                        "schema": "AEX-COMFYUI-WORKFLOW-V1", "media_kind": kind,
                        "workflow": {"6": {"inputs": {"text": "old"}}, "99": {"inputs": {"kind": kind}}},
                        "bindings": {"positive_prompt": {"node_id": "6", "input": "text"}}
                    }))
                workspace = FakeWorkspace(root)
                with patch.dict(os.environ, {"AEX_WORKFLOW_DIR": str(workflow_dir),
                    "AEX_COMFYUI_URL": f"http://127.0.0.1:{server.server_port}"}):
                    engine = LocalMediaGenerationEngine(workspace)
                    video = engine.generate_scene_asset("a" * 32, 1, "video", "video", timeout_seconds=10)
                    audio = engine.generate_scene_asset("a" * 32, 1, "audio", "audio", timeout_seconds=10)
                self.assertEqual(Path(video["assets"][0]["path"]).suffix, ".mp4")
                self.assertEqual(Path(audio["assets"][0]["path"]).suffix, ".wav")
                self.assertEqual([x[0] for x in workspace.registered], ["video", "audio"])
        finally:
            server.shutdown(); thread.join(timeout=5); server.server_close()

    def test_comfyui_redirects_are_rejected(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeComfyHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            client = ComfyUIClient(f"http://127.0.0.1:{server.server_port}")
            with self.assertRaises(GenerationError):
                client._json("GET", "/redirect")
        finally:
            server.shutdown(); thread.join(timeout=5); server.server_close()

    def test_generation_requires_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = FakeWorkspace(tmp); workspace.project["approval"]["generation"] = False
            with self.assertRaises(GenerationError):
                LocalMediaGenerationEngine(workspace).generate_scene_asset("a" * 32, 1, "image", "missing")


    def test_registering_generated_output_does_not_revoke_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            workspace = ProductionWorkspace(tmp)
            project = workspace.create_project("approval fixture")
            project_id = project["project_id"]
            workspace.add_scene(project_id, 1, "Opening", "A test scene")
            workspace.save_scene_prompts(project_id, 1, "Image prompt", "Video prompt")
            workspace.mark_awaiting_approval(project_id)
            workspace.approve_generation(project_id, "APPROVE GENERATION")
            generated = Path(tmp) / project_id / "assets" / "clip.mp4"
            generated.parent.mkdir(parents=True); generated.write_bytes(b"clip")
            workspace.register_generated_scene_asset(project_id, 1, "video", project_id + "/assets/clip.mp4", "Generated clip")
            saved = workspace.get_project(project_id)
            self.assertTrue(saved["approval"]["generation"])
            self.assertEqual(saved["status"], "approved_for_generation")


class RenderingTests(unittest.TestCase):
    def test_missing_ffmpeg_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("aex_bridge.rendering.shutil.which", return_value=None):
                with self.assertRaises(RenderingError):
                    FFmpegRenderer(FakeWorkspace(tmp)).render_project("a" * 32)


    def test_render_muxes_audio_when_every_scene_has_audio(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "clip.mp4").write_bytes(b"video")
            (root / "voice.wav").write_bytes(b"audio")
            workspace = FakeWorkspace(root)
            workspace.project["scenes"][0]["assets"] = [
                {"type": "video", "path": "clip.mp4"}, {"type": "audio", "path": "voice.wav"}
            ]
            calls = []
            def fake_run(command, **kwargs):
                calls.append(command)
                Path(command[-1]).write_bytes(b"render-fixture")
                return type("Result", (), {"returncode": 0, "stderr": ""})()
            with patch("aex_bridge.rendering.shutil.which", return_value="/usr/bin/ffmpeg"), \
                 patch("aex_bridge.rendering.subprocess.run", side_effect=fake_run):
                result = FFmpegRenderer(workspace).render_project("a" * 32)
            self.assertEqual(result["audio_status"], "INCLUDED")
            self.assertEqual(len(calls), 3)
            self.assertTrue((root / result["output"]).is_file())


    @unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg is not installed")
    def test_real_ffmpeg_two_scene_video_and_audio_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace = FakeWorkspace(root)
            workspace.project["edit_plan"]["sequence"] = [1, 2]
            workspace.project["scenes"].append({
                "scene_number": 2, "status": "approved_for_generation",
                "image_prompt": "second", "video_prompt": "second", "audio_prompt": "second",
                "negative_prompt": "", "assets": []
            })
            for number, frequency in ((1, 440), (2, 660)):
                video = root / f"scene{number}.mp4"
                audio = root / f"scene{number}.wav"
                subprocess.run([
                    shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=12:duration=1",
                    "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video)
                ], check=True, timeout=60)
                subprocess.run([
                    shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", f"sine=frequency={frequency}:duration=1",
                    "-c:a", "pcm_s16le", str(audio)
                ], check=True, timeout=60)
                workspace.project["scenes"][number - 1]["assets"] = [
                    {"type": "video", "path": video.name},
                    {"type": "audio", "path": audio.name},
                ]

            result = FFmpegRenderer(workspace).render_project(
                "a" * 32, width=320, height=240, fps=12
            )
            output = root / result["output"]
            self.assertTrue(output.is_file())
            self.assertGreater(output.stat().st_size, 1000)
            self.assertEqual(result["scene_count"], 2)
            self.assertEqual(result["audio_status"], "INCLUDED")
            decoded = subprocess.run([
                shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "error",
                "-i", str(output), "-f", "null", "-"
            ], capture_output=True, text=True, timeout=60)
            self.assertEqual(decoded.returncode, 0, decoded.stderr)
            if shutil.which("ffprobe"):
                probe = subprocess.run([
                    shutil.which("ffprobe"), "-v", "error", "-show_entries",
                    "format=duration", "-show_entries", "stream=codec_name",
                    "-of", "json", str(output)
                ], capture_output=True, text=True, timeout=30, check=True)
                metadata = json.loads(probe.stdout)
                self.assertEqual({stream["codec_name"] for stream in metadata["streams"]}, {"h264", "aac"})
                self.assertGreater(float(metadata["format"]["duration"]), 1.5)

    def test_render_writes_mp4_without_shell_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); clip = root / "clip.mp4"; clip.write_bytes(b"video")
            workspace = FakeWorkspace(root)
            workspace.project["scenes"][0]["assets"] = [{"type": "video", "path": "clip.mp4"}]
            def fake_run(command, **kwargs):
                Path(command[-1]).write_bytes(b"mp4-fixture")
                return type("Result", (), {"returncode": 0, "stderr": ""})()
            with patch("aex_bridge.rendering.shutil.which", return_value="/usr/bin/ffmpeg"), \
                 patch("aex_bridge.rendering.subprocess.run", side_effect=fake_run) as run:
                result = FFmpegRenderer(workspace).render_project("a" * 32)
            self.assertEqual(result["execution_status"], "COMPLETED")
            self.assertEqual((root / result["output"]).read_bytes(), b"mp4-fixture")
            self.assertNotIn("shell", run.call_args.kwargs)


if __name__ == "__main__":
    unittest.main()
