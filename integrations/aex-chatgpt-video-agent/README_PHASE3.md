# Phase 3 — Local Streamable HTTP and connection boundary

## What is implemented
- MCP can run in `stdio` mode (default).
- MCP can run in Streamable HTTP mode on `127.0.0.1:8765`.
- The HTTP listener is explicitly bound to loopback; this is not a public deployment.
- The original four AEX source-catalog tools remain read-only and use the Phase 1 source allowlist and integrity checks. Phase 4 adds separate local production-workspace tools.
- Automated tests verify MCP SDK server construction, HTTP transport selection, loopback binding, configured port forwarding, and rejection of an out-of-range port. A separate wire-level test starts a real Uvicorn listener on an ephemeral loopback port, performs MCP initialization, lists tools, calls the read-only source-info tool, and shuts the listener down.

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
- CI installs the pinned `mcp==2.4.1` SDK and runs the MCP construction and HTTP transport-boundary tests.
- The HTTP transport-boundary tests assert that the application requests `streamable-http` on `127.0.0.1` and forwards the configured port.
- A wire-level test now starts an actual loopback HTTP listener, initializes an MCP client, lists the registered tools, invokes `aex_source_info`, checks the read-only response, and shuts down the listener. This test must pass in CI before live transport verification is considered successful.
- No tunnel connection, external provider call, generation, or publishing is performed.
