# Phase 9 — In-Process Workspace Concurrency

## Scope
This phase serializes complete operations made through the same
`ProductionWorkspace` instance. A re-entrant lock covers each public read,
write, approval, and manifest operation, including its read-modify-write
sequence. This prevents concurrent MCP worker threads sharing that workspace
instance from overwriting one another's project updates.

## Verification
The regression tests use temporary directories and synthetic records. They
exercise concurrent scene creation and concurrent prompt saves, then verify
that every independent update is present and that approval remains revoked.

## Explicit boundary
The lock is process-local and instance-local. It does not coordinate separate
Python processes or separate `ProductionWorkspace` instances pointed at the
same directory, and it is not a distributed or multi-user locking mechanism.
Atomic replacement and the filesystem protections from earlier phases remain
in place. No external provider, generation, upload, or publishing behavior is
introduced.
