# V10 Character & Visual Consistency Studio — Validation

**Implementation:** Complete  
**Automated runtime test:** Passed in Android/Termux using Node.js and happy-dom  
**Physical Android browser acceptance:** Pending

## Implemented
- Character / subject identity form for human, animal, fantasy, product, and environment subjects.
- Structured identity fields: age or scale, face or geometry, surface or material, silhouette, wardrobe or components, fixed palette, accessories, voice or movement, and forbidden changes.
- Immutable continuity locks.
- Character / subject reference-sheet prompt generation.
- Per-scene completeness audit using the V9 scene plan.
- Markdown and JSON export.
- E2E source checks, incomplete-profile runtime test, and complete-profile fixture test.

## Evidence
- Integrated V7–V10 regression: **23 PASS, 0 FAIL, 0 WARN**.
- All nine linked application scripts passed JavaScript syntax checks.
- All 65 statically referenced DOM IDs were found.
- V9 runtime generated 3 scene cards and 9 visual anchors.
- V10 runtime generated 7 identity locks and 3 scene audits for an empty profile, correctly identifying missing required fields.
- A complete test profile passed all required identity fields and all three scene audits.
- Test fixture restored the original form values after completion.
- Existing ZIP regression passed: 3 entries, UTF-8 names, headers, sizes, and CRC-32 verified.

## Scope and limitations
V10 is a local, deterministic specification and completeness checker. It does not generate reference images, compare pixels or embeddings, inspect rendered video, or prove visual similarity. A human must approve the bible and create/select an actual reference asset. The test harness is a DOM simulation, not a physical Chrome or Android WebView visual test.

## Android acceptance checklist
1. Open the prompt generator in the intended Android browser.
2. Complete the character / subject identity form.
3. Build the bible and inspect every immutable lock.
4. Export Markdown and JSON, then reopen both files.
5. Confirm the reference-sheet prompt matches the approved design.
6. Attach or register the actual reference image in the asset workflow and obtain human approval.
