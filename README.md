# AEX Universal Video Prompt Library

A modular, model-agnostic library of reusable prompts and production standards for AI-generated video.

## Mission
Help creators move from an idea to a production-ready video brief, scene plan, generation prompt, and quality review—without locking the workflow to one vendor or model.

## Start here
1. Read [AEX Master System](MASTER_SYSTEM/AEX_MASTER_PROMPT.md).
2. Apply [Global Quality Rules](MASTER_SYSTEM/GLOBAL_QUALITY_RULES.md).
3. Choose a workflow: [Text-to-Video](TEMPLATES/TEXT_TO_VIDEO.md), [Image-to-Video](TEMPLATES/IMAGE_TO_VIDEO.md), or [Scene Builder](TEMPLATES/SCENE_BUILDER.md).
4. Select a creative category under `CATEGORIES/`.
5. Define camera, lighting, character continuity, sound, and QC requirements.

## Repository map
- `MASTER_SYSTEM/` — universal workflow and non-negotiable production rules.
- `CATEGORIES/` — genre- and use-case-specific prompt modules.
- `CAMERA_MOVEMENTS/` — precise camera movement vocabulary and prompt patterns.
- `LIGHTING_AND_COLOR/` — lighting and color design modules.
- `CHARACTER_CONSISTENCY/` — reference and continuity controls.
- `SOUND_DESIGN/` — audio planning prompts.
- `VIDEO_EDITING/` — pacing, transitions, and finishing.
- `QUALITY_CONTROL/` — review checklists and failure handling.
- `TEMPLATES/` — reusable production forms.

## Core principles
- Model-agnostic wording; adapt parameters to the selected generator.
- Separate creative intent from model-specific settings.
- Describe one coherent shot at a time.
- Specify camera movement, subject movement, environment movement, and focus independently.
- Never claim a generation has passed QC without inspecting the output.
- Keep secrets, API keys, and private credentials out of this repository.

## Aspect ratios
Use the format required by the destination. Vertical short-form defaults to 9:16; landscape defaults to 16:9. Do not force 9:16 on projects that require another format.

## Language convention
Prompt blocks are written in precise English for broad model compatibility. Explanations and production notes may be written in Arabic.

## Status
The repository includes the prompt library and a local production workspace (V2–V7). Prompt examples are reusable starting points, not guarantees of identical results across models. Browser runtime and Android compatibility still require hands-on validation.


## Prompt engineering resources
- [100 reusable video prompts](PROMPT_LIBRARY/100_REUSABLE_VIDEO_PROMPTS.md)
- [Story-to-Scenes Master Prompt](PROMPT_LIBRARY/STORY_TO_SCENES_MASTER_PROMPT.md) — converts an idea or story into a timed scene and shot plan.
- [Scene Image Prompts Master](PROMPT_LIBRARY/SCENE_IMAGE_PROMPTS_MASTER.md) — creates character, location, prop, and scene-keyframe image prompts.
- [Scene Video Prompts Master](PROMPT_LIBRARY/SCENE_VIDEO_PROMPTS_MASTER.md) — creates one motion-specific video prompt per approved shot.
- [Character Reference Prompts Master](PROMPT_LIBRARY/CHARACTER_REFERENCE_PROMPTS_MASTER.md) — creates canonical character bibles and reference-view prompts.
- [Location & Environment Prompts Master](PROMPT_LIBRARY/LOCATION_ENVIRONMENT_PROMPTS_MASTER.md) — creates location bibles, spatial maps, and environment-reference prompts.
- [Dialogue & Voice Prompts Master](PROMPT_LIBRARY/DIALOGUE_VOICE_PROMPTS_MASTER.md) — creates dialogue sheets, voice bibles, narration, and speech-generation prompts.
- [Sound Design Prompts Master](PROMPT_LIBRARY/SOUND_DESIGN_PROMPTS_MASTER.md) — creates ambience, Foley, sound effects, original music direction, and mix handoff prompts.
- [Video Editing Prompts Master](PROMPT_LIBRARY/VIDEO_EDITING_PROMPTS_MASTER.md) — creates edit decision lists, timeline plans, transitions, audio sync, finishing, and export QC briefs.
- [Model-Specific Prompts Master](PROMPT_LIBRARY/MODEL_SPECIFIC_PROMPTS_MASTER.md) — adapts prompts to verified provider/model capabilities, supported controls, and documented limitations.
- [Quality Repair Prompts Master](PROMPT_LIBRARY/QUALITY_REPAIR_PROMPTS_MASTER.md) — diagnoses image, video, audio, continuity, and editing defects and plans minimal-change repairs with regression checks.
- [Prompt Library Integration Audit](PROMPT_LIBRARY/INTEGRATION_AUDIT_REPORT.md) — documents the end-to-end workflow, confirmed documentation fix, integration risks, and handoff checklist.
- [Prompt library index](PROMPT_LIBRARY/INDEX.md)
- [Negative prompt toolkit](PROMPT_LIBRARY/NEGATIVE_PROMPT_TOOLKIT.md)
- [30 precise camera movements](CAMERA_MOVEMENTS/30_PRECISE_CAMERA_MOVES.md)
- [20 cinematic lighting setups](LIGHTING_AND_COLOR/20_CINEMATIC_LIGHTING_SETUPS.md)
- [20 visual style recipes](LIGHTING_AND_COLOR/20_VISUAL_STYLES.md)
- [Character and scene continuity lock](CHARACTER_CONSISTENCY/CONTINUITY_LOCK_SYSTEM.md)
- [Text-to-video example](EXAMPLES/PRACTICAL_TEXT_TO_VIDEO_EXAMPLE.md)
- [Image-to-video example](EXAMPLES/PRACTICAL_IMAGE_TO_VIDEO_EXAMPLE.md)


## Interactive prompt generator
Open [AEX Universal Video Prompt Generator](PROMPT_GENERATOR/index.html) to build a local prompt package in your browser. It runs client-side and does not render video or transmit form inputs to a server.


### Production workspace modules
- Prompt Generator — creates a structured seven-section prompt package.
- Workflow Controller — manages seven manually approved production stages.
- Asset Register — stores media locally in browser IndexedDB and records human review.
- Package Builder — assembles a ZIP archive locally; the V7 suite validates ZIP structure and CRC-32 using in-memory fixtures.
- Quality Gate — blocks packaging when mandatory recorded checks fail or the project fingerprint is stale.
- End-to-End Test System — run from the workspace using **Run end-to-end tests** and export a JSON report.

Open `PROMPT_GENERATOR/index.html` in a browser context that permits same-origin script fetches (for example, a local static web server). The workspace does not call external AI generation APIs. V7 automated checks do not replace real Android/browser acceptance testing or human review of generated media.


- Browser & Android Compatibility Diagnostics (V8) — checks local storage, IndexedDB round-trips, Blob/File APIs, object URLs, Web Crypto, fetch, text encoding, viewport metadata, responsive breakpoints, CSS layout, and media APIs in the browser where it is run. IndexedDB probing uses a temporary database and removes it afterward.

- [V8 Browser & Android validation record](TESTING/V8_BROWSER_ANDROID_VALIDATION.md) — distinguishes simulated runtime evidence from pending real-device acceptance.

- **Production Intelligence Engine V9** — generates a continuity bible, immutable visual anchors, scene-by-scene production cards, and a pre-production risk register from the current brief. It is deterministic and local-only; it does not use an AI API or validate rendered media.

- [V9 Production Intelligence validation](TESTING/V9_PRODUCTION_INTELLIGENCE_VALIDATION.md) — runtime evidence, limitations, and Android acceptance checklist.

- **Character & Visual Consistency Studio V10** — builds a structured character bible, fixed visual anchors, reference-sheet prompt, and scene-level completeness audit. Local-only and rules-based; it does not inspect generated media.
- [V10 Character Studio validation](TESTING/V10_CHARACTER_STUDIO_VALIDATION.md) — implementation scope, test evidence, and acceptance limitations.


- [V11 Visual Reference Asset validation](TESTING/V11_VISUAL_REFERENCE_ASSET_VALIDATION.md) — implementation evidence, test scope, and limitations.

- **Production Continuity Monitor V12** — read-only pre-production audit of approved character references, scene-level asset coverage, unbound media, missing review decisions, and rejected/revision-required assets. It exports a JSON readiness report and does not perform visual similarity analysis.
- [V12 validation record](TESTING/V12_PRODUCTION_CONTINUITY_VALIDATION.md) — test evidence, readiness rules, and limitations.

- **Generation Execution Adapters V14** — creates a persistent local task queue, exports prompts for manual use with a provider chosen by the user, and imports returned image/video files into the existing IndexedDB Asset Register as PENDING review. No provider API, credentials, network calls, or paid services are included.
- [V14 validation record](TESTING/V14_EXECUTION_ADAPTERS_VALIDATION.md) — implementation scope, runtime evidence, and acceptance limitations.


- **Production Orchestrator V15** — consolidates scene-level task state, imported output links, asset review status, orphan/missing-link detection, event history, and explicit retry actions. It reads the V14 local queue and the Asset Register metadata; retry attempts are appended rather than replacing history. It does not alter media binaries, auto-approve assets, or bypass the V6 Quality Gate.
- [V15 Production Orchestrator validation](TESTING/V15_PRODUCTION_ORCHESTRATOR_VALIDATION.md) — implementation scope, test evidence, and remaining acceptance limits.


- **Versioned Delivery & Archive Manager V16** — creates separate local ZIP snapshots after confirming a current passing V6 Quality Gate and unchanged project fingerprint. Each entry is recorded with SHA-256 in the archive manifest; ZIP CRC-32 and directory structure are checked before download. It keeps an append-only local archive history and can verify a previously downloaded archive without extracting it. It does not automatically restore files or delete/overwrite previous versions.
- [V16 archive manager validation](TESTING/V16_DELIVERY_ARCHIVE_VALIDATION.md) — scope, integrity checks, and remaining acceptance limits.


- **Safe Recovery & Restore V17** — verifies V16 archive structure, CRC-32, required records, and manifest SHA-256 before showing a restore preview. Applying stores the archive entries atomically in a separate IndexedDB recovery vault; it never replaces active workflow, queue, or asset records.
- [V17 recovery validation](TESTING/V17_RECOVERY_VALIDATION.md) — implementation scope, integrity policy, test evidence, and limitations.


- **Recovery Vault Manager V18** — lists isolated V17 recovery snapshots, inspects workflow/task/media metadata, revalidates stored CRC-32 and manifest SHA-256 digests, and rebuilds a ZIP export only after successful verification. It does not activate, delete, or overwrite project data.
- [V18 Recovery Vault validation](TESTING/V18_RECOVERY_VAULT_VALIDATION.md) — scope, integrity checks, safety boundaries, and remaining acceptance tests.


- **Isolated Workspace Staging V19** — revalidates a stored V17 recovery snapshot, reports existing workspace conflicts and active-state inventory, then atomically copies all archive entries into a separate `aex-project-workspaces-v19` IndexedDB namespace. It preserves the source snapshot and active workflow, queue, and Asset Register. This is staging only: the current application is not wired to execute from the isolated namespace, so no project activation is claimed.
- [V19 Isolated Workspace Staging validation](TESTING/V19_ISOLATED_WORKSPACE_VALIDATION.md) — implementation scope, safety boundaries, and remaining acceptance tests.


- **Isolated Workspace Viewer V20** — lists staged V19 workspaces and opens their recovered prompts, workflow, generation queue, events, Quality Gate, asset metadata, and local image/video previews in a read-only view. It does not activate the project, edit recovered records, or modify active project storage.
- [V20 Isolated Workspace Viewer validation](TESTING/V20_ISOLATED_WORKSPACE_VIEWER_VALIDATION.md) — implementation scope, read-only boundary, and remaining acceptance tests.

## ChatGPT Video Agent integration
A separate local-first MCP bridge and production workspace is available in [integrations/aex-chatgpt-video-agent](integrations/aex-chatgpt-video-agent/README.md). It reads allowlisted AEX sources and stores production metadata locally. It does not generate media, call external providers, or publish content.
