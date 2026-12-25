# V15 Production Orchestrator — Validation Record

## Scope
- Added a scene-level orchestration dashboard over the existing V14 local generation queue and V4/V11 IndexedDB Asset Register.
- Reconciles task status, imported asset references, human review states, orphan assets, and missing task-to-asset links.
- Shows scene readiness as an operational summary only; it is not a replacement for V6 Quality Gate or human media inspection.
- Exports JSON and Markdown reports.
- Retry is an explicit user action for tasks without an imported result. It appends an attempt record and resets the task status to PROMPT_READY. It does not delete tasks or assets.
- Reads asset metadata using a readonly IndexedDB transaction. It does not read or modify asset binary content.

## Data and privacy boundaries
- No provider API, network request, credentials, external service, or paid dependency.
- Queue state remains in the existing localStorage key: aex-generation-queue-v14.
- Orchestrator retry events are stored locally in a separate key: aex-orchestrator-events-v15.
- Asset inventory is read-only from aex-production-assets / assets.
- No media upload, binary replacement, auto-approval, or quality-gate bypass.

## Automated checks
- Added V15 script to the E2E script inventory and source/DOM checks.
- Added an in-memory reconciliation fixture covering two scenes, imported assets, pending review, and an orphan asset.
- Existing E2E checks remain in place, including V7 ZIP integrity tests and V9–V14 source/runtime checks.

## Verification status
- Implementation and repository updates are committed in GitHub.
- This record documents the intended automated coverage; a live browser/Android execution of the updated E2E suite has not been performed in this change.
- Real provider handoff, media generation, imported-file review, and physical Android browser acceptance remain manual acceptance items.
- The V6 Quality Gate remains authoritative for package eligibility.
