"""Local-first MCP server for AEX prompt and media production.

Default: stdio. Optional local HTTP: AEX_MCP_TRANSPORT=streamable-http.
HTTP binds to 127.0.0.1 only; it is not an internet-facing deployment.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from mcp.server import MCPServer
from mcp.types import ToolAnnotations

from .catalog import SourceCatalog
from .service import BridgeService
from .production import ProductionWorkspace
from .generation import LocalMediaGenerationEngine
from .rendering import FFmpegRenderer

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path(os.environ.get("AEX_SOURCE_MANIFEST", ROOT / "config" / "source_manifest.json"))

def build_service() -> BridgeService:
    repo_value = os.environ.get("AEX_REPOSITORY_PATH")
    if not repo_value:
        raise RuntimeError(
            "AEX_REPOSITORY_PATH is required and must point to a local AEX checkout "
            "at the pinned commit shown in config/source_manifest.json."
        )
    return BridgeService(SourceCatalog(repo_value, MANIFEST))

def create_server(service: BridgeService) -> MCPServer:
    workspace_root = Path(os.environ.get("AEX_WORKSPACE_PATH", ROOT / "workspaces"))
    workspace = ProductionWorkspace(workspace_root)
    generation_engine = LocalMediaGenerationEngine(workspace)
    renderer = FFmpegRenderer(workspace)
    server = MCPServer("AEX ChatGPT Video Agent — Local First")
    read_only = ToolAnnotations(read_only_hint=True, open_world_hint=False)

    @server.tool(
        title="Get AEX source information",
        description="Return the configured AEX repository, pinned commit, and read-only access mode.",
        annotations=read_only,
    )
    def aex_source_info() -> str:
        """Get AEX source repository and integrity baseline."""
        return json.dumps(service.source_info(), ensure_ascii=False, indent=2)

    @server.tool(
        title="List AEX prompt modules",
        description="List the ten allowlisted AEX production prompt modules and their integrity status.",
        annotations=read_only,
    )
    def aex_list_prompt_modules() -> str:
        """List available AEX prompt module IDs. Does not read arbitrary paths."""
        return json.dumps(service.list_prompt_modules(), ensure_ascii=False, indent=2)

    @server.tool(
        title="Read an AEX prompt module",
        description="Read one of the listed AEX prompt modules by prompt_id. Only allowlisted IDs are accepted.",
        annotations=read_only,
    )
    def aex_get_prompt_module(prompt_id: str) -> str:
        """Read a single allowlisted AEX prompt module."""
        return json.dumps(service.get_prompt_module(prompt_id), ensure_ascii=False, indent=2)

    @server.tool(
        title="Read AEX global quality rules",
        description="Read the pinned AEX global quality rules. This is a read-only source operation.",
        annotations=read_only,
    )
    def aex_get_quality_rules() -> str:
        """Read AEX global quality rules."""
        return json.dumps(service.get_quality_rules(), ensure_ascii=False, indent=2)


    @server.tool(
        title="Create AEX production project",
        description="Create a local production project record. Does not generate media or contact providers.",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False),
    )
    def aex_create_production_project(
        title: str,
        format: str = "vertical_short",
        language: str = "English",
        target_platform: str = "unspecified",
        target_duration_seconds: int = 60,
    ) -> str:
        """Create a local project workspace record."""
        result = workspace.create_project(title, format, language, target_platform, target_duration_seconds)
        return json.dumps(result, ensure_ascii=False, indent=2)

    @server.tool(
        title="Add scene to AEX production project",
        description="Add a planned scene to a local project. Scene numbers must be unique.",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False),
    )
    def aex_add_production_scene(
        project_id: str,
        scene_number: int,
        purpose: str,
        visual_description: str,
        estimated_duration_seconds: int = 5,
    ) -> str:
        """Add one planned scene."""
        result = workspace.add_scene(project_id, scene_number, purpose, visual_description, estimated_duration_seconds)
        return json.dumps(result, ensure_ascii=False, indent=2)

    @server.tool(
        title="Save AEX scene prompts",
        description="Save authored image and video prompts for one scene. No media is generated.",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False),
    )
    def aex_save_scene_prompts(
        project_id: str,
        scene_number: int,
        image_prompt: str,
        video_prompt: str,
        audio_prompt: str = "",
        negative_prompt: str = "",
        continuity_notes: str = "",
    ) -> str:
        """Save all scene prompt fields to the local project workspace."""
        result = workspace.save_scene_prompts(
            project_id,
            scene_number,
            image_prompt,
            video_prompt,
            audio_prompt or None,
            negative_prompt or None,
            continuity_notes or None,
        )
        return json.dumps(result, ensure_ascii=False, indent=2)

    @server.tool(
        title="Get AEX production project",
        description="Read a project and its scene statuses from the local workspace.",
        annotations=read_only,
    )
    def aex_get_production_project(project_id: str) -> str:
        """Read a project record."""
        return json.dumps(workspace.get_project(project_id), ensure_ascii=False, indent=2)

    @server.tool(
        title="Prepare AEX production handoff",
        description="Build a structured handoff payload for a separate generation engine. Does not execute it.",
        annotations=read_only,
    )
    def aex_prepare_production_handoff(project_id: str) -> str:
        """Prepare a generation handoff without invoking a provider."""
        return json.dumps(workspace.build_handoff(project_id), ensure_ascii=False, indent=2)

    @server.tool(
        title="Mark project awaiting generation approval",
        description="Set project to awaiting_approval only when every scene has image and video prompts.",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False),
    )
    def aex_request_generation_approval(project_id: str) -> str:
        """Move a fully prompted project to the human approval gate."""
        return json.dumps(workspace.mark_awaiting_approval(project_id), ensure_ascii=False, indent=2)

    @server.tool(
        title="Record explicit generation approval",
        description="Record the user's explicit approval phrase. This only records permission; it does not run generation.",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False),
    )
    def aex_record_generation_approval(project_id: str, approval_phrase: str) -> str:
        """Record explicit approval without launching a provider."""
        return json.dumps(workspace.approve_generation(project_id, approval_phrase), ensure_ascii=False, indent=2)

    @server.tool(title="Update production brief", description="Save logline, synopsis, audience, tone, and creative direction locally.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
    def aex_update_production_brief(project_id: str, logline: str = "", synopsis: str = "", audience: str = "", tone: str = "", creative_direction: str = "") -> str:
        """Update the creative brief; blank fields are ignored."""
        fields = {k: v for k, v in {"logline": logline, "synopsis": synopsis, "audience": audience, "tone": tone, "creative_direction": creative_direction}.items() if v}
        return json.dumps(workspace.update_brief(project_id, **fields), ensure_ascii=False, indent=2)

    @server.tool(title="Save story and script", description="Save the approved story outline and script draft in the local workspace.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
    def aex_save_story(project_id: str, outline: str, script: str) -> str:
        """Persist outline and script text."""
        return json.dumps(workspace.save_story(project_id, outline, script), ensure_ascii=False, indent=2)

    @server.tool(title="Set character and location references", description="Store character and location reference descriptions and prompts; no images are generated.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
    def aex_set_references(project_id: str, characters: list[dict[str, str]], locations: list[dict[str, str]]) -> str:
        """Store structured reference definitions."""
        return json.dumps(workspace.set_references(project_id, characters, locations), ensure_ascii=False, indent=2)

    @server.tool(title="Update production settings", description="Set aspect ratio, frame rate, resolution, visual style, and audio language.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
    def aex_update_production_settings(project_id: str, aspect_ratio: str = "", fps: str = "", resolution: str = "", visual_style: str = "", audio_language: str = "") -> str:
        """Save production format settings."""
        fields = {k: v for k, v in {"aspect_ratio": aspect_ratio, "fps": fps, "resolution": resolution, "visual_style": visual_style, "audio_language": audio_language}.items() if v}
        return json.dumps(workspace.update_production_settings(project_id, **fields), ensure_ascii=False, indent=2)

    @server.tool(title="Register production asset", description="Register a relative asset path against a scene. Does not upload, copy, or read the file.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False))
    def aex_register_scene_asset(project_id: str, scene_number: int, asset_type: str, relative_path: str, description: str = "") -> str:
        """Add an asset reference without touching the file itself."""
        return json.dumps(workspace.register_scene_asset(project_id, scene_number, asset_type, relative_path, description), ensure_ascii=False, indent=2)

    @server.tool(title="Record scene workflow status", description="Record a scene status such as generated, ready_for_edit, edited, qc_passed, needs_revision, or blocked. This is a status record only, not an execution action.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
    def aex_record_scene_status(project_id: str, scene_number: int, status: str, note: str = "") -> str:
        """Record a scene stage result supplied by an authorized workflow."""
        return json.dumps(workspace.record_scene_status(project_id, scene_number, status, note or None), ensure_ascii=False, indent=2)

    @server.tool(title="Set scene quality result", description="Record scene QC status, checks, and issues; no media inspection is performed by this metadata operation.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
    def aex_set_scene_quality(project_id: str, scene_number: int, status: str, checks: list[str], issues: list[str]) -> str:
        """Record a scene quality review."""
        return json.dumps(workspace.set_scene_quality(project_id, scene_number, status, checks, issues), ensure_ascii=False, indent=2)

    @server.tool(title="Set project quality result", description="Record final project QC status, checks, and issues.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
    def aex_set_project_quality(project_id: str, status: str, checks: list[str], issues: list[str]) -> str:
        """Record project-level quality checks."""
        return json.dumps(workspace.set_project_quality(project_id, status, checks, issues), ensure_ascii=False, indent=2)

    @server.tool(title="Set editing plan", description="Store ordered scene sequence, music direction, transitions, and editing notes.", annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False))
    def aex_set_edit_plan(project_id: str, sequence: list[int], music_direction: str = "", transition_style: str = "", notes: str = "") -> str:
        """Save an editorial plan only; does not run an editor."""
        return json.dumps(workspace.set_edit_plan(project_id, sequence, music_direction or None, transition_style or None, notes or None), ensure_ascii=False, indent=2)

    @server.tool(title="Export complete production manifest", description="Return a structured manifest of the complete project, assets, statuses, QC, and edit plan. No generation or editing is executed.", annotations=read_only)
    def aex_export_production_manifest(project_id: str) -> str:
        """Export the project manifest as JSON text."""
        return json.dumps(workspace.build_production_manifest(project_id), ensure_ascii=False, indent=2)

    @server.tool(
        title="Generate a local AEX scene asset",
        description="Execute an approved scene image, video, or audio workflow through local ComfyUI. Requires a local workflow JSON template and an approved project. No remote provider is contacted.",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False),
    )
    def aex_generate_scene_asset(project_id: str, scene_number: int, media_kind: str, workflow_name: str, timeout_seconds: int = 3600) -> str:
        """Generate and register a real media asset using a local ComfyUI instance."""
        return json.dumps(generation_engine.generate_scene_asset(project_id, scene_number, media_kind, workflow_name, timeout_seconds), ensure_ascii=False, indent=2)

    @server.tool(
        title="Render AEX project video",
        description="Assemble registered scene videos into a normalized MP4 using local FFmpeg. No upload or publishing occurs.",
        annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False),
    )
    def aex_render_project_video(project_id: str, width: int = 1280, height: int = 720, fps: int = 30) -> str:
        """Render the project's registered scene video assets into a local MP4."""
        return json.dumps(renderer.render_project(project_id, width, height, fps), ensure_ascii=False, indent=2)

    return server

def main() -> None:
    server = create_server(build_service())
    transport = os.environ.get("AEX_MCP_TRANSPORT", "stdio").strip().lower()
    if transport == "stdio":
        server.run()
    elif transport == "streamable-http":
        # Deliberately loopback-only. A separate reviewed tunnel is required for ChatGPT.
        port = int(os.environ.get("AEX_MCP_PORT", "8765"))
        if not 1024 <= port <= 65535:
            raise ValueError("AEX_MCP_PORT must be between 1024 and 65535.")
        server.run(transport="streamable-http", host="127.0.0.1", port=port)
    else:
        raise ValueError("AEX_MCP_TRANSPORT must be 'stdio' or 'streamable-http'.")

if __name__ == "__main__":
    main()