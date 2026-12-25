"""Deep structural validation for persisted AEX production project records.

This module validates metadata only. It never reads or executes referenced assets.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import PurePosixPath
from typing import Any

BRIEF_LIMITS = {
    "logline": 500,
    "synopsis": 5000,
    "audience": 300,
    "tone": 300,
    "creative_direction": 3000,
}
STORY_LIMITS = {"outline": 12000, "script": 30000}
MAX_PROJECT_SCENES = 10000

SETTING_LIMITS = {
    "aspect_ratio": 20, "fps": 20, "resolution": 40,
    "visual_style": 500, "audio_language": 60,
}
QUALITY_STATUSES = {"not_checked", "passed", "needs_revision", "blocked"}


def _object(value: Any, field: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object.")
    return value


def _list(value: Any, field: str, maximum: int) -> list:
    if not isinstance(value, list) or len(value) > maximum:
        raise ValueError(f"{field} must be a list with at most {maximum} entries.")
    return value


def _text(value: Any, field: str, maximum: int, *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field} must be non-empty text of at most {maximum} characters.")


def _nullable_text(value: Any, field: str, maximum: int) -> None:
    if value is not None:
        _text(value, field, maximum)


def _timestamp(value: Any, field: str) -> None:
    _text(value, field, 64)
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} must be an ISO 8601 timestamp.") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include a timezone.")


def _safe_relative_asset_path(value: Any, field: str) -> None:
    if value is None:
        return
    _text(value, field, 500)
    rel = PurePosixPath(value)
    has_windows_drive = len(value) >= 2 and value[0].isalpha() and value[1] == ":"
    if not rel.parts or rel.is_absolute() or has_windows_drive or ".." in rel.parts or "\\" in value:
        raise ValueError(f"{field} must be a safe relative POSIX path.")


def _string_list(value: Any, field: str, maximum_items: int) -> None:
    items = _list(value, field, maximum_items)
    for index, item in enumerate(items):
        _text(item, f"{field}[{index}]", 2000)


def _quality(value: Any, field: str, allowed: set[str], max_items: int) -> None:
    record = _object(value, field)
    if not isinstance(record.get("status"), str) or record["status"] not in allowed:
        raise ValueError(f"{field}.status is unsupported.")
    _string_list(record.get("checks"), f"{field}.checks", max_items)
    _string_list(record.get("issues"), f"{field}.issues", max_items)


def validate_project_record(data: dict[str, Any]) -> None:
    """Raise ValueError when a persisted project record is structurally unsafe."""
    _text(data.get("title"), "title", 180)
    if not isinstance(data.get("format"), str) or data["format"] not in {"vertical_short", "horizontal_video", "square_video", "custom"}:
        raise ValueError("format is unsupported.")
    _text(data.get("language"), "language", 60)
    _text(data.get("target_platform"), "target_platform", 80)
    duration = data.get("target_duration_seconds")
    if isinstance(duration, bool) or not isinstance(duration, int) or not 1 <= duration <= 3600:
        raise ValueError("target_duration_seconds must be an integer between 1 and 3600.")
    _timestamp(data.get("created_at"), "created_at")
    _timestamp(data.get("updated_at"), "updated_at")
    policy = _object(data.get("policy"), "policy")
    required_policy = {
        "aex_source_access": "READ_ONLY",
        "generation_execution": "NOT_CONNECTED",
        "external_provider": "DISABLED_BY_DEFAULT",
        "publishing": "REQUIRES_EXPLICIT_USER_APPROVAL",
    }
    for key, expected in required_policy.items():
        if policy.get(key) != expected:
            raise ValueError(f"policy.{key} violates the production safety boundary.")
    _object(data.get("brief"), "brief")
    for key, limit in BRIEF_LIMITS.items():
        _nullable_text(data["brief"].get(key), f"brief.{key}", limit)

    story = _object(data.get("story"), "story")
    _nullable_text(story.get("outline"), "story.outline", STORY_LIMITS["outline"])
    _nullable_text(story.get("script"), "story.script", STORY_LIMITS["script"])
    if not isinstance(story.get("review_status"), str) or story["review_status"] not in {"not_started", "draft", "in_review", "approved", "needs_revision"}:
        raise ValueError("story.review_status is unsupported.")

    refs = _object(data.get("references"), "references")
    for key in ("characters", "locations"):
        entries = _list(refs.get(key), f"references.{key}", 100)
        seen = set()
        for index, item in enumerate(entries):
            item = _object(item, f"references.{key}[{index}]")
            name = item.get("name")
            _text(name, f"references.{key}[{index}].name", 120)
            if name.casefold() in seen:
                raise ValueError(f"references.{key} contains duplicate names.")
            seen.add(name.casefold())
            _text(item.get("description"), f"references.{key}[{index}].description", 4000)
            _nullable_text(item.get("reference_prompt"), f"references.{key}[{index}].reference_prompt", 8000)
            _safe_relative_asset_path(item.get("asset_path"), f"references.{key}[{index}].asset_path")

    settings = _object(data.get("production_settings"), "production_settings")
    for key, limit in SETTING_LIMITS.items():
        _nullable_text(settings.get(key), f"production_settings.{key}", limit)

    scenes = _list(data.get("scenes"), "scenes", MAX_PROJECT_SCENES)
    scene_ids = set()
    asset_ids = set()
    for index, scene in enumerate(scenes):
        scene = _object(scene, f"scenes[{index}]")
        scene_id = scene.get("scene_id")
        _text(scene_id, f"scenes[{index}].scene_id", 64)
        if scene_id in scene_ids:
            raise ValueError("scenes contains duplicate scene_id values.")
        scene_ids.add(scene_id)
        _timestamp(scene.get("created_at"), f"scenes[{index}].created_at")
        _timestamp(scene.get("updated_at"), f"scenes[{index}].updated_at")
        _nullable_text(scene.get("status_note"), f"scenes[{index}].status_note", 1000)
        _text(scene.get("purpose"), f"scenes[{index}].purpose", 500)
        _text(scene.get("visual_description"), f"scenes[{index}].visual_description", 4000)
        duration = scene.get("estimated_duration_seconds")
        if isinstance(duration, bool) or not isinstance(duration, int) or not 1 <= duration <= 600:
            raise ValueError(f"scenes[{index}].estimated_duration_seconds is invalid.")
        for key, limit in (("image_prompt", 16000), ("video_prompt", 16000),
                           ("audio_prompt", 8000), ("negative_prompt", 8000),
                           ("continuity_notes", 4000)):
            _nullable_text(scene.get(key), f"scenes[{index}].{key}", limit)
        assets = _list(scene.get("assets"), f"scenes[{index}].assets", 500)
        for asset_index, asset in enumerate(assets):
            asset = _object(asset, f"scenes[{index}].assets[{asset_index}]")
            asset_id = asset.get("asset_id")
            _text(asset_id, f"scenes[{index}].assets[{asset_index}].asset_id", 64)
            if asset_id in asset_ids:
                raise ValueError("Project contains duplicate asset_id values.")
            asset_ids.add(asset_id)
            if not isinstance(asset.get("type"), str) or asset["type"] not in {"character_reference", "location_reference", "image", "video", "audio", "voiceover", "music", "thumbnail", "other"}:
                raise ValueError("Asset type is unsupported.")
            asset_path = asset.get("path")
            _text(asset_path, f"scenes[{index}].assets[{asset_index}].path", 500)
            _safe_relative_asset_path(asset_path, f"scenes[{index}].assets[{asset_index}].path")
            _text(asset.get("description", ""), "asset.description", 1000) if asset.get("description") else None
            _timestamp(asset.get("registered_at"), f"scenes[{index}].assets[{asset_index}].registered_at")
        _quality(scene.get("quality_control"), f"scenes[{index}].quality_control", QUALITY_STATUSES, 50)

    edit = _object(data.get("edit_plan"), "edit_plan")
    sequence = _list(edit.get("sequence"), "edit_plan.sequence", 10000)
    scene_numbers = {scene["scene_number"] for scene in data["scenes"]}
    if any(isinstance(number, bool) or not isinstance(number, int) for number in sequence):
        raise ValueError("edit_plan.sequence must contain integer scene numbers.")
    if len(sequence) != len(set(sequence)) or set(sequence) - scene_numbers:
        raise ValueError("edit_plan.sequence must contain unique existing scene numbers.")
    _nullable_text(edit.get("music_direction"), "edit_plan.music_direction", 2000)
    _nullable_text(edit.get("transition_style"), "edit_plan.transition_style", 500)
    _nullable_text(edit.get("notes"), "edit_plan.notes", 4000)
    _quality(data.get("quality_control"), "quality_control",
             {"not_started", "passed", "needs_revision", "blocked"}, 100)
