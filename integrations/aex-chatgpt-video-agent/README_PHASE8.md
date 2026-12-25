# Phase 8 — Project State and Approval Integrity

## Scope
This phase hardens local project JSON reads and generation-approval state consistency. It does not add generation, provider, publishing, upload, or external-service behavior.

## Project record validation
- Invalid UTF-8 or malformed JSON is reported as `InvalidProjectData`, not an uncaught decoder exception.
- The persisted root must be a JSON object with the expected schema and project identity.
- Project and scene statuses must be recognized; scene numbers must be positive, unique integers.
- Approval data must have a boolean generation flag and publishing must remain explicitly false.
- An approved project must carry its generation approval flag; scene-level approved states cannot remain after project approval is revoked.
- Projects awaiting approval must have every scene in the matching state.

## Approval revocation
Changing prompts invalidates prior generation approval. The project returns to `in_production`; every scene with both prompts returns to `prompts_ready`, and scenes without both prompts return to `planned`. Stale status notes are cleared. Existing asset registrations are retained as metadata only.

## Verification
The regression suite uses temporary directories and synthetic JSON records. It covers malformed JSON, wrong JSON root types, malformed approval data, invalid project status, duplicate scene numbers, approval flag consistency, and prompt-edit revocation across multiple scenes.

These checks validate local record integrity; they do not provide multi-user authorization, protect against privileged local filesystem attackers, or eliminate races caused by concurrent external filesystem mutation.
