# AEX ChatGPT Video Agent — Phase 1

This is a separate, local-first Bridge project. It does not modify the upstream AEX repository.

## Phase 1 contents
- Engineering baseline specification.
- Read-only AEX source catalog.
- Allowlisted source manifest pinned to upstream commit `237f45213dd033309af1217c84637afed6c8b5df`.
- SHA verification for source files with verified Git blob IDs.
- Offline tests.

## Quick start
1. Clone the repository at the pinned source commit described in `README_PHASE2.md`.
2. Create a Python 3.11+ environment.
3. Run `python -m unittest discover -s tests -v`.
4. In your own integration code:

```python
from aex_bridge import SourceCatalog

catalog = SourceCatalog(
    repository_root="../AEX-Universal-Video-Prompt-Library",
    manifest_path="config/source_manifest.json",
)
print(catalog.source_info)
print(catalog.get_prompt("story_to_scenes")["content"])
```

The reader has no network client, no write API, no subprocess use, and no arbitrary code execution.


## Phase 2
See `README_PHASE2.md` for the read-only MCP server, setup, tests, and ChatGPT connection boundary.


## Phase 3
See `README_PHASE3.md` for loopback-only Streamable HTTP and the ChatGPT connection boundary.


## Phase 4
See `README_PHASE4.md` for the local production workspace and orchestration tools.

## Phase 5 — Local media generation
See README_PHASE5.md for the local ComfyUI image/video/audio generation engine, FFmpeg assembly, setup, security boundaries, and tests.
