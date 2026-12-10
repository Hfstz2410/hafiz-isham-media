# Amir rig (Stage 3)

The approved A4 rigging pose (`source/a4.png`) is the single source of truth. Every part is cut from it.
The A2 sheet supplies the expressions and the A3 sheet supplies the hand gestures. Nothing is redrawn,
upscaled or vector-traced.

## Coordinate system
- Model space = A4 pixels: 1024 × 1536, origin top-left, y down, ground line y = 1471, head height ≈ 276 px.
- Angles are in degrees, relative to the parent. Positive = clockwise on screen. Rest pose = 0 everywhere.
- `world(part) = world(parent) · rotate(pivot_model, rot)`, and each image is drawn at its `origin`.
- View `q3_left`: three-quarter view facing screen-left.
  - far = his right arm/leg (screen-left).
  - near = his left arm/leg (screen-right, nearer the camera).

## Folders
| Folder | Contents |
|---|---|
| `manifest.json` | Every part: file, original size, canvas size, origin, pivot (model + local), parent, joint, rot, z, limits, variants, default variant |
| `source/` | Copies of the approved A2, A3 and A4 images |
| `parts/` | 17 body parts, each with its hidden overlap art (caps, trousers under the apron, neck under the collar…) |
| `parts_raw/` | The same parts with their visible pixels only, plus `head_full.png` (backups) |
| `faces/` | Swappable eyes, brows and mouth: neutral, eager, tense, hesitant, worried, relieved, smile, thinking, closed (all from A2), plus neutral_a4 |
| `hands/` | far/near × relaxed, reach, halfcurl (from A3, flattened to A4's two skin tones; no mirroring). `relaxed_a4` = the hand cut from A4 |
| `build/` | Joints and labels, plus the face, hand and body reports |
| `tests/` | Stage 3 approval sheets A–K and `2026-12-10-stage3-report.json` |

## Rebuild
```
cd video/tools/rig
python3 build_body.py && python3 build_face.py && python3 build_hands.py && python3 make_manifest.py && python3 make_sheets.py
```
`rig.py` is the reference renderer. The Stage 4 GSAP loader must reproduce its pixels.

## Rules built into the cut
- Every visible A4 pixel belongs to exactly one part, so the rest pose rebuilds A4.
- Hidden art is kept only where a higher layer fully covers it in the rest pose, so it stays invisible until a joint moves.
- The shoulders, knees and wrists are ball joints: the parent owns a disc around the joint and the child's hidden cap follows it.

## Stage 4: browser rig
- `engine/cutrig.js` builds the rig from `manifest.js` (a script copy of manifest.json, because file:// pages can't fetch JSON).
- Each part is its own z-sorted `<g>` with a computed matrix. Variants are preloaded `<image>` tags that are switched on or off.
- In a GSAP timeline, animate `rig.state` numbers (`tl.to(rig.state, {upperarm_far: 60, ...})`) and variants (`tl.set(rig.state._var, {face: "closed"})`). Call `CutRig.applyAll()` after every seek.
- Angles outside the limits are clamped and logged in `window.RIG_WARN`.
- Tests: `python3 tools/rig/parity_test.py` (browser vs Python) and `tests/cutrig_gsap.html` (seek determinism).
