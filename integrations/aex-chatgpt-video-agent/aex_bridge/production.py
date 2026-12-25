"""Local production workspace and orchestration primitives.

This module manages project metadata and prompt handoffs only. It does not
generate media, invoke providers, execute commands, publish, or modify AEX.
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
import tempfile
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from .project_validation import MAX_PROJECT_SCENES, _safe_relative_asset_path, validate_project_record

MAX_PROJECT_FILE_BYTES = 64 * 1024 * 1024
PROJECT_SCHEMA = "AEX-PRODUCTION-PROJECT-V1"
PROJECT_ID_RE = re.compile(r"^[a-f0-9]{32}$")
SCENE_STATUSES = {"planned", "prompts_ready", "awaiting_approval", "approved_for_generation", "generated", "ready_for_edit", "editing", "edited", "qc_passed", "needs_revision", "blocked"}
PROJECT_STATUSES = {"draft", "in_production", "awaiting_approval", "approved_for_generation"}

class ProductionError(RuntimeError):
    """Base production workspace error."""

class ProjectNotFound(ProductionError):
    pass

class InvalidProjectData(ProductionError):
    pass

def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _clean_text(value: str, field: str, max_length: int = 12000) -> str:
    if not isinstance(value, str):
        raise InvalidProjectData(f"{field} must be text.")
    value = value.strip()
    if not value:
        raise InvalidProjectData(f"{field} cannot be empty.")
    if len(value) > max_length:
        raise InvalidProjectData(f"{field} exceeds {max_length} characters.")
    return value

def _workspace_locked(method):
    """Serialize complete workspace operations within one Python process."""
    from functools import wraps

    @wraps(method)
    def locked(self, *args, **kwargs):
        with self._lock:
            with self._process_lock():
                return method(self, *args, **kwargs)
    return locked


class ProductionWorkspace:
    """Stores JSON project records under one fixed local workspace directory."""

    def __init__(self, workspace_root: str | Path):
        self._lock = threading.RLock()
        self.root = Path(workspace_root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self._process_lock_path = self.root / ".aex_workspace_lock.sqlite3"

    @contextmanager
    def _process_lock(self):
        """Coordinate workspace operations across instances and local processes."""
        if self._process_lock_path.is_symlink():
            raise InvalidProjectData("Workspace process-lock database cannot be a symlink.")
        connection = None
        try:
            connection = sqlite3.connect(
                str(self._process_lock_path),
                timeout=30,
                isolation_level=None,
            )
            connection.execute("PRAGMA busy_timeout = 30000")
            connection.execute("BEGIN IMMEDIATE")
        except (OSError, sqlite3.Error) as exc:
            if connection is not None:
                connection.close()
            raise ProductionError("Could not acquire the local workspace process lock.") from exc

        try:
            yield
            connection.execute("COMMIT")
        except BaseException:
            try:
                connection.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            connection.close()

    def _project_path(self, project_id: str) -> Path:
        if not isinstance(project_id, str) or not PROJECT_ID_RE.fullmatch(project_id):
            raise InvalidProjectData("Invalid project_id.")
        path = (self.root / f"{project_id}.json").resolve()
        if not path.is_relative_to(self.root):
            raise InvalidProjectData("Project path escapes workspace.")
        return path

    def _read(self, project_id: str) -> dict[str, Any]:
        path = self._project_path(project_id)
        if not path.is_file():
            raise ProjectNotFound(f"Project not found: {project_id}")
        try:
            if path.stat().st_size > MAX_PROJECT_FILE_BYTES:
                raise InvalidProjectData("Project record exceeds the 64 MiB size limit.")
            # Bound the actual read as well as the stat check so a file that
            # grows between stat() and open() cannot cause an unbounded read.
            with path.open("rb") as stream:
                raw = stream.read(MAX_PROJECT_FILE_BYTES + 1)
            if len(raw) > MAX_PROJECT_FILE_BYTES:
                raise InvalidProjectData("Project record exceeds the 64 MiB size limit.")
            data = json.loads(raw.decode("utf-8"))
        except InvalidProjectData:
            raise
        except (json.JSONDecodeError, UnicodeDecodeError, RecursionError) as exc:
            raise InvalidProjectData("Project record is not valid UTF-8 JSON or exceeds the parser nesting limit.") from exc
        except OSError as exc:
            raise InvalidProjectData("Project record could not be read safely.") from exc

        if not isinstance(data, dict):
            raise InvalidProjectData("Project record must be a JSON object.")
        if data.get("schema") != PROJECT_SCHEMA or data.get("project_id") != project_id:
            raise InvalidProjectData("Project record schema or identity mismatch.")
        if not isinstance(data.get("status"), str) or data["status"] not in PROJECT_STATUSES:
            raise InvalidProjectData("Project record has an unsupported status.")

        approval = data.get("approval")
        if (not isinstance(approval, dict)
                or not isinstance(approval.get("generation"), bool)
                or approval.get("publishing") is not False):
            raise InvalidProjectData("Project approval record is malformed or violates policy.")
        scenes = data.get("scenes")
        if not isinstance(scenes, list):
            raise InvalidProjectData("Project scenes must be a list.")
        if len(scenes) > MAX_PROJECT_SCENES:
            raise InvalidProjectData(f"Project cannot contain more than {MAX_PROJECT_SCENES} scenes.")
        scene_numbers = set()
        for scene in scenes:
            if not isinstance(scene, dict):
                raise InvalidProjectData("Each scene record must be an object.")
            number = scene.get("scene_number")
            if isinstance(number, bool) or not isinstance(number, int) or number < 1:
                raise InvalidProjectData("Scene numbers must be positive integers.")
            if number in scene_numbers:
                raise InvalidProjectData("Project contains duplicate scene numbers.")
            scene_numbers.add(number)
            if not isinstance(scene.get("status"), str) or scene["status"] not in SCENE_STATUSES:
                raise InvalidProjectData("Scene record has an unsupported status.")

        if approval["generation"] != (data["status"] == "approved_for_generation"):
            raise InvalidProjectData("Generation approval flag and project status are inconsistent.")
        if not approval["generation"] and any(
                scene["status"] == "approved_for_generation" for scene in scenes):
            raise InvalidProjectData("Scene approval exists without project generation approval.")
        if data["status"] == "awaiting_approval" and (
                not scenes or any(scene["status"] != "awaiting_approval" for scene in scenes)):
            raise InvalidProjectData("Awaiting-approval project has inconsistent scene states.")
        if data["status"] == "approved_for_generation" and (
                not scenes or any(scene["status"] in {"planned", "prompts_ready", "awaiting_approval"}
                                   for scene in scenes)):
            raise InvalidProjectData("Approved project contains a scene that has not passed the approval gate.")
        if data["status"] != "awaiting_approval" and any(
                scene["status"] == "awaiting_approval" for scene in scenes):
            raise InvalidProjectData("Scene approval state exists outside the project approval gate.")
        try:
            validate_project_record(data)
        except ValueError as exc:
            raise InvalidProjectData(str(exc)) from exc
        return data

    def _write(self, project: dict[str, Any]) -> dict[str, Any]:
        path = self._project_path(project["project_id"])
        payload = json.dumps(project, ensure_ascii=False, indent=2).encode("utf-8")
        if len(payload) > MAX_PROJECT_FILE_BYTES:
            raise InvalidProjectData("Project record exceeds the 64 MiB size limit.")
        # Create a unique temporary file inside the workspace using exclusive
        # creation. A predictable ".json.tmp" path could be pre-planted as a
        # symlink and redirect the write outside the workspace.
        fd, temp_name = tempfile.mkstemp(
            prefix=f".{project['project_id']}.",
            suffix=".tmp",
            dir=self.root,
        )
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, path)
        finally:
            Path(temp_name).unlink(missing_ok=True)
        return project

    @staticmethod
    def _invalidate_generation_approval(project: dict[str, Any]) -> None:
        """Revoke approval when production inputs change after the approval gate."""
        if (project["status"] not in {"awaiting_approval", "approved_for_generation"}
                and not project["approval"]["generation"]):
            return
        now = _utc_now()
        project["approval"]["generation"] = False
        project["status"] = "in_production" if project["scenes"] else "draft"
        for scene in project["scenes"]:
            has_prompts = bool(scene.get("image_prompt") and scene.get("video_prompt"))
            scene["status"] = "prompts_ready" if has_prompts else "planned"
            scene.pop("status_note", None)
            scene["updated_at"] = now
        project["updated_at"] = now

    @_workspace_locked
    def create_project(
        self,
        title: str,
        format: str = "vertical_short",
        language: str = "English",
        target_platform: str = "unspecified",
        target_duration_seconds: int = 60,
    ) -> dict[str, Any]:
        title = _clean_text(title, "title", 180)
        language = _clean_text(language, "language", 60)
        target_platform = _clean_text(target_platform, "target_platform", 80)
        if not isinstance(format, str) or format not in {"vertical_short", "horizontal_video", "square_video", "custom"}:
            raise InvalidProjectData("Unsupported format.")
        if isinstance(target_duration_seconds, bool) or not isinstance(target_duration_seconds, int):
            raise InvalidProjectData("target_duration_seconds must be an integer.")
        if not 1 <= target_duration_seconds <= 3600:
            raise InvalidProjectData("target_duration_seconds must be between 1 and 3600.")
        now = _utc_now()
        project = {
            "schema": PROJECT_SCHEMA,
            "project_id": uuid.uuid4().hex,
            "title": title,
            "format": format,
            "language": language,
            "target_platform": target_platform,
            "target_duration_seconds": target_duration_seconds,
            "status": "draft",
            "approval": {"generation": False, "publishing": False},
            "brief": {"logline": None, "synopsis": None, "audience": None, "tone": None, "creative_direction": None},
            "story": {"outline": None, "script": None, "review_status": "not_started"},
            "references": {"characters": [], "locations": []},
            "production_settings": {"aspect_ratio": "9:16" if format == "vertical_short" else "16:9", "fps": None, "resolution": None, "visual_style": None, "audio_language": language},
            "scenes": [],
            "edit_plan": {"sequence": [], "music_direction": None, "transition_style": None, "notes": None},
            "quality_control": {"status": "not_started", "checks": [], "issues": []},
            "created_at": now,
            "updated_at": now,
            "policy": {
                "aex_source_access": "READ_ONLY",
                "generation_execution": "NOT_CONNECTED",
                "external_provider": "DISABLED_BY_DEFAULT",
                "publishing": "REQUIRES_EXPLICIT_USER_APPROVAL",
            },
        }
        return self._write(project)

    @_workspace_locked
    def add_scene(
        self,
        project_id: str,
        scene_number: int,
        purpose: str,
        visual_description: str,
        estimated_duration_seconds: int = 5,
    ) -> dict[str, Any]:
        project = self._read(project_id)
        if len(project["scenes"]) >= MAX_PROJECT_SCENES:
            raise InvalidProjectData(f"Project cannot contain more than {MAX_PROJECT_SCENES} scenes.")
        if isinstance(scene_number, bool) or not isinstance(scene_number, int) or scene_number < 1:
            raise InvalidProjectData("scene_number must be a positive integer.")
        if any(s["scene_number"] == scene_number for s in project["scenes"]):
            raise InvalidProjectData("scene_number already exists.")
        if isinstance(estimated_duration_seconds, bool) or not isinstance(estimated_duration_seconds, int):
            raise InvalidProjectData("estimated_duration_seconds must be an integer.")
        if not 1 <= estimated_duration_seconds <= 600:
            raise InvalidProjectData("estimated_duration_seconds must be between 1 and 600.")
        scene = {
            "scene_id": uuid.uuid4().hex,
            "scene_number": scene_number,
            "purpose": _clean_text(purpose, "purpose", 500),
            "visual_description": _clean_text(visual_description, "visual_description", 4000),
            "estimated_duration_seconds": estimated_duration_seconds,
            "image_prompt": None,
            "video_prompt": None,
            "audio_prompt": None,
            "negative_prompt": None,
            "continuity_notes": None,
            "status": "planned",
            "assets": [],
            "quality_control": {"status": "not_checked", "checks": [], "issues": []},
            "created_at": _utc_now(),
            "updated_at": _utc_now(),
        }
        project["scenes"].append(scene)
        project["scenes"].sort(key=lambda x: x["scene_number"])
        self._invalidate_generation_approval(project)
        project["status"] = "in_production"
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def save_scene_prompts(
        self, project_id: str, scene_number: int, image_prompt: str, video_prompt: str,
        audio_prompt: str | None = None, negative_prompt: str | None = None,
        continuity_notes: str | None = None,
    ) -> dict[str, Any]:
        project = self._read(project_id)
        scene = self._find_scene(project, scene_number)
        scene["image_prompt"] = _clean_text(image_prompt, "image_prompt", 16000)
        scene["video_prompt"] = _clean_text(video_prompt, "video_prompt", 16000)
        scene["audio_prompt"] = _clean_text(audio_prompt, "audio_prompt", 8000) if audio_prompt else None
        scene["negative_prompt"] = _clean_text(negative_prompt, "negative_prompt", 8000) if negative_prompt else None
        scene["continuity_notes"] = _clean_text(continuity_notes, "continuity_notes", 4000) if continuity_notes else None
        # Changing any prompt invalidates the previous generation approval.
        # Normalize every scene so no stale approved state survives revocation.
        now = _utc_now()
        for item in project["scenes"]:
            has_prompts = bool(item.get("image_prompt") and item.get("video_prompt"))
            item["status"] = "prompts_ready" if has_prompts else "planned"
            item.pop("status_note", None)
            item["updated_at"] = now
        project["status"] = "in_production"
        project["approval"]["generation"] = False
        project["updated_at"] = now
        return self._write(project)

    @_workspace_locked
    def update_brief(self, project_id: str, **fields: str) -> dict[str, Any]:
        allowed = {"logline": 500, "synopsis": 5000, "audience": 300, "tone": 300, "creative_direction": 3000}
        project = self._read(project_id)
        for key, value in fields.items():
            if key not in allowed:
                raise InvalidProjectData(f"Unsupported brief field: {key}")
            project["brief"][key] = _clean_text(value, key, allowed[key]) if value is not None else None
        if fields:
            self._invalidate_generation_approval(project)
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def save_story(self, project_id: str, outline: str, script: str) -> dict[str, Any]:
        project = self._read(project_id)
        project["story"] = {"outline": _clean_text(outline, "outline", 12000),
                             "script": _clean_text(script, "script", 30000),
                             "review_status": "draft"}
        self._invalidate_generation_approval(project)
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def set_references(self, project_id: str, characters: list[dict[str, str]],
                       locations: list[dict[str, str]]) -> dict[str, Any]:
        if not isinstance(characters, list) or not isinstance(locations, list):
            raise InvalidProjectData("characters and locations must be lists.")
        def clean_refs(items, label):
            if len(items) > 100:
                raise InvalidProjectData(f"Too many {label} references.")
            result, seen = [], set()
            for item in items:
                if not isinstance(item, dict):
                    raise InvalidProjectData(f"Each {label} reference must be an object.")
                name = _clean_text(item.get("name"), f"{label}.name", 120)
                if name.casefold() in seen:
                    raise InvalidProjectData(f"Duplicate {label} reference: {name}")
                seen.add(name.casefold())
                result.append({"name": name,
                    "description": _clean_text(item.get("description"), f"{label}.description", 4000),
                    "reference_prompt": _clean_text(item.get("reference_prompt"), f"{label}.reference_prompt", 8000) if item.get("reference_prompt") else None,
                    "asset_path": None})
            return result
        project = self._read(project_id)
        project["references"] = {"characters": clean_refs(characters, "character"),
                                  "locations": clean_refs(locations, "location")}
        self._invalidate_generation_approval(project)
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def update_production_settings(self, project_id: str, **fields: str) -> dict[str, Any]:
        allowed = {"aspect_ratio": 20, "fps": 20, "resolution": 40, "visual_style": 500, "audio_language": 60}
        project = self._read(project_id)
        for key, value in fields.items():
            if key not in allowed:
                raise InvalidProjectData(f"Unsupported production setting: {key}")
            project["production_settings"][key] = _clean_text(value, key, allowed[key]) if value is not None else None
        if fields:
            self._invalidate_generation_approval(project)
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def register_scene_asset(self, project_id: str, scene_number: int, asset_type: str,
                             relative_path: str, description: str = "") -> dict[str, Any]:
        allowed_types = {"character_reference", "location_reference", "image", "video", "audio", "voiceover", "music", "thumbnail", "other"}
        if not isinstance(asset_type, str) or asset_type not in allowed_types:
            raise InvalidProjectData("Unsupported asset_type.")
        relative_path = _clean_text(relative_path, "relative_path", 500)
        try:
            _safe_relative_asset_path(relative_path, "relative_path")
        except ValueError as exc:
            raise InvalidProjectData(str(exc)) from exc
        # Store paths in a platform-independent POSIX form after validation.
        rel = PurePosixPath(relative_path)
        project = self._read(project_id)
        scene = self._find_scene(project, scene_number)
        if len(scene["assets"]) >= 500:
            raise InvalidProjectData("A scene cannot contain more than 500 assets.")
        if not isinstance(description, str):
            raise InvalidProjectData("description must be text.")
        description = description.strip()[:1000]
        scene["assets"].append({"asset_id": uuid.uuid4().hex, "type": asset_type,
                                "path": rel.as_posix(), "description": description,
                                "registered_at": _utc_now()})
        self._invalidate_generation_approval(project)
        scene["updated_at"] = _utc_now()
        project["updated_at"] = _utc_now()
        return self._write(project)


    @_workspace_locked
    def register_generated_scene_asset(self, project_id: str, scene_number: int, asset_type: str,
                                       relative_path: str, description: str = "") -> dict[str, Any]:
        """Register an existing generated output without revoking its generation approval."""
        allowed_types = {"image", "video", "audio", "voiceover", "music", "thumbnail"}
        if not isinstance(asset_type, str) or asset_type not in allowed_types:
            raise InvalidProjectData("Unsupported generated asset_type.")
        relative_path = _clean_text(relative_path, "relative_path", 500)
        try:
            _safe_relative_asset_path(relative_path, "relative_path")
            rel = PurePosixPath(relative_path)
            asset_file = (self.root / rel.as_posix()).resolve(strict=True)
        except (ValueError, OSError) as exc:
            raise InvalidProjectData("Generated asset must exist inside the workspace.") from exc
        if not asset_file.is_relative_to(self.root) or not asset_file.is_file():
            raise InvalidProjectData("Generated asset must be a regular file inside the workspace.")
        project = self._read(project_id)
        if project["status"] != "approved_for_generation" or not project["approval"]["generation"]:
            raise InvalidProjectData("Generated assets require an approved project.")
        scene = self._find_scene(project, scene_number)
        if scene["status"] not in {"approved_for_generation", "generated"}:
            raise InvalidProjectData("Generated assets require an approved scene in its generation stage.")
        if len(scene["assets"]) >= 500:
            raise InvalidProjectData("A scene cannot contain more than 500 assets.")
        if not isinstance(description, str):
            raise InvalidProjectData("description must be text.")
        description = description.strip()[:1000]
        scene["assets"].append({"asset_id": uuid.uuid4().hex, "type": asset_type,
                                "path": rel.as_posix(), "description": description,
                                "registered_at": _utc_now()})
        scene["updated_at"] = _utc_now()
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def record_scene_status(self, project_id: str, scene_number: int, status: str, note: str | None = None) -> dict[str, Any]:
        if not isinstance(status, str) or status not in SCENE_STATUSES:
            raise InvalidProjectData(f"Unsupported scene status: {status}")
        if status in {"awaiting_approval", "approved_for_generation"}:
            raise InvalidProjectData(
                "Use the project-level approval workflow to set approval-gate scene states."
            )
        project = self._read(project_id)
        scene = self._find_scene(project, scene_number)
        if status in {"generated", "ready_for_edit", "editing", "edited", "qc_passed"} and not scene.get("assets"):
            raise InvalidProjectData("Register at least one scene asset before recording a post-generation status.")
        if status == "approved_for_generation" and not project["approval"].get("generation"):
            raise InvalidProjectData("Generation approval has not been recorded for this project.")
        scene["status"] = status
        scene["status_note"] = _clean_text(note, "status_note", 1000) if note else None
        scene["updated_at"] = _utc_now()
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def set_scene_quality(self, project_id: str, scene_number: int, status: str,
                          checks: list[str], issues: list[str]) -> dict[str, Any]:
        if not isinstance(status, str) or status not in {"not_checked", "passed", "needs_revision", "blocked"}:
            raise InvalidProjectData("Invalid scene quality status.")
        if (not isinstance(checks, list) or len(checks) > 50
                or not isinstance(issues, list) or len(issues) > 50
                or not all(isinstance(x, str) and x.strip() and len(x) <= 2000
                           for x in checks + issues)):
            raise InvalidProjectData(
                "Scene quality checks and issues must each contain at most 50 non-empty strings of at most 2000 characters."
            )
        project = self._read(project_id)
        scene = self._find_scene(project, scene_number)
        scene["quality_control"] = {"status": status, "checks": checks, "issues": issues}
        scene["updated_at"] = _utc_now()
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def set_project_quality(self, project_id: str, status: str,
                            checks: list[str], issues: list[str]) -> dict[str, Any]:
        if not isinstance(status, str) or status not in {"not_started", "passed", "needs_revision", "blocked"}:
            raise InvalidProjectData("Invalid project quality status.")
        if (not isinstance(checks, list) or len(checks) > 100
                or not isinstance(issues, list) or len(issues) > 100
                or not all(isinstance(x, str) and x.strip() and len(x) <= 2000
                           for x in checks + issues)):
            raise InvalidProjectData(
                "Project quality checks and issues must each contain at most 100 non-empty strings of at most 2000 characters."
            )
        project = self._read(project_id)
        project["quality_control"] = {"status": status, "checks": checks, "issues": issues}
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def set_edit_plan(self, project_id: str, sequence: list[int], music_direction: str | None = None,
                      transition_style: str | None = None, notes: str | None = None) -> dict[str, Any]:
        if (not isinstance(sequence, list) or len(sequence) > 10000
                or any(isinstance(n, bool) or not isinstance(n, int) for n in sequence)):
            raise InvalidProjectData("sequence must contain at most 10000 integer scene numbers.")
        project = self._read(project_id)
        known = {s["scene_number"] for s in project["scenes"]}
        if len(sequence) != len(set(sequence)) or set(sequence) - known:
            raise InvalidProjectData("Edit sequence must contain unique existing scene numbers.")
        project["edit_plan"] = {"sequence": sequence,
            "music_direction": _clean_text(music_direction, "music_direction", 2000) if music_direction else None,
            "transition_style": _clean_text(transition_style, "transition_style", 500) if transition_style else None,
            "notes": _clean_text(notes, "notes", 4000) if notes else None}
        self._invalidate_generation_approval(project)
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def build_production_manifest(self, project_id: str) -> dict[str, Any]:
        project = self._read(project_id)
        return {"manifest_schema": "AEX-PRODUCTION-MANIFEST-V2", "project": project,
                "execution": {"generation": "NOT_EXECUTED", "editing": "NOT_EXECUTED",
                              "external_provider": "DISABLED_BY_DEFAULT", "publishing": "NOT_AUTHORIZED"}}

    @_workspace_locked
    def mark_awaiting_approval(self, project_id: str) -> dict[str, Any]:
        project = self._read(project_id)
        if not project["scenes"]:
            raise InvalidProjectData("A project needs at least one scene.")
        incomplete = [s["scene_number"] for s in project["scenes"]
                      if s["status"] != "prompts_ready"]
        if incomplete:
            raise InvalidProjectData(f"All scenes need prompts first. Incomplete scenes: {incomplete}")
        project["status"] = "awaiting_approval"
        for scene in project["scenes"]:
            scene["status"] = "awaiting_approval"
        project["updated_at"] = _utc_now()
        return self._write(project)

    @_workspace_locked
    def approve_generation(self, project_id: str, approval_phrase: str) -> dict[str, Any]:
        if approval_phrase != "APPROVE GENERATION":
            raise InvalidProjectData("Explicit approval phrase must be exactly: APPROVE GENERATION")
        project = self._read(project_id)
        if project["status"] != "awaiting_approval":
            raise InvalidProjectData("Project is not awaiting generation approval.")
        project["approval"]["generation"] = True
        project["status"] = "approved_for_generation"
        for scene in project["scenes"]:
            scene["status"] = "approved_for_generation"
        project["updated_at"] = _utc_now()
        # This records permission only; it does not invoke a provider.
        return self._write(project)

    @_workspace_locked
    def get_project(self, project_id: str) -> dict[str, Any]:
        return self._read(project_id)

    @_workspace_locked
    def build_handoff(self, project_id: str) -> dict[str, Any]:
        project = self._read(project_id)
        return {
            "handoff_schema": "AEX-PRODUCTION-HANDOFF-V1",
            "project_id": project["project_id"],
            "title": project["title"],
            "format": project["format"],
            "language": project["language"],
            "target_platform": project["target_platform"],
            "target_duration_seconds": project["target_duration_seconds"],
            "scenes": [
                {
                    "scene_number": s["scene_number"],
                    "purpose": s["purpose"],
                    "visual_description": s["visual_description"],
                    "estimated_duration_seconds": s["estimated_duration_seconds"],
                    "image_prompt": s["image_prompt"],
                    "video_prompt": s["video_prompt"],
                    "audio_prompt": s.get("audio_prompt"),
                    "negative_prompt": s.get("negative_prompt"),
                    "continuity_notes": s.get("continuity_notes"),
                    "assets": s.get("assets", []),
                    "status": s["status"],
                } for s in project["scenes"]
            ],
            "generation_authorized": project["approval"]["generation"],
            "execution_status": "NOT_EXECUTED_BY_THIS_BRIDGE",
            "publishing_authorized": False,
        }

    @staticmethod
    def _find_scene(project: dict[str, Any], scene_number: int) -> dict[str, Any]:
        for scene in project["scenes"]:
            if scene["scene_number"] == scene_number:
                return scene
        raise ProjectNotFound(f"Scene not found: {scene_number}")