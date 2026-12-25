# V19 Isolated Workspace Staging — Validation Record

## Outcome
V19 adds a controlled, non-destructive staging destination for verified V17 recovery snapshots. It deliberately stops short of switching the running application to the recovered project.

## Implementation
- Lists only V17 recovery sessions marked verified in the isolated recovery vault.
- Re-reads the selected session entries and checks entry count, unique paths, byte lengths, CRC-32, V16 archive identity/schema, every manifest SHA-256 digest, required project records, and media binary references.
- Inspects the separate V19 workspace database for an already-staged copy of the same archive and blocks duplicate staging.
- Displays a conflict inventory for current workflow presence and active Asset Register count. These are informational; active data is never changed.
- Stages all original archive entries and a workspace record in one IndexedDB read/write transaction in `aex-project-workspaces-v19`.
- Workspace records are marked `STAGED_ISOLATED` and `active:false`.
- The original V17 recovery snapshot remains unchanged.

## Safety boundaries
- No writes to active localStorage keys.
- No writes/deletes in the active `aex-production-assets` database.
- No writes/deletes in the V17 recovery vault.
- No automatic activation, data replacement, deletion, upload, network calls, API credentials, paid services, or external dependencies.
- Existing staged workspace with the same archive ID blocks duplicate staging.
- A failed IndexedDB transaction is aborted; partial workspace records are not accepted as success.

## Important limitation
The current application modules are hard-wired to their existing active localStorage keys and `aex-production-assets` database. V19 therefore creates a verified isolated workspace, but does not make the app run from it. True activation requires a separate namespace-aware runtime integration and must remain a distinct, explicitly approved operation.

## Verification status
- Source-level integrity, duplicate guards, transaction boundaries, UI linkage, and script order are included in the E2E source assertions.
- JavaScript syntax and static integration checks are intended to be run through the workspace E2E panel.
- Actual browser execution, a real V17 recovery snapshot staging round-trip, storage-quota testing, and physical Android browser acceptance remain pending until run on a device with a stored recovery snapshot.
