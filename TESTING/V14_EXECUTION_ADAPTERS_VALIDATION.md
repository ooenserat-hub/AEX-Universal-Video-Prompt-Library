# V14 Generation Execution Adapters — Validation

**Implementation:** Added a local/manual execution adapter.  
**Provider API integration:** Not implemented; no provider was selected or authorized.  
**Physical Android browser acceptance:** Pending.

## Implemented
- Persistent local task queue stored in browser localStorage.
- Creates IMAGE and VIDEO tasks from V13 scene packages.
- Requires a user-entered provider/model label and explicitly uses manual handoff mode.
- Exports an individual scene prompt with continuity locks and reference asset IDs.
- Imports returned image/video files into the existing `aex-production-assets` IndexedDB store.
- Imported media is tagged to its scene and subject, with V11 metadata and PENDING human review.
- Enforces the Asset Register's 250 MB per-file limit and image/video MIME validation.
- Preserves task-to-imported-asset identifiers in the local queue.

## Safety and scope
- No API keys, provider credentials, external requests, paid services, or automatic generation.
- No simulated provider response or mock adapter is presented as a real integration.
- Importing adds a new media record; it does not overwrite an existing asset.
- Queue clear is blocked when imported outputs exist, preserving their task mapping.
- The Asset Register's existing delete control remains separate and unchanged.

## Runtime validation
Update after the integrated V7–V14 E2E suite runs. The E2E task-planning test should use a temporary complete Character Bible fixture and restore all form values afterward. Simulated runtime does not replace real Android browser testing.

## Manual acceptance still required
1. Build a real V13 package with the intended Character Bible and approved references.
2. Enter the actual provider/model name.
3. Create tasks and export a prompt.
4. Run that prompt manually in the provider.
5. Import the resulting image/video.
6. Confirm the file appears in Asset Register as PENDING and is linked to the expected scene.
7. Review and approve the imported asset manually.
