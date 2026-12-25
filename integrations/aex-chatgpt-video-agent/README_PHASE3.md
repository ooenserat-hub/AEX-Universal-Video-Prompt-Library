# Phase 3 — Local Streamable HTTP and connection boundary

## What is implemented
- MCP can run in `stdio` mode (default).
- MCP can run in Streamable HTTP mode on `127.0.0.1:8765`.
- The HTTP listener is loopback-only and cannot be reached from the public internet by default.
- The original four AEX source-catalog tools remain read-only and use the Phase 1 source allowlist and integrity checks. Phase 4 adds separate local production-workspace tools.

## Run
Install dependencies and configure `AEX_REPOSITORY_PATH` as documented in `README_PHASE2.md`.

stdio:
```bash
python -m aex_bridge.server
```

Loopback HTTP:
```bash
# Linux/macOS
export AEX_MCP_TRANSPORT=streamable-http
export AEX_MCP_PORT=8765
python -m aex_bridge.server
```

Endpoint: `http://127.0.0.1:8765/mcp`

## Connecting to ChatGPT
ChatGPT web does not connect directly to a local stdio process or localhost URL. Supported custom MCP connections require a reachable HTTPS endpoint or a supported Secure MCP Tunnel. A tunnel is not automatically created by this project.

Before enabling any tunnel:
1. Verify that the user's ChatGPT account/workspace supports custom MCP connections.
2. Use only an OpenAI-supported Secure MCP Tunnel path or an approved HTTPS endpoint.
3. Keep the source tools read-only.
4. Review authentication, logs, network exposure, and data flow.
5. Test with MCP Inspector and then ChatGPT before treating the integration as connected.

No tunnel client, public reverse proxy, cloud host, account setup, or external service has been installed or configured here. No data has been transmitted outside the local environment.

## Git integrity correction
This release corrects the Git blob header to use the required NUL byte and adds a known-vector test matching Git's `hash-object` output. This is important because the previous Phase 1/2 test fixture reused the same flawed helper and therefore did not independently validate Git compatibility.

## Not implemented
- Secure MCP Tunnel setup.
- Public HTTPS deployment or OAuth.
- ChatGPT account connection.
- Image/video generation provider adapters.
- FFmpeg assembly, QC, export, or publishing.


## Runtime verification status (2026-12-25)
- Independent Git compatibility tests compare `git_blob_sha()` against the installed Git executable's `git hash-object --stdin` for empty, text, and binary payloads.
- The MCP protocol test and the live loopback Streamable HTTP test are present and automatically run when `mcp==2.4.1` is installed.
- In the current execution environment, installation was attempted but failed because DNS resolution for the package index was unavailable. Both MCP runtime tests therefore remain skipped; no live MCP runtime approval is claimed.
- The live HTTP test uses a temporary fixture repository and a random `127.0.0.1` port only. It does not require a tunnel, external endpoint, or AEX upstream checkout.