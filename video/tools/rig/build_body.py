#!/usr/bin/env python3
"""Stage 3 / step 1: cut Amir's body from A4 into rig parts.
Every visible A4 pixel belongs to exactly one part (so the rest pose rebuilds A4 exactly).
Hidden overlap art (caps, trousers under the apron, neck under collar...) is painted only where a
higher layer fully covers it in the rest pose, so it is invisible until a joint moves.
Writes: assets/chars/amir/parts/*.png, parts_raw/*.png (unpainted backups), build/body.json"""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import bg_alpha, decontaminate, rgba, refine_alpha

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "chars", "amir")
a4 = cv2.cvtColor(cv2.imread(os.path.join(OUT, "source", "a4.png")), cv2.COLOR_BGR2RGB)
H, W = a4.shape[:2]
BG = np.median(np.concatenate([a4[:20].reshape(-1, 3), a4[-20:].reshape(-1, 3)]), 0)
AL = bg_alpha(a4, BG)
# interior pixels that only *look* like the background (not connected to it) are fully opaque
_n, _lab = cv2.connectedComponents((AL < 0.999).astype(np.uint8), connectivity=4)
_outside = np.isin(_lab, np.unique(np.concatenate([_lab[0], _lab[-1], _lab[:, 0], _lab[:, -1]])))
AL[(AL < 0.999) & ~_outside] = 1.0
DC = decontaminate(a4, AL)
AL = refine_alpha(a4, DC, BG, AL)
R, G, B = [DC[..., i].astype(int) for i in range(3)]
LUM = DC.mean(2)
Y, X = np.mgrid[0:H, 0:W]
FG = AL > 0
SOLID_IN = cv2.erode((AL >= 0.999).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)  # interior, 2 px in

skin = (R > 170) & (R - B > 45)
navy = (B > R + 8) & (R < 110)
dark = (R < 125) & (np.abs(R - B) < 20) & ~navy

# ---------------- joints (A4 model space) ----------------
J = {
    "root": (500, 700), "waist": (495, 648), "neck_base": (505, 352), "head": (503, 318),
    "shoulder_far": (382, 452), "shoulder_near": (640, 447),
    "elbow_far": (325, 615), "elbow_near": (685, 612),
    "wrist_far": (280, 792), "wrist_near": (718, 790),
    "hip_far": (432, 870), "hip_near": (572, 870),
    "knee_far": (425, 1135), "knee_near": (590, 1135),
    "ankle_far": (419, 1395), "ankle_near": (619, 1395),
}

def jaw(x):
    y = np.full(x.shape, 333.0)
    m = (x >= 466) & (x <= 543)
    y[m] = 323 - (x[m] - 470) * 0.425
    return y

seam_far = lambda y: 412 + (y - 390) * (396 - 412) / 200.0     # far shoulder->armpit line
seam_near = lambda y: 608 + (y - 382) * (609 - 608) / 193.0

L = np.full((H, W), "", dtype=object)
def take(name, m):
    m = m & FG & (L == "")
    L[m] = name

# head (hair, face, ears) above the jaw line
take("head", (Y < jaw(X.astype(float))) & (Y < 340) & ~navy)
# neck skin between jaw and the collar cut
take("neck", skin & (Y < 350) & (X >= 455) & (X <= 552))
# arms: far = screen-left (his right), near = screen-right (his left)
RS = 24   # ball-joint radius at the shoulders
def ball(j): return (X - J[j][0]) ** 2 + (Y - J[j][1]) ** 2 <= RS * RS
far_arm = ((Y >= 380) & (Y < 590) & (X < seam_far(Y))) | ((Y >= 590) & (Y < 665) & (X < 392)) | ((Y >= 665) & (Y < 760) & (X < 360)) | ((Y >= 760) & (Y < 960) & (X < 345))
near_arm = ((Y >= 375) & (Y < 650) & (X > seam_near(Y))) | ((Y >= 650) & (Y < 668) & (X >= 615)) | ((Y >= 668) & (X >= 640) & (Y < 960))
# above the shoulder joint the arm keeps only its ball; the rest of the shoulder dome is torso
far_arm &= (Y >= J["shoulder_far"][1] + 10) | ball("shoulder_far")
near_arm &= (Y >= J["shoulder_near"][1] + 10) | ball("shoulder_near")
light = (R > 175) & (G > 165) & (B > 155)
take("upperarm_far", far_arm & ~skin & ~light)
take("upperarm_near", near_arm & ~skin)
take("hand_far", far_arm & (skin | (Y >= 665)) & (Y >= J["wrist_far"][1]))
take("forearm_far", far_arm & (skin | (Y >= 665)))
take("hand_near", near_arm & (skin | (Y >= 668)) & (Y >= J["wrist_near"][1]))
take("forearm_near", near_arm & (skin | (Y >= 668)))
# torso: shirt, chest skin, collar, bib, straps, badge (down to the waistband)
take("torso", Y < 650)
# legs and shoes (dark), split far/near at x=505
shoe = (Y >= 1400) | ((Y >= 1378) & (LUM < 50))
take("foot_far", shoe & (X < 505)); take("foot_near", shoe & (X >= 505))
legpix = (Y >= 1050) | (dark & (Y >= 690))     # below the apron hem everything is leg (incl. soft edge pixels)
RK = 56   # knee ball radius: the thigh owns a disc around the knee, the shin's top follows it when it turns
for sd, xs_ in (("far", X < 505), ("near", X >= 505)):
    kx, ky = J[f"knee_{sd}"]
    kball = (X - kx) ** 2 + (Y - ky) ** 2 <= RK * RK
    take(f"thigh_{sd}", legpix & xs_ & ((Y < ky) | kball))
    take(f"shin_{sd}", legpix & xs_)
# apron skirt: waistband, bow, ties, skirt
take("apron_skirt", Y >= 640)
# stray specks: a small piece of a part that is not connected to the part's main body goes to its neighbour
for _it in range(2):
    for nm in set(L[FG].tolist()):
        m = (L == nm).astype(np.uint8)
        ncc, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        if ncc <= 2: continue
        main = 1 + np.argmax(st[1:, 4])
        for i in range(1, ncc):
            if i == main or st[i, 4] >= 40: continue
            comp = lab == i
            ring = cv2.dilate(comp.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & ~comp & FG
            nb = [v for v in L[ring].tolist() if v not in ("", nm)]
            if nb: L[comp] = max(set(nb), key=nb.count)
left = FG & (L == "")
print("unassigned visible pixels:", int(left.sum()))
assert left.sum() == 0, "every visible pixel must belong to a part"

def median_col(name, cls=None):
    m = (L == name) & (AL >= 0.999)
    if cls is not None: m &= cls
    return np.median(DC[m], 0)

# ---------------- hidden overlap art ----------------
paint = {}   # name -> (mask bool HxW, rgb HxW)
def add_paint(name, mask, colour):
    mask = mask & SOLID_IN
    rgb = np.zeros((H, W, 3), np.uint8); rgb[:] = np.uint8(colour)
    if name in paint:
        m0, c0 = paint[name]; c0[mask] = rgb[mask]; paint[name] = (m0 | mask, c0)
    else:
        paint[name] = (mask, rgb)

def disc(c, r): return (X - c[0]) ** 2 + (Y - c[1]) ** 2 <= r * r
def poly(pts):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(pts)], 1); return m.astype(bool)

NAVY = median_col("torso", navy); SKIN = median_col("forearm_far"); NECK = median_col("neck")
TROU = median_col("thigh_far"); SHOE = median_col("foot_far")
# neck continues up behind the jaw and down behind the collar
add_paint("neck", poly([(468, 262), (544, 262), (548, 372), (464, 372)]), NECK)
# torso: shoulder fill under the near arm; body continues down behind the waistband
add_paint("torso", disc(J["shoulder_near"], 40), NAVY)
ext = np.zeros((H, W, 3), np.uint8)
for y in range(650, 700): ext[y] = DC[646]
m = (Y >= 650) & (Y < 700) & (X >= 398) & (X <= 592)
paint["torso"] = (paint["torso"][0] | (m & SOLID_IN), np.where((m & SOLID_IN)[..., None], ext, paint["torso"][1]))
# far upper arm cap behind the torso
add_paint("upperarm_far", disc(J["shoulder_far"], RS), NAVY)
add_paint("upperarm_near", disc(J["shoulder_near"], RS), NAVY)
add_paint("torso", disc(J["shoulder_far"], 40), NAVY)
# forearm caps inside the cuffs
add_paint("forearm_far", disc(J["elbow_far"], 27) | poly([(296, 615), (352, 615), (356, 660), (291, 660)]), SKIN)
add_paint("forearm_near", disc(J["elbow_near"], 28) | poly([(656, 612), (716, 612), (718, 660), (652, 660)]), SKIN)
# pelvis block and thighs under the apron
add_paint("pelvis", poly([(400, 640), (612, 640), (630, 900), (390, 900)]), TROU)
add_paint("thigh_far", poly([(380, 840), (500, 840), (488, 1060), (373, 1060)]), TROU)
add_paint("thigh_near", poly([(515, 840), (630, 840), (640, 1060), (522, 1060)]), TROU)
# shin caps under the thighs
add_paint("shin_far", disc(J["knee_far"], RK + 4), TROU)
add_paint("shin_near", disc(J["knee_near"], RK + 4), TROU)
# shoes continue up behind the trouser hems
add_paint("foot_far", (Y >= 1362) & (Y < 1400) & (X >= 370) & (X <= 466), SHOE)
add_paint("foot_near", (Y >= 1362) & (Y < 1400) & (X >= 570) & (X <= 664), SHOE)

def add_copy(name, mask):
    """hidden overlap that copies the real art underneath (wrist bands)"""
    mask = mask & SOLID_IN
    if name in paint:
        m0, c0 = paint[name]; c0[mask] = DC[mask]; paint[name] = (m0 | mask, c0)
    else:
        paint[name] = (mask, DC.copy())
# hands carry a 14 px band of real forearm above the wrist (covers the wrist seam when the hand turns)
add_copy("hand_far", (L == "forearm_far") & (Y >= J["wrist_far"][1] - 8))
add_copy("hand_near", (L == "forearm_near") & (Y >= J["wrist_near"][1] - 8))
# forearms end in a round wrist cap hidden under the hand (fills the wedge when the hand turns)
add_paint("forearm_far", disc(J["wrist_far"], 21), SKIN)
add_paint("forearm_near", disc(J["wrist_near"], 21), SKIN)

from rig import SKELETON
ZOWN = np.zeros((H, W), np.int32)
for _n, (_p, _j, _z, _l, _t) in SKELETON.items():
    ZOWN[L == _n] = _z
# ---------------- write parts ----------------
names = ["pelvis", "torso", "neck", "head", "apron_skirt",
         "upperarm_far", "forearm_far", "hand_far", "upperarm_near", "forearm_near", "hand_near",
         "thigh_far", "shin_far", "foot_far", "thigh_near", "shin_near", "foot_near"]
os.makedirs(os.path.join(OUT, "parts"), exist_ok=True); os.makedirs(os.path.join(OUT, "parts_raw"), exist_ok=True)
info = {"canvas": [W, H], "bg": BG.tolist(), "joints": J, "parts": {}}
for n in names:
    vis = (L == n)
    a = np.where(vis, AL, 0.0); rgb = np.where(vis[..., None], DC, 0).astype(np.uint8)
    raw = rgba(rgb, a)
    if n in paint:
        pm, pc = paint[n]; pm = pm & ~vis   # visible art always wins
        # hidden art must sit under a higher layer's opaque pixel in the rest pose, else it is dropped
        pm = pm & (ZOWN > SKELETON[n][2]) & (AL >= 0.999)
        rgb = np.where(pm[..., None], pc, rgb)
        # feather the outer edge of hidden art (only seen once a joint turns) so it is not jagged
        soft = cv2.GaussianBlur(pm.astype(np.float32), (0, 0), 0.8)
        a = np.where(pm, np.maximum(a, np.where(cv2.erode(pm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, 1.0, np.clip(soft * 1.6, 0, 1))), a)
    # drop near-invisible noise: alpha < 0.08 and specks not connected to the part (< 30 px)
    a = np.where(a < 0.08, 0.0, a)
    ncc, lab, st, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), connectivity=8)
    amax = np.zeros(ncc); np.maximum.at(amax, lab.ravel(), a.ravel())
    small = np.isin(lab, [i for i in range(1, ncc) if st[i, 4] < 30 and amax[i] < 0.5])
    a = np.where(small, 0.0, a)
    full = rgba(rgb, a)
    ys, xs = np.nonzero(full[..., 3])
    x0, y0, x1, y1 = xs.min() - 4, ys.min() - 4, xs.max() + 5, ys.max() + 5
    x0, y0 = max(0, x0), max(0, y0)
    cv2.imwrite(os.path.join(OUT, "parts", n + ".png"), cv2.cvtColor(full[y0:y1, x0:x1], cv2.COLOR_RGBA2BGRA))
    ry, rx = np.nonzero(raw[..., 3])
    if len(ry):
        cv2.imwrite(os.path.join(OUT, "parts_raw", n + ".png"),
                    cv2.cvtColor(raw[ry.min():ry.max() + 1, rx.min():rx.max() + 1], cv2.COLOR_RGBA2BGRA))
    info["parts"][n] = {"origin": [int(x0), int(y0)], "size": [int(x1 - x0), int(y1 - y0)],
                        "visible_px": int(vis.sum()), "hidden_px": int((full[..., 3] > 0).sum() - vis.sum())}
    print(f"{n:14s} origin {x0,y0} size {x1-x0}x{y1-y0} visible {vis.sum()} hidden {info['parts'][n]['hidden_px']}")
os.makedirs(os.path.join(OUT, "build"), exist_ok=True)
json.dump(info, open(os.path.join(OUT, "build", "body.json"), "w"), indent=1)
# label map preview for inspection
pal = {n: np.uint8(np.random.RandomState(i * 7 + 3).randint(40, 255, 3)) for i, n in enumerate(names)}
prev = np.full((H, W, 3), 255, np.uint8)
for n in names: prev[L == n] = pal[n]
cv2.imwrite(os.path.join(OUT, "build", "labels.png"), cv2.cvtColor(prev, cv2.COLOR_RGB2BGR))
