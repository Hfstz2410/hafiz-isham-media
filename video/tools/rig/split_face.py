#!/usr/bin/env python3
"""Pilot V2: split every face variant into three registered layers (brows, eyes, mouth) so expressions can
change in stages (brows lead, eyes follow, mouth last) and eye direction can lead independently.
Also builds a half-closed-lid 'half' eyes drawing for natural blinks, from the open and closed A2 eyes.
All layers keep the variant's origin and canvas, so registration is identical by construction.
Writes faces/{brows,eyes,mouth}_<variant>.png and build/face_layers.json"""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from rig import CH

fj = json.load(open(os.path.join(CH, "build", "face.json")))
faces, rep = fj["faces"], fj["report"]
E4 = rep["a4_eyes"]
EYE_Y = (E4[0][1] + E4[1][1]) / 2
import importlib
_c = os.environ.get("RIG_CHAR", "amir")
MOUTH_Y = (importlib.import_module("chars." + _c).MOUTH_BOX[1] - 10) if _c != "amir" else 250

def load(v):
    im = cv2.imread(os.path.join(CH, v["file"]), cv2.IMREAD_UNCHANGED)
    return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)

layers = {"brows": {}, "eyes": {}, "mouth": {}}
for k, v in faces.items():
    im = load(v); o = v["origin"]; a = im[..., 3]
    n, lab, st, cen = cv2.connectedComponentsWithStats((a > 150).astype(np.uint8), connectivity=4)
    owner = np.zeros(a.shape, np.uint8)  # 1 brows 2 eyes 3 mouth
    for i in range(1, n):
        cy = cen[i][1] + o[1]; w, h = st[i, 2], st[i, 3]
        if h > 40 and st[i, 1] + o[1] < EYE_Y - 14 and cy < MOUTH_Y:   # brow touching the lid: cut at the thinnest row
            comp = lab == i; top = st[i, 1]
            counts = comp[top + 8:top + 30].sum(1); cut = top + 8 + int(np.argmin(counts))
            yy_ = np.arange(a.shape[0])[:, None]
            owner[comp & (yy_ < cut)] = 1; owner[comp & (yy_ >= cut)] = 2
            continue
        brow = cy < EYE_Y - 5 and w > 1.6 * h        # brows: wide, flat, above the eye centres (lids join the pupils)
        owner[lab == i] = 1 if brow else (3 if cy > MOUTH_Y else 2)
    # faint pixels below the component threshold go to the nearest owner
    if (a > 0).any():
        own_b = owner > 0
        _, near = cv2.distanceTransformWithLabels((~own_b).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(own_b); lut = np.zeros(near.max() + 1, np.uint8); lut[1:len(ys) + 1] = owner[ys, xs]
        faint = (a > 0) & ~own_b; owner[faint] = lut[near[faint]]
    for li, name in ((1, "brows"), (2, "eyes"), (3, "mouth")):
        out = im.copy(); out[..., 3] = np.where(owner == li, a, 0)
        f = f"faces/{name}_{k}.png"
        cv2.imwrite(os.path.join(CH, f), cv2.cvtColor(out, cv2.COLOR_RGBA2BGRA))
        layers[name][k] = {"file": f, "origin": o, "size": [im.shape[1], im.shape[0]]}

# ---- half-closed lids: upper half of each open eye hidden, closed-lid curve moved up to the middle ----
def on_canvas(v, o, W, H):
    im = load(v); c = np.zeros((H, W, 4), np.uint8); dx, dy = v["origin"][0] - o[0], v["origin"][1] - o[1]
    c[dy:dy + im.shape[0], dx:dx + im.shape[1]] = im; return c
vn, vc = layers["eyes"]["neutral"], layers["eyes"]["closed"]
o = [min(vn["origin"][0], vc["origin"][0]), min(vn["origin"][1], vc["origin"][1])]
W = max(vn["origin"][0] + vn["size"][0], vc["origin"][0] + vc["size"][0]) - o[0]
H = max(vn["origin"][1] + vn["size"][1], vc["origin"][1] + vc["size"][1]) - o[1]
op, cl = on_canvas(vn, o, W, H), on_canvas(vc, o, W, H)
yy, xx = np.mgrid[0:H, 0:W]
half = np.zeros_like(op)
for ex, ey in E4:
    cx = ex - o[0]
    rect = np.abs(xx - cx) <= 22
    eo = rect & (op[..., 3] > 20); ec = rect & (cl[..., 3] > 20)
    if not eo.any() or not ec.any(): continue
    top, bot = yy[eo].min(), yy[eo].max(); mid = (top + bot) / 2.0
    lid_c = yy[ec].mean()                       # closed-lid curve centre
    # lower half of the open eye
    keep = rect & (yy >= mid)
    half[keep] = op[keep]
    # closed-lid curve shifted up so it sits on the cut line (it now reads as a lowered upper lid)
    M = np.float32([[1, 0, 0], [0, 1, (mid + 1.5) - lid_c]])
    sh = cv2.warpAffine(np.where(rect[..., None], cl, 0).astype(np.uint8), M, (W, H), flags=cv2.INTER_LINEAR)
    a_s = sh[..., 3:4].astype(np.float32) / 255
    half[..., :3] = (half[..., :3] * (1 - a_s) + sh[..., :3] * a_s).astype(np.uint8)
    half[..., 3] = np.maximum(half[..., 3], sh[..., 3])
f = "faces/eyes_half.png"
cv2.imwrite(os.path.join(CH, f), cv2.cvtColor(half, cv2.COLOR_RGBA2BGRA))
layers["eyes"]["half"] = {"file": f, "origin": o, "size": [W, H]}
json.dump(layers, open(os.path.join(CH, "build", "face_layers.json"), "w"), indent=1)
print({k: len(v) for k, v in layers.items()})
