# AEX Prompt Library — Integration Audit Report
Audit version: 1.0
Audit date: 2026-12-25
Scope: The ten core prompt-engineering master files, their index, the repository README, and the two global master-system references.
Repository: ooenserat-hub/AEX-Universal-Video-Prompt-Library

## 1. Executive result
The ten prompt masters form a coherent production sequence from story breakdown through image/video/audio creation, editing, model adaptation, and quality repair. Their scopes are complementary, and the repository index and README include links to all ten.

Audit outcome: **PASS WITH INTEGRATION RECOMMENDATIONS**.

One confirmed documentation defect was corrected during this audit: the README listed the V10 Character Studio validation document twice. The duplicate entry was removed. No prompt master was rewritten during the audit.

This was a repository-content and workflow-structure audit. It was not a generation-model benchmark, media-generation test, rendered-video review, runtime test of the interactive production workspace, or verification that every external provider feature currently exists.

## 2. Files reviewed
Core prompt masters:
1. STORY_TO_SCENES_MASTER_PROMPT.md
2. SCENE_IMAGE_PROMPTS_MASTER.md
3. SCENE_VIDEO_PROMPTS_MASTER.md
4. CHARACTER_REFERENCE_PROMPTS_MASTER.md
5. LOCATION_ENVIRONMENT_PROMPTS_MASTER.md
6. DIALOGUE_VOICE_PROMPTS_MASTER.md
7. SOUND_DESIGN_PROMPTS_MASTER.md
8. VIDEO_EDITING_PROMPTS_MASTER.md
9. MODEL_SPECIFIC_PROMPTS_MASTER.md
10. QUALITY_REPAIR_PROMPTS_MASTER.md

Supporting references:
- PROMPT_LIBRARY/INDEX.md
- README.md
- MASTER_SYSTEM/AEX_MASTER_PROMPT.md
- MASTER_SYSTEM/GLOBAL_QUALITY_RULES.md

## 3. End-to-end workflow map
| Stage | Primary master | Expected output / handoff |
|---|---|---|
| 1. Story design | Story-to-Scenes | Timed scene/shot plan, continuity bible, production risks |
| 2. Identity design | Character Reference | Character bible, reference prompts, identity locks |
| 3. Space design | Location & Environment | Location bible, spatial anchors, environment references |
| 4. Still-image design | Scene Image | Reference inventory, scene keyframes, image QC and video handoff |
| 5. Motion design | Scene Video | Shot-level temporal prompts, camera/motion locks, edit notes |
| 6. Dialogue and voice | Dialogue & Voice | Script-faithful dialogue, speaker/voice bibles, pronunciation and timing |
| 7. Sound | Sound Design | Cue sheets, ambience, Foley/SFX/music direction, mix handoff |
| 8. Editing | Video Editing | Media readiness, EDL/timeline, sync, finishing and export QC plan |
| 9. Model adaptation | Model-Specific | Documentation-backed capability matrix, provider adapter and verified settings |
| 10. Repair | Quality Repair | Defect report, minimal-change repair prompt, versioned candidate and regression QC |

The design references for character and location should be established before scene image/video prompts depend on them. Dialogue and sound may be developed in parallel with image/video production, then reconciled against the edit timeline. Model adaptation is a technical adapter that can be applied to relevant generation prompts; it is not a mandatory final-only stage. Quality repair is a controlled feedback loop and may return a specific asset to its originating stage.

## 4. Confirmed strengths
- Each core master has a distinct role, required inputs, workflow, output structure, operating commands, and copy-ready invocation.
- Story-to-Scenes explicitly treats timing and continuity as production constraints.
- Image and video prompt masters distinguish still-image composition from temporal action and motion.
- Character and environment masters establish dedicated identity and spatial references instead of leaving all continuity work to scene prompts.
- Dialogue and Sound Design are separate deliverables with timing and editing handoffs.
- Video Editing treats the EDL/timeline, synchronization, finishing, and delivery QC as separate concerns.
- Model-Specific requires official documentation evidence and distinguishes native controls from prompt-language instructions.
- Quality Repair protects the source asset, uses minimal-change repair, versions candidates, and requires regression checks before acceptance.
- The global quality rules reinforce story clarity, composition, camera, motion/anatomy, continuity, lighting/color, text, audio, and technical delivery.

## 5. Confirmed issue fixed
**README duplicate link:** the V10 Character Studio validation link appeared twice. One duplicate line was removed. The remaining link is retained.

## 6. Integration risks and recommendations
These are workflow-level recommendations, not evidence that an individual prompt is unusable.

### R1 — Shared asset identity contract
Different production stages refer to scene, shot, character, location, speaker, cue, defect, and asset identifiers. At project start, establish one project ID and a consistent ID register. Keep each asset's version and approval state attached to its ID. Do not reuse an ID for a different asset.

### R2 — Shared approval vocabulary
The prompts use stage-specific status labels, which are useful locally but can become ambiguous across handoffs. At project level, normalize the lifecycle to:
- PLANNED
- BLOCKED
- DRAFT
- READY_FOR_REVIEW
- APPROVED
- GENERATED
- INSPECTED
- REJECTED
- SUPERSEDED

A status must describe the actual artifact. For example, an approved prompt is not the same as an approved generated image or video. Preserve each prompt's more detailed local statuses where needed.

### R3 — Explicit handoff package
At each stage boundary, pass a compact handoff record containing:
- project ID, source stage, destination stage;
- source artifact IDs and versions;
- approved references and their roles;
- locked facts and allowed changes;
- timing/delivery constraints;
- unresolved issues and owner/next action;
- approval status and evidence.

This prevents downstream stages from silently treating proposals as approved assets.

### R4 — Model adapter timing
Apply the Model-Specific adapter when a concrete provider/model/interface is selected, before executing the affected generation task. Keep the portable source prompt unchanged and version the adapted prompt separately. Re-verify documentation when the model version or interface changes.

### R5 — Repair loop closure
A repair candidate should point back to its source asset, originating prompt, model adapter, defect report, and acceptance criteria. A rejected candidate must not replace the last approved version. An accepted repair becomes a new approved version and should update downstream references only after review.

### R6 — Human approval gates
Keep explicit human approval before paid generation, external upload of private assets, use of licensed/likeness-sensitive material, or replacement of approved production assets. Prompt readiness is not production approval.

## 7. Cross-stage acceptance checklist
- [ ] Project ID and asset IDs are unique and traceable.
- [ ] Story and shot timing is approved before shot-level generation prompts are finalized.
- [ ] Character and location references are identified and their approval status is clear.
- [ ] Each image/video prompt points to the correct scene/shot and reference versions.
- [ ] Dialogue and sound cues reference the same scene/shot timing basis as the edit.
- [ ] Model settings are documented for the exact model/version/interface or marked unknown.
- [ ] Generated outputs are not called approved until inspected.
- [ ] The edit plan references actual available assets, not assumed assets.
- [ ] Repairs preserve source versions and pass regression checks.
- [ ] Final delivery is checked against the requested technical specifications.

## 8. Validation boundaries
Completed in this audit:
- Retrieved all ten prompt master files and the supporting index/README/master references from GitHub.
- Reviewed their section structures and operating-command definitions.
- Confirmed that the index and README list the ten core prompt masters.
- Identified and removed the duplicate V10 validation entry in README.

Not completed:
- No media generation, audio synthesis, editing, rendering, or export was run.
- No provider API/UI capability was tested; provider claims must still be verified against current official documentation at use time.
- No Android/device/browser runtime test was run.
- No full repository-wide broken-link crawl was completed; this audit checked the relevant prompt index and README references at the document level, not every Markdown link in every folder.

## 9. Recommended next action
Use the ten masters as a coordinated prompt workflow with a project-level ID register and handoff record. Before building additional modules, run one controlled pilot project through the complete chain and capture evidence at each approval gate. This will test real handoffs and expose practical gaps that a document-only audit cannot prove.
