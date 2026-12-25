# V11 Visual Reference Asset Intelligence — Validation

**Implementation:** Complete  
**Automated runtime smoke test:** Passed on Android/Termux with Node.js and happy-dom  
**Physical Android browser acceptance:** Pending

## Implemented
- Reads the existing `aex-production-assets` IndexedDB store without changing original media bytes.
- Binds each media record to a reference role, character/subject ID, scene ID, version, and source note.
- Records a separate human review state.
- Calculates and stores SHA-256 metadata when Web Crypto is available.
- Exports a JSON reference manifest containing metadata, not media binaries.
- Preserves existing asset records and adds V11 metadata only after the user selects **Save binding**.

## Evidence
- Integrated V7–V11 E2E suite: **26 PASS, 0 FAIL, 0 WARN**.
- All ten linked application scripts passed syntax checks.
- All 71 statically referenced DOM IDs resolved.
- V9 runtime generated 3 scene cards and 9 continuity anchors.
- V10 incomplete and complete identity-profile checks passed.
- V11 read the existing IndexedDB asset inventory successfully: **0 assets, 0 bound, 0 approved** in the test browser profile.
- ZIP creation and CRC-32 regression remained passing.

## Important interpretation
The empty asset inventory is a test-profile result. It does not mean the user's other browser profile or device contains no assets. Browser IndexedDB is origin- and profile-specific.

SHA-256 verifies byte identity only. This module does not compare visual appearance, detect character drift, or validate image/video contents. Approval remains a human decision. The test harness is a DOM simulation and does not certify a physical Android browser.

## Android acceptance
1. Open the workspace using the same browser profile that contains the local asset register.
2. Scan the existing assets.
3. Bind a reference image to a subject ID and scene.
4. Save the binding and rescan to confirm persistence.
5. Export and inspect the JSON manifest.
6. Verify the original asset remains downloadable and unchanged.
