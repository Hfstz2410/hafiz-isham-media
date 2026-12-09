# Amir's First Year: episode renderer (v2)

Frame-driven animation: GSAP timeline + SVG scene in `engine/stage.html`, seeked to `t = frame / 30` and captured by headless Chromium (Playwright), encoded with FFmpeg. Voices by Kokoro (open model, preset voices, no cloning). Music and sound effects are generated in code, so they are free to use.

```
video/
  engine/            shared, reused by every episode
    stage.html       stage, captions, grain, flashback tint
    rig.js           character rigs (Amir, Hana, Daniel, Kak Ros, Mr. Lim, customers) + breathe/blink/talk/look/mood
    sets.js          cafe sets (bar, seating), tickets, cups, lamps
    tts.py           script.json -> voice clips + build/<ep>/cues.json (phrase + word times)
    mix.py           voice + music bed + SFX + room tone, -14 LUFS / -1 dBTP
    render.py        stills / preview range / full episode
  episodes/ep01/
    script.json      approved wording + voice direction (pauses, speed, "say" for pronunciation only)
    scenes.js        one builder per scene id (sets, characters, camera shots)
    sfx.json         sound cues tied to phrases ("p2.end-0.35")
```

## Run locally
```
cd video && npm ci
pip install kokoro-onnx soundfile numpy playwright && python -m playwright install chromium
# put kokoro-v1.0.onnx + voices-v1.0.bin in video/models (see .github/workflows/render-episode.yml for the URLs)
python engine/tts.py episodes/ep01
python engine/render.py episodes/ep01 --stills hook@0.8,quote@10.5 --out build/ep01/stills
python engine/render.py episodes/ep01 --scenes hook,recap --out build/ep01/preview.mp4
python engine/render.py episodes/ep01 --out build/ep01/full.mp4
```

## Run on GitHub Actions
Actions tab, then **render-episode**, then **Run workflow**. Pick the branch, `episode`, `mode` (stills / preview / full) and scenes. Download the artifact from the run page. `workflow_dispatch` only shows once this workflow file is on the default branch (`main`).

## New episode
Copy `episodes/ep01` to `episodes/ep02`, replace `script.json` (approved wording only), write one builder per scene in `scenes.js` using `Sets` + `Rig`, add `sfx.json`. Wording is never changed in code: `say` only fixes pronunciation (e.g. "Mr." is read as "Mister", or the voice pauses after "Mr.").
