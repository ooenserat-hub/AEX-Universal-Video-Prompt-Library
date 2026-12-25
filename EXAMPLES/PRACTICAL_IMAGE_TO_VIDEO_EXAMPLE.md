# Practical Example — Image-to-Video

## Reference
A still image of an old apartment building at night with one illuminated golden window. The source image must be supplied by the user or selected from approved project assets.

## Shot intent
Create restrained atmospheric motion without changing the building design or window layout.

## Copy-ready prompt
```text
Animate the supplied reference image into a 5-second cinematic vertical video.

PRESERVE:
Keep the exact building facade, architecture, window count, window positions, perspective, crop, and the single illuminated golden window unchanged. Do not add or remove architectural elements.

PRIMARY MOTION:
Rain falls naturally through the foreground and down the visible facade. Keep the illuminated window steady and unchanged.

SECONDARY MOTION:
Subtle movement in nearby tree branches and realistic reflections on wet surfaces. Keep all motion restrained.

CAMERA:
Begin with the full facade visible. Execute a slow, stabilized forward dolly-in toward the illuminated window over 4 seconds. Decelerate smoothly during the final second and settle on a stable composition. No pan, orbit, handheld shake, or optical zoom.

FOCUS:
Keep the building and illuminated window readable. No focus hunting or sudden focus shifts.

LIGHTING:
Preserve the cool blue night ambience and warm golden window light from the reference.

TEMPORAL CONTINUITY:
All motion must be smooth and physically plausible. Maintain stable geometry and perspective from first frame to last.

RESTRICTIONS:
No cuts, no scene changes, no new characters, no additional lights, no window flicker, no morphing, no text, no logos, and no watermarks.
```

## Acceptance criteria
- Building geometry and window positions remain unchanged.
- Only the intended rain, foliage, and reflection motion is added.
- Camera moves forward smoothly and ends stable.
- Golden window remains continuously illuminated.
- No unintended objects or text appear.

## Status
DESIGNED. Requires an actual reference image and a compatible image-to-video model before generation.
