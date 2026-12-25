# V13 Production Generation Bridge — Validation

**Implementation:** Added to the local production workspace.  
**Automated runtime test:** Pending execution on the Termux test harness.  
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
Update this section after the integrated E2E suite has been run. A successful simulated runtime test does not constitute physical Android browser acceptance.
