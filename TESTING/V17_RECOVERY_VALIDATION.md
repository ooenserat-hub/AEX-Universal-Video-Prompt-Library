# V17 Safe Recovery & Restore — Validation Record

## Scope
- Parses the uncompressed ZIP32 format emitted by V16.
- Rejects encrypted, compressed, streamed, multi-disk, duplicate, unsafe-path, oversized, and malformed archives.
- Verifies local/central headers, file lengths, CRC-32, V16 schema, required project records, media references, and every manifest SHA-256 digest.
- Displays archive identity, entry/media counts, byte size, and a comparison with the current browser workflow/task inventory.
- Requires a separate explicit Apply action after verification and preview.
- Stores all archive entries and a recovery-session record atomically in a dedicated IndexedDB database: `aex-recovery-vault-v17`.

## Safety boundaries
- Does not write to active localStorage keys.
- Does not write to or delete from the active `aex-production-assets` database.
- Does not automatically activate the recovered project or alter current app state.
- No upload, network request, API, credential, paid service, deletion, or overwrite.
- ZIP archive limit: 500 MB; classic ZIP32, uncompressed V16 format only.
- Recovery vault storage quota and browser memory remain device-dependent.

## Verification status
- Source-level checks and automated fixtures are included in the E2E runner.
- The recovery parser uses the V16 archive format and validates all manifest-listed entries.
- Actual restore writes are one IndexedDB transaction across the session and entry stores.
- Real Android browser acceptance, large-archive testing, and an end-user restore from a real V16 archive remain pending.
