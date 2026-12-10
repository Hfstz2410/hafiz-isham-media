#!/usr/bin/env python3
"""Stage 3 / step 3: hand variants from A3 (relaxed, reach, half-curl; his right = far, his left = near).
Each hand is cut from the ivory sheet, flattened to A4's two skin tones (base + one shadow),
scaled so its wrist matches A4's wrist width, rotated onto A4's forearm axis and anchored at the wrist joint.
No mirroring: right and left hands come from their own rows of A3.
Writes hands/*.png, build/hands.json"""
import importlib, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import bg_alpha, decontaminate, refine_alpha, premul, unpremul_u8

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CH = os.path.join(ROOT, "assets", "chars", os.environ.get("RIG_CHAR", "amir"))
body = json.load(open(os.path.join(CH, "build", "body.json")))
J = body["joints"]
_c = os.environ.get("RIG_CHAR", "amir"); _CFG = importlib.import_module("chars." + _c) if _c != "amir" else None
a3 = cv2.cvtColor(cv2.imread(os.path.join(CH, "source", _CFG.HAND_SHEET if _CFG else "a3.png")), cv2.COLOR_BGR2RGB)
a4 = cv2.cvtColor(cv2.imread(os.path.join(CH, "source", _CFG.SOURCE if _CFG else "a4.png")), cv2.COLOR_BGR2RGB)
H3, W3 = a3.shape[:2]
BG3 = np.median(np.concatenate([a3[:8].reshape(-1, 3), a3[-8:].reshape(-1, 3)]), 0)
AL3 = bg_alpha(a3, BG3, 6, 30); DC3 = decontaminate(a3, AL3); AL3 = refine_alpha(a3, DC3, BG3, AL3)
cw, chh = W3 / (_CFG.HAND_GRID[1] if _CFG else 4), H3 / (_CFG.HAND_GRID[0] if _CFG else 4)

# A4 skin tones from the A4 hands (base = most common light tone, shadow = most common darker tone)
_wx, _wy = J["wrist_far"]
hand4 = a4[_wy:_wy + 130, _wx - 40:_wx + 40].reshape(-1, 3).astype(int)
hand4 = hand4[(hand4[:, 0] > 180) & (hand4[:, 0] - hand4[:, 2] > 60)]
lum4 = hand4.mean(1); thr4 = (np.percentile(lum4, 85) + np.percentile(lum4, 10)) / 2
BASE = np.median(hand4[lum4 >= thr4], 0); SHADOW = np.median(hand4[lum4 < thr4], 0)
print("A4 skin base", BASE, "shadow", SHADOW)

def a4_wrist(side):
    jx, jy = J[f"wrist_{side}"]
    row = (a4[jy, :, 0].astype(int) > 180) & (a4[jy, :, 0].astype(int) - a4[jy, :, 2].astype(int) > 45)
    xs = np.nonzero(row[jx - 60:jx + 60])[0] + jx - 60
    return xs.max() - xs.min() + 1
def forearm_axis(side):
    e, w = J[f"elbow_{side}"], J[f"wrist_{side}"]
    return np.degrees(np.arctan2(-(w[0] - e[0]), w[1] - e[1]))   # clockwise from straight-down

CELLS = {("far", "relaxed"): (0, 0), ("far", "reach"): (0, 1), ("far", "halfcurl"): (0, 2),
         ("near", "relaxed"): (2, 0), ("near", "reach"): (2, 1), ("near", "halfcurl"): (2, 2)}
if _CFG: CELLS = _CFG.HAND_CELLS
os.makedirs(os.path.join(CH, "hands"), exist_ok=True)
out = {}
def a4_hand_len(side):
    jx, jy = J[f"wrist_{side}"]
    m = (a4[jy:jy + 200, jx - 80:jx + 80, 0].astype(int) > 170) & (a4[jy:jy + 200, jx - 80:jx + 80, 0].astype(int) - a4[jy:jy + 200, jx - 80:jx + 80, 2].astype(int) > 45)
    return np.nonzero(m.any(1))[0].max()
SIDE_SCALE = {}
for (side, g), (r, c) in CELLS.items():
    x0, y0, x1, y1 = int(c * cw), int(r * chh), int((c + 1) * cw), int((r + 1) * chh)
    al = AL3[y0:y1, x0:x1].copy(); rgb = DC3[y0:y1, x0:x1].astype(np.float32)
    n, lab, st, _ = cv2.connectedComponentsWithStats((al > 0.02).astype(np.uint8))
    k = 1 + np.argmax(st[1:, 4]); keep = (lab == k)   # drop paper-grain specks around the hand
    al[~keep] = 0
    ys, xs = np.nonzero(al > 0.5); top = ys.min()
    # stub: rows from the top cut; width & centre a few rows down, axis from two rows
    def span(y):
        xx = np.nonzero(al[y] > 0.5)[0]; return xx.min(), xx.max()
    a_, b_ = span(top + 6); c_, d_ = span(top + 30)
    stub_w = ((b_ - a_) + (d_ - c_)) / 2
    cA = np.array([(a_ + b_) / 2, top + 6.0]); cB = np.array([(c_ + d_) / 2, top + 30.0])
    stub_axis = np.degrees(np.arctan2(-(cB[0] - cA[0]), cB[1] - cA[1]))
    # palm start: first row whose width exceeds the stub by 15 %
    yy = top + 10
    while yy < al.shape[0] - 1:
        l, rr = span(yy)
        if rr - l > stub_w * 1.15: break
        yy += 1
    palm = yy
    length = ys.max() - palm
    if g == "relaxed":
        # balance hand length (A4 relaxed) against wrist width (A4 wrist): geometric mean of the two scales
        SIDE_SCALE[side] = float(np.sqrt(((a4_hand_len(side) - 8) / length) * (a4_wrist(side) / stub_w)))
    s = SIDE_SCALE[side]
    # anchor: stub centre 8 A4-px above the palm start -> wrist joint
    t = (palm - 8 / s - cA[1]) / (cB[1] - cA[1])
    anchor = cA + t * (cB - cA)
    # flatten to A4 two-tone (soft step around the A3 mid-luminance)
    lum = rgb.mean(2); inner = al > 0.99
    lo, hi = np.percentile(lum[inner], 5), np.percentile(lum[inner], 90); thr = lo + 0.4 * (hi - lo)
    tt = np.clip((lum - (thr - 5)) / 10, 0, 1)[..., None]
    flat = np.float32(SHADOW) * (1 - tt) + np.float32(BASE) * tt
    # wrist stub takes A4's own wrist colours column by column, fading into the hand below the palm start
    jx_, jy_ = J[f"wrist_{side}"]
    rowc = a4[jy_ - 4].astype(np.float32); xs4 = np.nonzero((rowc[:, 0] > 170) & (rowc[:, 0] - rowc[:, 2] > 45) & (np.abs(np.arange(rowc.shape[0]) - jx_) < 60))[0]
    wcols = rowc[xs4.min():xs4.max() + 1]
    for y in range(top, min(al.shape[0], palm + 10)):
        xx = np.nonzero(al[y] > 0.02)[0]
        if len(xx) < 2: continue
        u = np.clip((np.arange(xx.min(), xx.max() + 1) - xx.min()) / max(1, xx.max() - xx.min()), 0, 1)
        col = wcols[np.minimum((u * (len(wcols) - 1)).round().astype(int), len(wcols) - 1)]
        k = np.clip((palm + 10 - y) / 14.0, 0, 1)
        flat[y, xx.min():xx.max() + 1] = col * k + flat[y, xx.min():xx.max() + 1] * (1 - k)
    # trim the stub: keep 14 A4-px above the anchor (the overlap band under the forearm)
    cut = int(anchor[1] - 14 / s)
    al[:max(0, cut)] = 0
    prem = np.dstack([flat * al[..., None] / 255, al]).astype(np.float32)
    rot = forearm_axis(side) - stub_axis
    jx, jy = J[f"wrist_{side}"]
    th = np.radians(rot); R = s * np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
    tvec = np.array([jx, jy]) - R @ anchor
    M = np.hstack([R, tvec[:, None]])
    W4, H4 = body["canvas"]
    w = cv2.warpAffine(prem, M, (W4, H4), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
    img = unpremul_u8(w)
    ys, xs = np.nonzero(img[..., 3]); bx0, by0, bx1, by1 = xs.min() - 3, ys.min() - 3, xs.max() + 4, ys.max() + 4
    name = f"{side}_{g}"
    cv2.imwrite(os.path.join(CH, "hands", name + ".png"), cv2.cvtColor(img[by0:by1, bx0:bx1], cv2.COLOR_RGBA2BGRA))
    out[name] = {"file": f"hands/{name}.png", "origin": [int(bx0), int(by0)], "scale_from_a3": round(float(s), 4),
                 "rotation_applied_deg": round(float(rot), 2), "a3_cell": [r, c], "a3_stub_width": round(float(stub_w), 1),
                 "a4_wrist_width": int(a4_wrist(side)), "scaled_wrist_width": round(float(stub_w * s), 1)}
    print(name, out[name])
json.dump({"hands": out, "skin_base": BASE.tolist(), "skin_shadow": SHADOW.tolist()},
          open(os.path.join(CH, "build", "hands.json"), "w"), indent=1)
