# Style lock: Codex images for Hafiz Isham Studio (approved 14 Dec 2026)

Hafiz approved the 4-image style pilot on 14 Dec 2026 (`assets/2026-W51/`). From now on, weekly batches use this file and do not need approval image by image. Any change to this file needs Hafiz's OK.

## Two looks (pick one per request)
- **A, drawn:** Amir scenes, Flip, anything with a character. Reference: `assets/2026-W51/amir-scene-01.jpg`, `flip-01.jpg`.
- **B, photo background:** Tip, Issue, mood shots. Hands, objects, empty places only. Reference: `tip-01.jpg`, `issue-01.jpg`.
  Photos are a background layer only (renderer field `"bg_image"`, under a navy or paper tint). **Cloud posts may use look B only after Hafiz approves the change to the carousel v2 rules doc ("no photos").** Until then, use look A or the v2 drawn props.

## Palette
Navy #14233A and #0E1F33 · gold #E8A93B / #F2B134 (small accents only) · cream #F4EFE6 · ivory #EDE8DC · paper #F5F6F3 · slate #4A5868 · warm wood · natural Malaysian skin tones.

## Prompt prefix (copy exactly, then add the SCENE)
Start every prompt with "Use the built-in image_gen tool." then the look block, then the common block.

**Look A:**
```
STYLE A (drawn): premium geometric editorial illustration, about 80 percent clean geometric shapes with softened corners and 20 percent subtle paper-grain texture inside flat colour areas. Flat colour with exactly one shadow tone per surface, warm key light from the top-left, soft ground shadow. No black outlines, no gradients, no glossy highlights. Mature adult look. NOT childrens book, NOT chibi, NOT anime, NOT 3D, NOT photorealistic, NOT corporate clip art, NOT Corporate Memphis.
```
**Look B:**
```
STYLE B (photo background): natural-light photograph, soft and slightly desaturated, toned toward navy #14233A and cream #F4EFE6 so white headline text stays readable on top. Shallow depth of field, calm and quiet. Hands, objects and empty spaces only. No recognisable faces, no full people.
```
**Common (always):**
```
PALETTE: navy #14233A and #0E1F33, gold #E8A93B as small accents only, cream #F4EFE6, ivory #EDE8DC, slate #4A5868, warm wood tones, natural Malaysian skin tones. SETTING: a calm Malaysian cafe or small office in Kuching. COMPOSITION: portrait 2:3; keep the TOP THIRD of the frame empty and calm (plain wall or soft background) for a headline that will be added later. RULES: absolutely no text, letters, numbers, signage, labels, logos or brand marks anywhere in the image (paper and screens stay blank). No real or identifiable people, no celebrity, no copyrighted character, no watermark.
```
**Amir:** attach `video/assets/chars/reference/2026-12-10-amir-a1-turnaround.png` with `-i` and add: "AMIR, the fictional character in the attached reference sheet. Match the attached sheet exactly: same face, short dark hair, navy long-sleeve shirt with rolled sleeves, white bib apron with a small gold badge, dark grey trousers."
**Kak Ros:** attach `video/assets/chars/reference/2026-12-21-kak-ros-full-body.png` with `-i` and add: "KAK ROS, the fictional woman in the attached reference image. Match her exactly: mature Malaysian woman, dark brown hair with a few grey strands in a low bun, no headscarf, dark green shirt with rolled sleeves, plain cream kitchen apron, charcoal trousers."
**Daniel:** attach `video/assets/chars/reference/2026-12-10-daniel-full-body.png` with `-i` and add: "DANIEL, the fictional young man in the attached reference image. Match him exactly: curly dark hair, plain yellow cap, plain blue T-shirt, dark blue trousers, no apron."
**Hana:** attach `video/assets/chars/reference/2026-12-10-hana-full-body.png` with `-i` and add: "HANA, the fictional young woman in the attached reference image. Match her exactly: dark brown hair in a high top bun with a side fringe, grey-blue shirt with rolled sleeves, plain beige bib apron with a front pocket, charcoal trousers, black shoes."
**Mr. Lim:** attach `video/assets/chars/reference/2026-12-11-mr-lim-full-body.png` with `-i` and add: "MR. LIM, the fictional older man in the attached reference image. Match him exactly: short thinning grey hair, thin dark rectangular glasses, cream long-sleeve shirt under a charcoal V-neck knit vest, dark trousers, brown shoes, no apron."
**Two or more characters in one scene:** attach all their files after one `-i` (Amir first) and say which attached image is which person.
**Book scenes:** describe the scene exactly as the book text says (props, time, who is there).

## Banned
Text or letters of any kind · logos and brands · real people or look-alikes · **real landmarks and buildings** (the pilot's first Amir image showed a real Kuching landmark in the window and was rejected; say "trees, river and plain sky, no buildings, no landmarks" for window views) · children's-book, anime, 3D or clip-art looks · glossy gradients · anything that could embarrass the brand.

## Run and finish
- Command (from the output folder): `codex exec --skip-git-repo-check -s workspace-write "<prompt>" [-i ref.png]`. On this PC the sandbox may refuse to save into the folder; the image is still saved in `%USERPROFILE%\.codex\generated_images\<id>\`. Copy it from there.
- Codex returns 1024x1536. Crop the centre to 4:5 and resize to 1080x1350 (posters) or crop to 9:16 and resize to 1080x1920 (video), with Pillow.
- Quality check every image by looking at it: no text or gibberish letters, hands correct, Amir matches the reference, no real-person likeness, no logo, no landmark, palette right, empty top third. Fail: regenerate or edit once (max 2 tries), then mark "rejected".
- Save to `assets/YYYY-Www/<tag>-NN.jpg`; append to `assets/index.json` (fields: file, tag, pillar, look, scene, prompt, aspect, size, date, approved, used_on). Never edit or delete old entries.
