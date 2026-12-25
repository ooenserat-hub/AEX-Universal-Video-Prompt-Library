# Global Video Quality Rules

## 1. Story clarity
- Every shot must contribute to the story, information, emotion, or transition.
- Establish a clear subject and readable action.
- Avoid adding decorative details that compete with the focal point.

## 2. Composition
- Define shot size, camera height, angle, subject placement, and negative space.
- Keep important anatomy and objects inside frame.
- Respect platform safe areas when subtitles or interface overlays will be added later.

## 3. Camera
- Name the movement precisely and describe its path, speed, duration, and end state.
- Use one dominant camera movement per shot unless a compound move is intentional and physically coherent.
- Do not confuse optical zoom with physical dolly movement.
- Avoid unexplained camera jumps, random shake, and impossible perspective changes.

## 4. Motion and anatomy
- Describe simple, physically plausible actions.
- Keep limb count, body proportions, object contact, and motion continuity coherent.
- Avoid unnecessary hand interactions and overlapping moving objects.

## 5. Continuity
- Preserve character identity, wardrobe, props, location geometry, screen direction, and time of day.
- Specify what must remain unchanged between shots.
- Use reference images when the generator supports them.

## 6. Lighting and color
- Define key light direction, quality, contrast, practical sources, and palette.
- Maintain lighting continuity within a scene.
- Use color contrast to support story rather than as decoration.

## 7. Text and graphics
- If text is not required, explicitly request no visible text, letters, logos, captions, UI, or watermark.
- If text is required, generate it in post-production whenever possible for accuracy.
- Do not request contradictory instructions such as readable signage and no text.

## 8. Audio
- Specify dialogue, narration, ambience, sound effects, and music as separate layers.
- State whether the shot is silent or includes synchronized sound.
- Do not assume a model supports audio generation unless confirmed.

## 9. Technical delivery
- Specify aspect ratio, resolution, frame rate, duration, and codec only when supported or applied during editing/export.
- Distinguish generation settings from post-production export settings.
- Do not claim exact frame rate, codec, or resolution without checking the file.

## 10. Quality gates
- **PASS:** output inspected and all critical criteria met.
- **REVIEW:** usable but has defects or uncertain criteria.
- **FAILED:** critical defect prevents use.
- **BLOCKED:** required input, access, or capability is missing.
- **NOT STARTED:** work has not begun.

A prompt is not proof of a successful video. QC applies to the rendered output.
