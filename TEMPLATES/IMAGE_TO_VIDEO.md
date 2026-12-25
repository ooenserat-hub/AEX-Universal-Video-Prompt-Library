# Image-to-Video Prompt Template

Use when an approved still image is the visual starting point.

## Reference image checks
- Confirm the exact image and its intended role (first frame, character reference, style reference, or composition reference).
- Check orientation, crop, resolution, and visible defects.
- Identify elements that must remain unchanged.

## Prompt
```text
Animate the supplied reference image into a [duration]-second video.

PRESERVE:
Maintain the identity, facial features, body proportions, clothing, accessories, object shapes, architecture, composition, and color relationships shown in the reference image.

PRIMARY MOTION:
[Describe the single most important subject action.]

SECONDARY MOTION:
[Describe subtle environmental movement such as wind, rain, fabric, foliage, reflections, or particles.]

CAMERA:
[Specify static camera or one precise movement, including direction, speed, duration, and end framing.]

FOCUS:
[State whether focus remains locked or changes deliberately.]

LIGHTING:
[Preserve the reference lighting. Describe only intentional changes.]

TEMPORAL CONTINUITY:
Motion must be smooth, physically plausible, and consistent from the first frame to the last. Do not morph, redesign, or replace reference elements.

RESTRICTIONS:
No cuts, no scene changes, no new characters, no object duplication, no geometry warping, no flicker, no unintended text, logos, or watermarks.
```

## Important
Image-to-video models differ in how strongly they preserve the source image. Inspect the result for identity drift, composition drift, morphing, and unintended camera movement.
