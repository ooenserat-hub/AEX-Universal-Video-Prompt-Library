# Phase 7 — Filesystem security and workspace isolation

## Scope

This phase hardens local file handling and adds regression coverage for filesystem
boundary violations. Tests use temporary directories and synthetic fixtures only.

## Changes

- Project JSON writes now use a uniquely created temporary file inside the
  configured workspace, flush it to disk, and atomically replace the project
  record. The former predictable `.json.tmp` path is no longer used.
- A planted symlink at the former temporary path cannot redirect project data
  to an external file.
- A source-manifest entry that resolves through a symlink outside the AEX
  checkout is rejected by the catalog's resolved-path boundary check.
- A project record symlink resolving outside the workspace is rejected.

## Verification

Run from `integrations/aex-chatgpt-video-agent`:

```bash
python -m unittest discover -s tests -v
python -m compileall -q aex_bridge
```

Symlink-specific tests are skipped only on platforms that do not permit
creating symlinks. They never touch a real AEX checkout or a user's workspace.

## Security boundary and limitations

The workspace is a local application data store, not a multi-user authorization
system. These checks enforce filesystem path confinement; they do not claim to
provide OS-level user isolation, protection against privileged local attackers,
or race-free protection against an actor concurrently mutating the workspace.
No network access, external provider, media generation, upload, or publishing
is performed.
