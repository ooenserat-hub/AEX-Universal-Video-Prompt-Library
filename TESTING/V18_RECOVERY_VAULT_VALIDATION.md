# V18 Recovery Vault Manager — Validation Record

## Scope
- Lists V17 recovery sessions from the dedicated `aex-recovery-vault-v17` IndexedDB database.
- Reads stored entry records for a selected session without changing them.
- Rechecks entry count, byte sizes, CRC-32, V16 manifest identity, required project records, and every manifest SHA-256 digest.
- Shows project name, archive identity/date, workflow schema/stage count, generation task count, orchestrator event count, media record count, prompt section count, and recorded Quality Gate status.
- Rebuilds and downloads a ZIP from the verified stored entries using the existing production ZIP builder.

## Safety
- No deletion or mutation of recovery sessions or entries.
- No writes to active workflow/queue localStorage keys or the active Asset Register database.
- No project activation, network calls, uploads, credentials, paid dependencies, or external services.
- Export is disabled until the currently selected snapshot passes verification.
- Browser storage quota and large ZIP memory use remain device-dependent.

## Verification status
- E2E source assertions cover script order, UI references, vault-only reads, export gating, and no-delete/no-active-write policy.
- JavaScript syntax and isolated runtime tests are pending final execution after commit.
- Real Android browser acceptance and a real V17 vault snapshot export remain pending.
