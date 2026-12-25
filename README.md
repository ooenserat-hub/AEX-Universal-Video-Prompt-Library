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
Initial library foundation. Prompt examples are reusable starting points, not guarantees of identical results across models.
