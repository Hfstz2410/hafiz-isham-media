#!/usr/bin/env python3
"""Render the Stage 5 pilot: clean + debug, 1080x1920, 30 fps, H.264. Frames are JPEG q92 screenshots of
episodes/pilot_amir/pilot.html, seeked frame by frame (deterministic)."""
import os, subprocess, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
VER = "v2" if "--v2" in sys.argv else "v1"
args = [a for a in sys.argv[1:] if not a.startswith("--")]
PAGE = os.path.join(ROOT, "episodes", "pilot_amir", "pilot_v2.html" if VER == "v2" else "pilot.html")
OUT = os.path.join(ROOT, "build", "pilot_amir" + ("_v2" if VER == "v2" else "")); os.makedirs(OUT, exist_ok=True)
stills = [float(x) for x in args]
max_slide = 0.0
with sync_playwright() as p:
    b = p.chromium.launch()
    for mode in ("clean", "debug"):
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto("file://" + PAGE + ("?debug=1" if mode == "debug" else "")); pg.wait_for_function("window.READY===true")
        n = pg.evaluate("window.FRAMES")
        frames = [round(t * 30) for t in stills] if stills else range(n + 1)
        d = os.path.join(OUT, mode); os.makedirs(d, exist_ok=True)
        for i in frames:
            r = pg.evaluate("i=>seekFrame(i)", i)
            if isinstance(r, dict) and "far" in r: max_slide = max(max_slide, r["far"], r["near"])
            pg.screenshot(path=os.path.join(d, f"{i:04d}.jpg"), type="jpeg", quality=92)
        print(mode, "frames", len(list(frames)), "rig warnings", pg.evaluate("CutRig.warnings.slice(0,5)"), "max foot slide px", round(max_slide, 3))
        pg.close()
    b.close()
if not stills:
    for mode in ("clean", "debug"):
        dst = os.path.join(OUT, f"2026-12-10-amir-pilot-{VER + '-' if VER == 'v2' else ''}{mode}.mp4"); tmp = dst[:-4] + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(OUT, mode, "%04d.jpg"),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, dst); print("wrote", dst)
