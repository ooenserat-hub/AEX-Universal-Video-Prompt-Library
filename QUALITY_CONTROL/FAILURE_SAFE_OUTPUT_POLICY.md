# Failure-Safe Output Policy

## Status vocabulary
- NOT_STARTED — no execution attempted.
- RUNNING — an operation is in progress.
- PASS — completed and verified against acceptance criteria.
- REVIEW — completed with unresolved quality concerns.
- FAILED — execution completed unsuccessfully or output is unusable.
- BLOCKED — required input, access, or capability is missing.
- REJECTED — user declined the result.
- SKIPPED_WITH_AUTHORIZATION — explicitly skipped with user approval.

## Evidence rule
Never use PASS without inspectable evidence. A prompt draft is not a generated video. A successful API submission is not a completed render. A completed render is not a QC pass.

## Retry policy
- Maximum two retries after a meaningful correction.
- Do not repeat an identical failed attempt.
- Record the observed error and the correction applied.
- Stop and report if the dependency remains unavailable.

## Asset preservation
- Never overwrite or delete approved assets without explicit approval.
- Use versioned filenames for revisions.
- Preserve original references and record which version was used.

## Delivery verification
Where applicable, verify file existence, duration, dimensions, frame rate, codec/container, playback, and audio. Mark unsupported or uninspected checks as NOT VERIFIED.

## Reporting
Every execution report must distinguish:
DESIGNED, GENERATED, INSPECTED, APPROVED, EDITED, EXPORTED, VERIFIED.
