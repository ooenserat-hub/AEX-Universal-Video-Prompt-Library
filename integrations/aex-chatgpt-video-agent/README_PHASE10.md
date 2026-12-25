# Phase 10 — Cross-Instance and Cross-Process Workspace Locking

## Scope
Phase 9 serialized operations only within one `ProductionWorkspace` instance.
This phase adds a SQLite-backed transaction lock stored in the local workspace
as `.aex_workspace_lock.sqlite3`. Every decorated workspace operation acquires
a SQLite `BEGIN IMMEDIATE` transaction before reading or changing a project
record and releases it after the complete operation. SQLite coordinates
separate instances and separate local Python processes that use the same
workspace directory.

The existing per-instance re-entrant thread lock remains in place. The two
layers protect same-instance threads and independent workspace instances.

## Verification
The regression suite uses temporary directories and synthetic project data.
It verifies:
- scene additions from independent workspace instances running in separate
  Python processes are all retained;
- concurrent independent instances in threads do not lose updates; and
- a pre-planted symlink at the lock-database path is rejected before SQLite
  opens it.

The process test uses Python's standard-library `ProcessPoolExecutor`; no
external services, real AEX checkout, or production workspace are accessed.

## Operational boundary
The lock is intended for processes sharing one local filesystem workspace.
It is not a distributed lock and should not be treated as reliable coordination
for network filesystems, cloud-sync folders, or multiple machines. The SQLite
busy timeout is 30 seconds; lock acquisition failures are surfaced as
`ProductionError`. The symlink check protects an existing redirected lock
path, but—as with the existing filesystem controls—does not claim protection
against a privileged local attacker racing filesystem changes.

No media generation, provider invocation, upload, or publishing behavior is
added. Generation approval remains a recorded permission only.
