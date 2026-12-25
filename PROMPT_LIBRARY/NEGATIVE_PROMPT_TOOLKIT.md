# Negative Prompt Toolkit

Negative prompts are optional and model-dependent. Some generators ignore them or require exclusions in the main prompt. Use only exclusions relevant to the shot; excessive negative lists can weaken results.

## Visual integrity
```text
unintended deformation, warped geometry, duplicated objects, missing objects, inconsistent proportions, unstable background, flicker, temporal artifacts, unnatural motion, broken perspective
```

## Human anatomy
```text
extra limbs, missing fingers, fused fingers, malformed hands, distorted face, asymmetrical eyes, inconsistent facial identity, unnatural joints, duplicate people
```

## Camera and composition
```text
unwanted camera shake, random zoom, abrupt camera movement, unmotivated orbit, horizon drift, unintended cuts, subject leaving frame, composition drift, focus hunting
```

## Character continuity
```text
identity drift, changing hairstyle, changing clothing, changing accessories, inconsistent age, changing body proportions, alternate character design
```

## Text and branding (when not required)
```text
unintended text, random letters, captions, subtitles, logos, watermarks, UI elements, fake labels, illegible signage
```

## Animation and stylization
```text
style drift, inconsistent line weight, texture popping, shape shifting, inconsistent shading, frame-to-frame design changes
```

## Product fidelity
```text
altered product geometry, invented buttons, changed packaging, incorrect labels, duplicated accessories, inaccurate material, distorted reflections
```

## Usage rule
Do not include mutually contradictory exclusions. If visible text, a logo, a crowd, or camera shake is required by the brief, remove the corresponding exclusion.
