#!/usr/bin/env python3
"""Scene-isolation test: at frame 0, at every scene boundary (last frame before / first frame of each scene)
and at the final frame, exactly one built scene layer may be visible, and it must be the scene that owns t.
  python3 engine/check_frames.py episodes/ep01      (exit 1 on any leak)"""
import json, os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
ep = os.path.basename(os.path.normpath(sys.argv[1]))
cues = json.load(open(os.path.join(HERE, "..", "build", ep, "cues.json")))
times = {0.0, round(cues["duration"] - 1 / FPS, 4)}
for s in cues["scenes"]:
    times |= {s["start"], round(s["start"] - 1 / FPS, 4), round(s["end"] - 1 / FPS, 4)}
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1920})
    pg.add_init_script(f"window.CUES={json.dumps(cues)};")
    pg.goto("file://" + os.path.join(HERE, "stage.html") + f"?ep={ep}"); pg.wait_for_function("window.READY===true")
    built = set(pg.evaluate("[...document.querySelectorAll('#world > g')].map(l=>l.id.slice(3))"))
    for t in sorted(x for x in times if x >= 0):
        vis = pg.evaluate("t=>{seek(t);return [...document.querySelectorAll('#world > g')].filter(l=>getComputedStyle(l).visibility!=='hidden'&&+getComputedStyle(l).opacity>0).map(l=>l.id.slice(3))}", t)
        own = next((s["id"] for s in cues["scenes"] if s["start"] <= t < s["end"]), None)
        want = [own] if own in built else []
        if vis != want: bad += 1; print(f"LEAK t={t:.3f}: visible={vis} expected={want}")
    b.close()
print(f"checked {len(times)} frames, {bad} problems"); sys.exit(1 if bad else 0)
