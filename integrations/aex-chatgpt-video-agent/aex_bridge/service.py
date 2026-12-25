"""Narrow read-only application service exposed through MCP."""
from __future__ import annotations

from typing import Any
from .catalog import SourceCatalog, SourcePathError

PROMPT_ROLES = (
    "story_to_scenes",
    "character_reference",
    "location_environment",
    "scene_image",
    "scene_video",
    "dialogue_voice",
    "sound_design",
    "video_editing",
    "model_specific",
    "quality_repair",
)

class BridgeService:
    def __init__(self, catalog: SourceCatalog):
        self.catalog = catalog

    def source_info(self) -> dict[str, str]:
        return self.catalog.source_info

    def list_prompt_modules(self) -> list[dict[str, Any]]:
        available = {item["role"]: item for item in self.catalog.list_files()}
        return [
            {
                "prompt_id": role,
                "path": available[role]["path"],
                "integrity": "PINNED" if available[role]["pinned"] else "UNPINNED",
            }
            for role in PROMPT_ROLES
            if role in available
        ]

    def get_prompt_module(self, prompt_id: str) -> dict[str, str]:
        if prompt_id not in PROMPT_ROLES:
            raise SourcePathError("Unknown prompt_id. Use a listed AEX prompt module.")
        return self.catalog.get_prompt(prompt_id)

    def get_quality_rules(self) -> dict[str, str]:
        return self.catalog.get_prompt("quality_rules")


    # Production workspace methods are local metadata operations only.
    def create_production_project(self, workspace, **kwargs):
        return workspace.create_project(**kwargs)

    def add_production_scene(self, workspace, **kwargs):
        return workspace.add_scene(**kwargs)

    def save_production_prompts(self, workspace, **kwargs):
        return workspace.save_scene_prompts(**kwargs)

    def get_production_project(self, workspace, project_id):
        return workspace.get_project(project_id)

    def prepare_production_handoff(self, workspace, project_id):
        return workspace.build_handoff(project_id)

    def request_generation_approval(self, workspace, project_id):
        return workspace.mark_awaiting_approval(project_id)

    def record_generation_approval(self, workspace, project_id, approval_phrase):
        return workspace.approve_generation(project_id, approval_phrase)