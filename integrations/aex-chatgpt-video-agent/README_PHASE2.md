# AEX ChatGPT Video Agent — Phase 2 (Read-only MCP)

## What this phase delivers
A separate MCP server that exposes exactly four read-only tools:
- `aex_source_info`
- `aex_list_prompt_modules`
- `aex_get_prompt_module(prompt_id)`
- `aex_get_quality_rules`

The tools use the Phase 1 allowlisted source catalog. They do not accept arbitrary paths, execute source code, run shell commands, call GitHub, invoke generation providers, edit AEX, or publish content.

## Requirements
- Python 3.11+
- A local clone of `ooenserat-hub/AEX-Universal-Video-Prompt-Library`
- The exact source commit in `config/source_manifest.json`
- Python package `mcp==2.4.1`

## Setup
```bash
git clone https://github.com/ooenserat-hub/AEX-Universal-Video-Prompt-Library.git AEX-Universal-Video-Prompt-Library
git -C AEX-Universal-Video-Prompt-Library checkout 237f45213dd033309af1217c84637afed6c8b5df

python -m venv .venv
# Linux / macOS:
. .venv/bin/activate
# Windows PowerShell:
# .venv\\Scripts\\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -e .
```

Set `AEX_REPOSITORY_PATH` to the absolute path of the local AEX clone.
Set `AEX_SOURCE_MANIFEST` only if the manifest is not at `config/source_manifest.json`.

## Run locally over stdio
```bash
python -m aex_bridge.server
```
The process communicates over stdin/stdout. Do not print logs to stdout in custom code; stdio is the MCP transport.

## MCP client configuration example
Use the absolute Python executable and absolute project path:
```json
{
  "mcpServers": {
    "aex-video-agent": {
      "command": "/absolute/path/to/project/.venv/bin/python",
      "args": ["-m", "aex_bridge.server"],
      "env": {
        "AEX_REPOSITORY_PATH": "/absolute/path/to/AEX-Universal-Video-Prompt-Library"
      }
    }
  }
}
```
On Windows, use the virtual environment's `Scripts/python.exe`.

## Tests
```bash
python -m unittest discover -s tests -v
```
The standard-library workspace and catalog tests run offline. MCP runtime, stdio, HTTP, and lifecycle tests require the pinned `mcp==2.4.1` dependency (installed by the project CI workflow). The current suite exercises server construction, a real stdio subprocess handshake, a loopback Streamable HTTP client call, and listener cleanup.

## Connecting to ChatGPT
A local stdio server is not itself a ChatGPT web connection. Current ChatGPT custom MCP connections use a remote HTTPS MCP endpoint or a supported Secure MCP Tunnel. The server in this phase intentionally remains stdio-only and has no public listener or tunnel configuration. Do not expose it to the internet or deploy it as-is. A later secured transport phase must add authentication, authorization, request limits, and deployment review before ChatGPT web connection.

## Safety and approval boundaries
- AEX source remains read-only.
- No paid API, image/video generation, upload, publishing, or external asset transfer.
- No secrets are required by this phase.
- Automatic execution is not enabled for generation. This phase is a source-reading bridge only.

## CLI runtime verification

The CI suite includes `tests/test_mcp_cli_stdio.py`. It launches the actual
`python -m aex_bridge.server` command as a separate process using the stdio
transport, connects an MCP client, completes initialization, lists tools, and
calls `aex_source_info` against a temporary fixture manifest. The test checks
that only an empty temporary workspace directory is created. It does not use
the real AEX checkout, contact external services, generate media, or publish.


## Source reader resource limits

The source catalog bounds its UTF-8 JSON manifest to 1 MiB and 100 entries,
and each allowlisted source file read to 1 MiB. The current pinned manifest
contains 22 entries and its largest source file is substantially smaller than
that per-file ceiling. These limits are enforced before JSON parsing or source
integrity hashing.
