# Phase 6 — MCP server lifecycle verification

## Scope

This phase adds automated lifecycle checks for the local Streamable HTTP runtime.
It does not change the server's transport configuration or expose a network
endpoint beyond loopback.

## Verified behavior

- The existing live HTTP test performs MCP initialization, tool discovery, and
  a read-only tool call, then requests Uvicorn shutdown and asserts that its
  worker thread terminates.
- After normal shutdown, the live HTTP test binds a new socket to the same
  loopback port. This verifies that the listener released the port.
- The failure-path test occupies a loopback port before starting Uvicorn. It
  verifies that startup does not report success, the failed worker exits, and
  the socket owned by the test remains open and bound.

## Run

From this directory:

```bash
python -m unittest discover -s tests -v
```

## Boundaries and limitations

These tests exercise Uvicorn's loopback lifecycle with a stub service. They do
not claim to verify operating-system crash recovery, forced process termination,
external tunnel behavior, public deployment, or cleanup of third-party
generation providers. No provider, tunnel, upload, generation, or publishing
operation is performed.
