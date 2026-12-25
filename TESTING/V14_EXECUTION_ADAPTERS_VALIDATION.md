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
- Integrated V7–V14 E2E suite: **35 PASS, 0 FAIL, 0 WARN**.
- All 13 linked application scripts passed JavaScript syntax checks.
- All 94 referenced DOM IDs resolved.
- V13 produced three scene cards; the V14 queue planner produced six in-memory IMAGE/VIDEO tasks from a complete fixture.
- The test used a temporary complete Character Bible fixture and restored all V10 form values.
- V11/V12 inventory checks used an isolated test browser profile containing zero assets; expected readiness blockers are not evidence about the user's regular browser profile.
- ZIP regression passed for three in-memory entries, including UTF-8 names and CRC-32.

Simulated runtime does not replace real Android browser testing or an actual provider handoff/import acceptance test.

## Manual acceptance still required
1. Build a real V13 package with the intended Character Bible and approved references.
2. Enter the actual provider/model name.
3. Create tasks and export a prompt.
4. Run that prompt manually in the provider.
5. Import the resulting image/video.
6. Confirm the file appears in Asset Register as PENDING and is linked to the expected scene.
7. Review and approve the imported asset manually.
