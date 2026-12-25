# V13 Production Generation Bridge — Validation

**Implementation:** Added to the local production workspace.  
**Automated runtime test:** Passed on the Termux test harness using the existing happy-dom simulation.  
**Physical Android browser acceptance:** Pending.

## Scope
- Packages the current seven-section prompt output and V9 scene cards.
- Requires a complete V10 Character Bible before building.
- Extracts image and video prompt blocks per scene from the existing generated output; missing blocks are reported, not fabricated.
- Carries immutable character locks and scene continuity rules into each scene package.
- Attaches metadata references from the existing local IndexedDB asset register.
- Checks for an approved matching character reference and approved scene references.
- Exports JSON and Markdown.
- Provides generic model-adaptation notes without assuming vendor-specific parameter names.
- Explicitly records that no image/video generation or external model call occurred.

## Acceptance limitations
Reference matching uses V11 metadata only. It does not compare image pixels, inspect generated video frames, or prove visual identity. Model settings must be checked against the selected model's actual capabilities. Exporting a package is not execution or approval.

## Runtime evidence
- Integrated V7–V13 E2E suite: **32 PASS, 0 FAIL, 0 WARN**.
- All 12 linked application scripts passed JavaScript syntax checks.
- All 84 referenced DOM IDs resolved.
- V9 generated three scene cards; V10 incomplete and complete profile tests passed.
- V11 local test inventory contained 0 assets in the isolated test profile; V12 reported expected blockers against that empty fixture.
- V13 built three scene packages using a temporary complete Character Bible fixture. Result: `REVIEW_REQUIRED` because the isolated test profile had no approved character/scene reference assets. No external model was called.
- The test restored all V10 form fields after using its temporary fixture.
- Existing ZIP regression passed for three in-memory entries, including UTF-8 names and CRC-32.

This is simulated runtime evidence only; physical Android browser acceptance remains pending.
