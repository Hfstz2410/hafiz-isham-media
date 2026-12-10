#!/usr/bin/env python3
"""Render the Stage 5 pilot: clean + debug, 1080x1920, 30 fps, H.264. Frames are JPEG q92 screenshots of
episodes/pilot_amir/pilot.html, seeked frame by frame (deterministic)."""
import os, subprocess, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PAGE = os.path.join(ROOT, "episodes", "pilot_amir", "pilot.html")
OUT = os.path.join(ROOT, "build", "pilot_amir"); os.makedirs(OUT, exist_ok=True)
stills = [float(x) for x in sys.argv[1:]]
with sync_playwright() as p:
    b = p.chromium.launch()
    for mode in ("clean", "debug"):
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto("file://" + PAGE + ("?debug=1" if mode == "debug" else "")); pg.wait_for_function("window.READY===true")
        n = pg.evaluate("window.FRAMES")
        frames = [round(t * 30) for t in stills] if stills else range(n + 1)
        d = os.path.join(OUT, mode); os.makedirs(d, exist_ok=True)
        for i in frames:
            pg.evaluate("i=>seekFrame(i)", i)
            pg.screenshot(path=os.path.join(d, f"{i:04d}.jpg"), type="jpeg", quality=92)
        print(mode, "frames", len(list(frames)), "rig warnings", pg.evaluate("CutRig.warnings.slice(0,5)"))
        pg.close()
    b.close()
if not stills:
    for mode in ("clean", "debug"):
        dst = os.path.join(OUT, f"2026-12-10-amir-pilot-{mode}.mp4"); tmp = dst[:-4] + ".tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(OUT, mode, "%04d.jpg"),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, dst); print("wrote", dst)
