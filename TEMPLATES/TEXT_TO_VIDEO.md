# Text-to-Video Prompt Template

Use this template when generating a shot directly from text.

## Brief
- Concept:
- Subject:
- Action:
- Location:
- Style:
- Duration:
- Aspect ratio:
- Resolution:
- Frame rate:
- Audio:
- Model:

## Prompt
```text
Create a [duration]-second [aspect ratio] cinematic video.

SUBJECT:
[Describe the main subject, identity, appearance, clothing, and distinguishing traits.]

ACTION:
[Describe one clear, physically plausible action and how it progresses over time.]

ENVIRONMENT:
[Describe location, background, weather, atmosphere, and environmental motion.]

COMPOSITION:
[Shot size, angle, subject placement, foreground/background, and negative space.]

CAMERA:
[Movement type, direction, target, speed, duration, stabilization, and final framing.]

LENS AND FOCUS:
[Perspective/lens feel, focus target, depth of field, and any intentional focus transition.]

LIGHTING AND COLOR:
[Key/fill/rim/practical light, direction, contrast, and palette.]

STYLE:
[Photorealistic, documentary, animation, illustration, or other precise visual language.]

CONTINUITY:
[Details that must remain consistent.]

AUDIO:
[Dialogue, ambience, effects, music, or silent.]

CONSTRAINTS:
[No unwanted text/logos/watermarks, no anatomy errors, no extra subjects, and other relevant exclusions.]

TECHNICAL:
[Only parameters supported by the selected generator.]
```

## Model adaptation
Check the selected model's current input schema. Move duration, aspect ratio, resolution, seed, camera controls, and audio settings into dedicated fields when required. Do not leave conflicting values in the prompt.
