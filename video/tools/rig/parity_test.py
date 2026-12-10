#!/usr/bin/env python3
"""Stage 4 parity test: the browser CutRig (engine/cutrig.js, SVG + Chromium) must match the Python
reference renderer (tools/rig/rig.py) for the same manifest and poses. Also checks frame determinism and speed."""
import hashlib, json, os, sys, time
import cv2
import numpy as np
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(__file__))
from rig import CH, render, on_bg
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
man = json.load(open(os.path.join(CH, "manifest.json")))
IV = (237, 232, 220)
POSES = {
  "rest": {},
  "reach": {"torso": -3, "head": -3, "upperarm_far": 70, "forearm_far": 18, "hand_far": -12, "upperarm_near": 6, "_var": {"face": "eager", "hand_far": "reach"}},
  "hesitate": {"torso": -1.5, "head": 2, "upperarm_far": 48, "forearm_far": 32, "hand_far": 12, "_var": {"face": "hesitant", "hand_far": "halfcurl"}},
  "bent_elbow": {"upperarm_near": 12, "forearm_near": 105, "hand_near": -18, "head": -3, "_var": {"face": "thinking"}},
  "gesture": {"torso": -2, "upperarm_near": 28, "forearm_near": 72, "hand_near": -18, "upperarm_far": 10, "forearm_far": 20, "head": 3, "_var": {"face": "smile", "hand_near": "reach"}},
  "weight_shift": {"pelvis": 1.0, "torso": -2.0, "neck": 1.0, "head": -2.0, "apron_skirt": -1.0, "_offset_x": 5, "_offset_y": 2, "upperarm_far": -3, "upperarm_near": 4,
                   "thigh_far": 1.42, "shin_far": -3.93, "foot_far": 1.51, "thigh_near": 3.01, "shin_near": -7.22, "foot_near": 3.21, "_var": {"face": "relieved"}},
  "blink": {"_var": {"face": "closed"}},
}
out = {}
os.makedirs(os.path.join(CH, "tests"), exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1300, "height": 1536})
    pg.goto("file://" + os.path.join(ROOT, "tests", "cutrig_parity.html")); pg.wait_for_function("window.READY===true")
    tiles = []
    for name, pose in POSES.items():
        pg.evaluate("p=>setPose(p)", pose); pg.wait_for_timeout(30)
        t0 = time.time(); png = pg.screenshot(clip={"x": 0, "y": 0, "width": 1300, "height": 1536}); dt = time.time() - t0
        web = cv2.cvtColor(cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
        pp = {k: v for k, v in pose.items() if not k.startswith("_offset")}
        pp["_offset"] = (pose.get("_offset_x", 0), pose.get("_offset_y", 0))
        pp["_var"] = dict({"face": "neutral"}, **pose.get("_var", {}))
        ref = on_bg(render(man, pp, size=(1300, 1536), shift=(200, 0)), IV)
        d = np.abs(web.astype(int) - ref.astype(int)).max(2)
        # edge-tolerant: allow a 1 px sub-pixel resampling shift (min difference over the 3x3 neighbourhood)
        dt1 = np.full(d.shape, 999)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                sh = np.roll(np.roll(ref, dy, 0), dx, 1)
                dt1 = np.minimum(dt1, np.abs(web.astype(int) - sh.astype(int)).max(2))
        # second screenshot of the same pose: must be byte-identical (deterministic frames)
        png2 = pg.screenshot(clip={"x": 0, "y": 0, "width": 1300, "height": 1536})
        out[name] = {"max": int(d.max()), "mean": round(float(d.mean()), 3), "p99_9": round(float(np.percentile(d, 99.9)), 1),
                     "px_gt24": int((d > 24).sum()), "edge_tolerant_max": int(dt1.max()), "edge_tolerant_px_gt24": int((dt1 > 24).sum()), "deterministic": hashlib.md5(png).hexdigest() == hashlib.md5(png2).hexdigest(),
                     "screenshot_s": round(dt, 3)}
        print(name, out[name])
        dm = np.clip(d * 4, 0, 255).astype(np.uint8)
        tiles.append(np.hstack([cv2.resize(web, (325, 384), interpolation=cv2.INTER_AREA),
                                cv2.resize(ref, (325, 384), interpolation=cv2.INTER_AREA),
                                cv2.cvtColor(cv2.resize(dm, (325, 384), interpolation=cv2.INTER_AREA), cv2.COLOR_GRAY2RGB)]))
    warn = pg.evaluate("window.RIG_WARN")
    b.close()
out["rig_warnings"] = warn
json.dump(out, open(os.path.join(CH, "tests", "2026-12-10-stage4-parity.json"), "w"), indent=1)
grid = np.vstack([np.hstack(tiles[i:i + 2]) if i + 1 < len(tiles) else np.hstack([tiles[i], np.full_like(tiles[i], 248)]) for i in range(0, len(tiles), 2)])
cv2.imwrite(os.path.join(CH, "tests", "_parity_grid.png"), cv2.cvtColor(grid, cv2.COLOR_RGB2BGR))
print("warnings:", warn)
