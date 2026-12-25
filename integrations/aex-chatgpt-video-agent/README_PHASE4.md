# Phase 4 — AEX Production Orchestrator

## Delivered
A local, JSON-backed production workspace and seven additional MCP tools.

### Project lifecycle
`draft -> in_production -> awaiting_approval -> approved_for_generation`

### MCP tools added
- `aex_create_production_project`
- `aex_add_production_scene`
- `aex_save_scene_prompts`
- `aex_get_production_project`
- `aex_prepare_production_handoff`
- `aex_request_generation_approval`
- `aex_record_generation_approval`

The original four read-only AEX source tools remain.

## Workspace
By default, project JSON files are stored under the integration package's `workspaces/` directory (next to `aex_bridge/`).
Set `AEX_WORKSPACE_PATH` to an absolute local directory to change this location.

## Example workflow
1. Create a project.
2. Add scenes in story order.
3. Save image and video prompts for each scene.
4. Request the generation approval gate after all scenes have prompts.
5. Only after the user explicitly says to approve, record the exact phrase `APPROVE GENERATION`.
6. Export a handoff payload for a separate generation adapter.

## Important execution boundary
This phase does not generate images or video, call external APIs, execute FFmpeg, transfer assets, or publish. `approved_for_generation` records permission only; it does not mean generation started or succeeded.

No external provider is enabled. No spend, account creation, publishing, or AEX source modification occurs.

## Run
Install as in `README_PHASE2.md`. Then:
```bash
export AEX_REPOSITORY_PATH=/absolute/path/to/AEX-Universal-Video-Prompt-Library
export AEX_WORKSPACE_PATH=/absolute/path/to/aex-workspaces
python -m aex_bridge.server
```

For local HTTP mode, set `AEX_MCP_TRANSPORT=streamable-http`. The listener remains bound to loopback. See `README_PHASE3.md`; this is not a public ChatGPT endpoint.

## Tests
```bash
python -m unittest discover -s tests -v
```

## Orchestrator expansion (Phase 4.1)
The expanded workspace adds:
- Creative brief fields and story outline/script storage.
- Structured character and location references (descriptions/prompts only; no image generation).
- Production settings: aspect ratio, FPS, resolution, visual style, audio language.
- Per-scene image, video, audio, negative, and continuity prompt fields.
- Relative asset registry with path traversal rejection (registers paths only; does not copy/read/upload files).
- Scene-level and project-level quality-control records.
- Editing sequence, music direction, transition style, and notes.
- Full JSON production manifest export.

New MCP tools:
- `aex_update_production_brief`
- `aex_save_story`
- `aex_set_references`
- `aex_update_production_settings`
- `aex_register_scene_asset`
- `aex_set_scene_quality`
- `aex_set_project_quality`
- `aex_set_edit_plan`
- `aex_export_production_manifest`
- `aex_record_scene_status`

These are orchestration and metadata capabilities only. They do not generate media, inspect image/video content, execute an editor, invoke local models, call external providers, upload assets, or publish.
- Scene workflow status recording: `generated`, `ready_for_edit`, `editing`, `edited`, `qc_passed`, `needs_revision`, and `blocked`. These are recorded states supplied by an authorized workflow; the bridge does not perform those operations itself.


## Historical Phase 3 runtime verification note (Phase 4 snapshot)

The following records the local environment at the time of the original Phase 4 handoff; it is not the current CI result. At that point, the MCP SDK was unavailable because package-index access failed, so the protocol and HTTP tests were skipped. The historical snapshot reported `33 passed, 2 skipped`.

The current test inventory and CI workflow supersede the old filenames referenced in that snapshot. CI installs the pinned `mcp==2.4.1` dependency and runs the present suite, including `test_mcp_cli_stdio.py`, `test_mcp_http_live.py`, `test_mcp_lifecycle.py`, and the runtime tests.

No tunnel, public HTTP listener, external provider, AEX repository modification, or publishing action was performed in that historical local run.

## Workspace resource limits

The local workspace enforces bounded project records before JSON parsing and
before writing. A persisted project JSON file may not exceed 64 MiB, and a
project may contain at most 10,000 scenes. The scene ceiling matches the
existing 10,000-entry editing-sequence validation ceiling; these limits bound
metadata processing and do not imply that a project of that maximum size is
recommended for normal production use. Oversized or over-limit records are
rejected as invalid project data without being partially written.


Quality-control input limits are enforced before iteration and persistence:
each scene accepts at most 50 checks and 50 issues; project-level QC accepts at
most 100 checks and 100 issues. Over-limit lists are rejected rather than
silently truncated.
