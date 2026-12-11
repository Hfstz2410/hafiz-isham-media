#!/usr/bin/env python3
"""Generic body cut for any cast member (same method as Amir's build_body.py, driven by tools/rig/chars/<name>.py).
Usage: python3 build_char.py hana
The config sets: SOURCE, J (joints), jaw(x), cloth classifier, arm regions, torso cut, leg split, shoe/leg rules, paints.
All characters are cut in the 'facing screen-left' orientation (like Amir); characters drawn facing left but meant to
face right are flipped at placement time (place.flip), so far = their right arm, near = their left arm."""
import importlib, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import bg_alpha, decontaminate, rgba, refine_alpha
from rig import SKELETON

name = sys.argv[1]
cfg = importlib.import_module(f"chars.{name}")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "chars", name)
img = cv2.cvtColor(cv2.imread(os.path.join(OUT, "source", cfg.SOURCE)), cv2.COLOR_BGR2RGB)
H, W = img.shape[:2]
BG = np.median(np.concatenate([img[:20].reshape(-1, 3), img[-20:].reshape(-1, 3)]), 0)
AL = bg_alpha(img, BG)
_n, _lab = cv2.connectedComponents((AL < 0.999).astype(np.uint8), connectivity=4)
_outside = np.isin(_lab, np.unique(np.concatenate([_lab[0], _lab[-1], _lab[:, 0], _lab[:, -1]])))
_sizes = np.bincount(_lab.ravel())
_small = _sizes[_lab] < 300          # only small enclosed specks are filled; big enclosed holes (a lens over the backdrop) stay clear
AL[(AL < 0.999) & ~_outside & _small] = 1.0
DC = decontaminate(img, AL)
AL = refine_alpha(img, DC, BG, AL)
# flat backdrop (std < 1): anything clearly off the backdrop is solid; only a 1 px rim stays soft
# (protects light-grey hair that sits close to the grey backdrop colour)
_d = np.sqrt(((img.astype(np.float32) - np.float32(BG)) ** 2).sum(2))
_inner = cv2.erode((_d > 9).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
_n2, _lab2 = cv2.connectedComponents((_d <= 9).astype(np.uint8), connectivity=4)
_bgcomp = np.bincount(_lab2.ravel()) >= 300; _bgcomp[0] = False
_inner &= ~cv2.dilate(_bgcomp[_lab2].astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
_fill = np.zeros((H + 2, img.shape[1] + 2), np.uint8)
AL[_inner] = 1.0
DC[_inner] = img[_inner]
R, G, B = [DC[..., i].astype(int) for i in range(3)]
LUM = DC.mean(2)
Y, X = np.mgrid[0:H, 0:W]
FG = AL > 0
SOLID_IN = cv2.erode((AL >= 0.999).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
skin = (R > 170) & (R - B > 45) & (R - G > 40)   # excludes beige aprons
cloth = cfg.cloth(R, G, B)           # shirt / sleeve colour class
dark = (LUM < 110) & ~cloth & ~skin   # trousers, shoes, hair
J = cfg.J
L = np.full((H, W), "", dtype=object)
def take(nm, m):
    m = m & FG & (L == ""); L[m] = nm
RS = cfg.RS
def ball(j): return (X - J[j][0]) ** 2 + (Y - J[j][1]) ** 2 <= RS * RS

take("head", (Y < cfg.jaw(X.astype(float))) & ~(cloth & (Y >= getattr(cfg, "HEAD_CLOTH_FROM_Y", 0))) & (Y < cfg.HEAD_MAX_Y))
take("neck", skin & (Y < cfg.NECK_CUT) & (X >= cfg.NECK_X[0]) & (X <= cfg.NECK_X[1]))
far_arm, near_arm = cfg.arms(X, Y)
far_arm &= (Y >= J["shoulder_far"][1] + 10) | ball("shoulder_far")
near_arm &= (Y >= J["shoulder_near"][1] + 10) | ball("shoulder_near")
light = cfg.apron(R, G, B) if hasattr(cfg, "apron") else ((R > 175) & (G > 160) & (B > 130) & ~skin)
if getattr(cfg, "SKIN_ELBOW", False):
    # short sleeves: split the arm geometrically; the upper arm owns a ball around the elbow (like the knees)
    if getattr(cfg, "ARM_EXCLUDE_CLOTH", False):        # vest edges / trousers never travel with the arm
        far_arm &= ~cloth & ~dark; near_arm &= ~cloth & ~dark
    for sd, arm in (("far", far_arm), ("near", near_arm)):
        sx, sy = J[f"shoulder_{sd}"]; ex, ey = J[f"elbow_{sd}"]; wx, wy = J[f"wrist_{sd}"]
        dx, dy = wx - sx, wy - sy; n = np.hypot(dx, dy); dx, dy = dx / n, dy / n
        ux, uy = wx - ex, wy - ey; n2 = np.hypot(ux, uy); ux, uy = ux / n2, uy / n2
        before_elbow = ((X - ex) * dx + (Y - ey) * dy) < 0
        eball = (X - ex) ** 2 + (Y - ey) ** 2 <= cfg.RE ** 2
        before_wrist = ((X - wx) * ux + (Y - wy) * uy) < 0
        take(f"upperarm_{sd}", arm & ~light & (before_elbow | eball))
        take(f"hand_{sd}", arm & ~before_wrist)
        take(f"forearm_{sd}", arm)
else:
    take("upperarm_far", far_arm & ~skin & ~light)
    take("upperarm_near", near_arm & ~skin & ~light)
    take("hand_far", far_arm & (skin | (Y >= cfg.CUFF_Y)) & (Y >= J["wrist_far"][1]))
    take("forearm_far", far_arm & (skin | (Y >= cfg.CUFF_Y)))
    take("hand_near", near_arm & (skin | (Y >= cfg.CUFF_Y)) & (Y >= J["wrist_near"][1]))
    take("forearm_near", near_arm & (skin | (Y >= cfg.CUFF_Y)))
take("torso", Y < cfg.TORSO_CUT)
shoe = cfg.shoe(Y, LUM)
take("foot_far", shoe & (X < cfg.LEG_X)); take("foot_near", shoe & (X >= cfg.LEG_X))
legpix = cfg.legpix(Y, dark)
RK = cfg.RK
for sd, xs_ in (("far", X < cfg.LEG_X), ("near", X >= cfg.LEG_X)):
    kx, ky = J[f"knee_{sd}"]
    kball = (X - kx) ** 2 + (Y - ky) ** 2 <= RK * RK
    take(f"thigh_{sd}", legpix & xs_ & ((Y < ky) | kball))
    take(f"shin_{sd}", legpix & xs_)
take("apron_skirt", Y >= cfg.TORSO_CUT - 10)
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
assert left.sum() == 0

def median_col(nm, cls=None):
    m = (L == nm) & (AL >= 0.999)
    if cls is not None: m &= cls
    return np.median(DC[m], 0)
paint = {}
def add_paint(nm, mask, colour):
    mask = mask & SOLID_IN
    rgb = np.zeros((H, W, 3), np.uint8); rgb[:] = np.uint8(colour)
    if nm in paint:
        m0, c0 = paint[nm]; c0[mask] = rgb[mask]; paint[nm] = (m0 | mask, c0)
    else: paint[nm] = (mask, rgb)
def add_copy(nm, mask):
    mask = mask & SOLID_IN
    if nm in paint:
        m0, c0 = paint[nm]; c0[mask] = DC[mask]; paint[nm] = (m0 | mask, c0)
    else: paint[nm] = (mask, DC.copy())
def disc(c, r): return (X - c[0]) ** 2 + (Y - c[1]) ** 2 <= r * r
def poly(pts):
    m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.int32(pts)], 1); return m.astype(bool)
C = dict(CLOTH=median_col("torso", cloth), SKIN=median_col("forearm_far"), HANDSKIN=median_col("hand_far", skin), NECK=median_col("neck"),
         TROU=median_col("thigh_far"), SHOE=median_col("foot_far"))
# shared hidden art (same rules as Amir)
add_paint("upperarm_far", disc(J["shoulder_far"], RS), C["CLOTH"]); add_paint("upperarm_near", disc(J["shoulder_near"], RS), C["CLOTH"])
add_paint("torso", disc(J["shoulder_far"], 40), C["CLOTH"]); add_paint("torso", disc(J["shoulder_near"], 40), C["CLOTH"])
for sd in ("far", "near"):
    add_paint(f"forearm_{sd}", disc(J[f"elbow_{sd}"], cfg.ELBOW_R), C["SKIN"])
    add_paint(f"forearm_{sd}", disc(J[f"wrist_{sd}"], cfg.WRIST_R), C["HANDSKIN"])
    add_copy(f"hand_{sd}", (L == f"forearm_{sd}") & (Y >= J[f"wrist_{sd}"][1] - 8))
    add_paint(f"shin_{sd}", disc(J[f"knee_{sd}"], RK + 4), C["TROU"])
ext = np.zeros((H, W, 3), np.uint8)
for y in range(cfg.TORSO_CUT, cfg.TORSO_CUT + 50): ext[y] = DC[cfg.TORSO_CUT - 4]
m = (Y >= cfg.TORSO_CUT) & (Y < cfg.TORSO_CUT + 50) & (X >= cfg.TORSO_EXT_X[0]) & (X <= cfg.TORSO_EXT_X[1]) & SOLID_IN
paint["torso"] = (paint["torso"][0] | m, np.where(m[..., None], ext, paint["torso"][1]))
print({k: np.round(v).tolist() for k, v in C.items()})
cfg.paints(add_paint, disc, poly, X, Y, C)

ZOWN = np.zeros((H, W), np.int32)
for _n, (_p, _j, _z, _l, _t) in SKELETON.items(): ZOWN[L == _n] = _z
names = ["pelvis", "torso", "neck", "head", "apron_skirt", "upperarm_far", "forearm_far", "hand_far",
         "upperarm_near", "forearm_near", "hand_near", "thigh_far", "shin_far", "foot_far", "thigh_near", "shin_near", "foot_near"]
for d in ("parts", "parts_raw", "build"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
info = {"canvas": [W, H], "bg": BG.tolist(), "joints": J, "parts": {}}
for n in names:
    vis = (L == n)
    a = np.where(vis, AL, 0.0); rgb = np.where(vis[..., None], DC, 0).astype(np.uint8)
    raw = rgba(rgb, a)
    if n in paint:
        pm, pc = paint[n]; pm = pm & ~vis & (ZOWN > SKELETON[n][2]) & (AL >= 0.999)
        rgb = np.where(pm[..., None], pc, rgb)
        soft = cv2.GaussianBlur(pm.astype(np.float32), (0, 0), 0.8)
        a = np.where(pm, np.maximum(a, np.where(cv2.erode(pm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, 1.0, np.clip(soft * 1.6, 0, 1))), a)
    a = np.where(a < 0.08, 0.0, a)
    ncc, lab, st, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), connectivity=8)
    amax = np.zeros(ncc); np.maximum.at(amax, lab.ravel(), a.ravel())
    a = np.where(np.isin(lab, [i for i in range(1, ncc) if st[i, 4] < 30 and amax[i] < 0.5]), 0.0, a)
    full = rgba(rgb, a)
    ys, xs = np.nonzero(full[..., 3])
    if not len(ys): raise SystemExit(f"part {n} is empty")
    x0, y0, x1, y1 = max(0, xs.min() - 4), max(0, ys.min() - 4), xs.max() + 5, ys.max() + 5
    cv2.imwrite(os.path.join(OUT, "parts", n + ".png"), cv2.cvtColor(full[y0:y1, x0:x1], cv2.COLOR_RGBA2BGRA))
    ry, rx = np.nonzero(raw[..., 3])
    if len(ry): cv2.imwrite(os.path.join(OUT, "parts_raw", n + ".png"), cv2.cvtColor(raw[ry.min():ry.max() + 1, rx.min():rx.max() + 1], cv2.COLOR_RGBA2BGRA))
    info["parts"][n] = {"origin": [int(x0), int(y0)], "size": [int(x1 - x0), int(y1 - y0)], "visible_px": int(vis.sum())}
json.dump(info, open(os.path.join(OUT, "build", "body.json"), "w"), indent=1)
pal = {n: np.uint8(np.random.RandomState(i * 7 + 3).randint(40, 255, 3)) for i, n in enumerate(names)}
prev = np.full((H, W, 3), 255, np.uint8)
for n in names: prev[L == n] = pal[n]
cv2.imwrite(os.path.join(OUT, "build", "labels.png"), cv2.cvtColor(prev, cv2.COLOR_RGB2BGR))
print("ok", name, {n: info["parts"][n]["visible_px"] for n in names})
