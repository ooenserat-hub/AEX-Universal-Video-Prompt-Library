# Character & Scene Continuity Lock System

## Purpose
Reduce identity, wardrobe, prop, location, and visual drift across multi-shot generation.

## 1. Create canonical references
- Character front, side, and three-quarter views where possible.
- Wardrobe and accessory detail views.
- Location establishing image and important layout details.
- Hero props and product reference images.
- Approved palette and lighting reference.

## 2. Define immutable traits
Record the traits that must not change:
- Face and identifying marks
- Hair, fur, or surface appearance
- Body proportions and silhouette
- Clothing and accessories
- Object geometry and material
- Location architecture and layout
- Time of day and weather within the scene

## 3. Define allowed changes
For each scene, list permitted changes such as movement, expression, pose, prop handling, damage, wetness, or wardrobe change. All other traits remain locked.

## 4. Reuse references
Use the same approved reference assets wherever the generator supports them. Keep asset filenames and IDs stable. Do not silently replace a reference with a visually similar image.

## 5. Continuity prompt block
```text
CONTINUITY LOCK:
Use the supplied approved reference as the authoritative identity and design source. Preserve [identity-critical traits], [wardrobe], [accessories], [proportions], [prop geometry], and [location layout]. Only change [explicitly allowed changes]. Do not redesign, reinterpret, or substitute any locked element.
```

## 6. Shot-to-shot handoff
For each shot, record:
- Previous shot's final subject position and pose
- Screen direction and eyeline
- Prop state and hand holding it
- Lighting and weather state
- Camera side and axis
- Next shot's starting state

## 7. QC
Compare reference and output for identity, proportions, clothing, props, background geometry, color, and screen direction. Mark REVIEW if any critical trait cannot be assessed.
