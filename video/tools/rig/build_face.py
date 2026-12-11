#!/usr/bin/env python3
"""Stage 3 / step 2: keep the A4 master head; make eyes+brows+mouth a swappable 'face' layer.
- head.png becomes the A4 head with the features painted out (flat skin), backup kept in parts_raw/head_full.png
- face variants: neutral = A4's own features (exact); other expressions = A2 features registered to A4 by
  eye centres (similarity transform), so head scale/position never change between expressions.
Writes parts/head.png, faces/*.png, build/face.json"""
import importlib, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import bg_alpha, decontaminate

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CH = os.path.join(ROOT, "assets", "chars", os.environ.get("RIG_CHAR", "amir"))
body = json.load(open(os.path.join(CH, "build", "body.json")))
ho = body["parts"]["head"]["origin"]

def load_rgba(p):
    im = cv2.imread(p, cv2.IMREAD_UNCHANGED); return cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA)

head = load_rgba(os.path.join(CH, "parts", "head.png"))
if not os.path.exists(os.path.join(CH, "parts_raw", "head_full.png")):
    cv2.imwrite(os.path.join(CH, "parts_raw", "head_full.png"), cv2.cvtColor(head, cv2.COLOR_RGBA2BGRA))
head = load_rgba(os.path.join(CH, "parts_raw", "head_full.png"))
hH, hW = head.shape[:2]
# model-space boxes for features (A4)
_CFG = importlib.import_module("chars." + os.environ.get("RIG_CHAR", "amir")) if os.environ.get("RIG_CHAR", "amir") != "amir" else None
EYE_BOX = _CFG.EYE_BOX if _CFG else (399, 155, 532, 232)     # brows + eyes
MOUTH_BOX = _CFG.MOUTH_BOX if _CFG else (420, 262, 500, 296)
NOSE_X = _CFG.NOSE_X if _CFG else (428, 464)

def boxmask(shape, box, off):
    m = np.zeros(shape[:2], bool); x0, y0, x1, y1 = box
    m[y0 - off[1]:y1 - off[1], x0 - off[0]:x1 - off[0]] = True; return m

def feature_layer(rgb, skin, region, core_t=45.0):
    """Split rgb (over flat skin) into a feature layer (F, alpha) such that rgb = a*F + (1-a)*skin."""
    I = rgb.astype(np.float32); S = np.float32(skin)
    d = np.sqrt(((I - S) ** 2).sum(2))
    core = (d > core_t) & region
    support = cv2.dilate(core.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool) & region
    _, lab = cv2.distanceTransformWithLabels((~core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core); lut = np.zeros((lab.max() + 1, 3), np.float32); lut[1:len(ys) + 1] = I[ys, xs]
    F = np.where(core[..., None], I, lut[lab])
    Fb = F - S; den = np.maximum((Fb ** 2).sum(2), 1)
    a = np.clip(((I - S) * Fb).sum(2) / den, 0, 1)
    a[~support] = 0; a[core] = 1; a[a < 0.06] = 0
    return F, a, core, support

# ---------- A4: master head, features ----------
H4 = head[..., :3]
FACEM = head[..., 3] == 255
if _CFG and getattr(_CFG, "FACE_EXCLUDE_GREY", False):
    h = H4.astype(int); sat = h.max(2) - h.min(2)
    hair = (sat < 28) & (h.mean(2) > 120)
    hair = cv2.morphologyEx(hair.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    FACEM &= ~cv2.dilate(hair.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
region4 = (boxmask(head.shape, EYE_BOX, ho) | boxmask(head.shape, MOUTH_BOX, ho)) & FACEM
ring = cv2.dilate(region4.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool) & ~region4 & (head[..., 3] == 255)
cand = H4[ring].astype(int); skin_mask = (cand[:, 0] > 200) & (cand[:, 0] - cand[:, 2] > 80)
SKIN4 = np.median(cand[skin_mask], 0)
F4, A4a, core4, sup4 = feature_layer(H4, SKIN4, region4)
# painted-out head: feature support -> flat skin (exactly what a = 0 composites onto)
base = head.copy(); base[sup4, :3] = np.uint8(SKIN4)
cv2.imwrite(os.path.join(CH, "parts", "head.png"), cv2.cvtColor(base, cv2.COLOR_RGBA2BGRA))
os.makedirs(os.path.join(CH, "faces"), exist_ok=True)

def clean_face(a, origin_model):
    """drop bits that are not eyes/brows/mouth: the nose top and hair slivers at the box edges"""
    n, lab, st, cen = cv2.connectedComponentsWithStats((a > 0.15).astype(np.uint8), connectivity=8)
    for i in range(1, n):
        x, y, w, h, area = st[i]; cx, cy = cen[i][0] + origin_model[0], cen[i][1] + origin_model[1]
        mx0, my0 = x + origin_model[0], y + origin_model[1]; mx1 = mx0 + w
        nose = NOSE_X[0] <= cx <= NOSE_X[1] and EYE_BOX[1] + 40 <= cy <= MOUTH_BOX[1] and w < 24
        sliver = area < 150 and (my0 <= EYE_BOX[1] + 2 or mx0 <= EYE_BOX[0] + 2 or mx1 >= EYE_BOX[2] - 2)
        if nose or sliver:
            a[cv2.dilate((lab == i).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 0
    return a

def save_face(name, F, a, origin_model):
    a = clean_face(a.copy(), origin_model)
    out = np.dstack([np.clip(F, 0, 255).astype(np.uint8), np.clip(a * 255 + .5, 0, 255).astype(np.uint8)])
    ys, xs = np.nonzero(out[..., 3]); x0, y0, x1, y1 = max(0, xs.min() - 3), max(0, ys.min() - 3), xs.max() + 4, ys.max() + 4
    cv2.imwrite(os.path.join(CH, "faces", name + ".png"), cv2.cvtColor(out[y0:y1, x0:x1], cv2.COLOR_RGBA2BGRA))
    return {"file": f"faces/{name}.png", "origin": [int(origin_model[0] + x0), int(origin_model[1] + y0)]}

faces = {"neutral_a4": save_face("neutral_a4", F4, A4a, ho)}

def eye_centres(F, a, core, off):
    """two eye blobs: dark, taller than wide, below the brows"""
    dark = core & (F.mean(2) < 110)
    n, lab, st, cen = cv2.connectedComponentsWithStats(dark.astype(np.uint8))
    cands = [(st[i, 4], cen[i]) for i in range(1, n) if st[i, 3] > 0.8 * st[i, 2] and st[i, 4] > 60]
    cands = sorted(cands, key=lambda c: -c[0])[:2]
    pts = sorted([c[1] + np.array(off, float) for c in cands], key=lambda p: p[0])
    return pts

e4 = eye_centres(F4, A4a, core4 & boxmask(head.shape, EYE_BOX, ho), ho)
print("A4 eyes", [p.round(1).tolist() for p in e4])

# ---------- A2 sheet ----------
a2 = cv2.cvtColor(cv2.imread(os.path.join(CH, "source", _CFG.FACE_SHEET if _CFG else "a2.png")), cv2.COLOR_BGR2RGB)
BG2 = np.median(np.concatenate([a2[:10].reshape(-1, 3), a2[-10:].reshape(-1, 3)]), 0)
a2s = cv2.medianBlur(a2, 3)   # kill the paper grain before splitting features
cells = {"neutral": (0, 0), "eager": (0, 1), "tense": (0, 2), "hesitant": (1, 0), "worried": (1, 1),
         "relieved": (1, 2), "smile": (2, 0), "thinking": (2, 1), "closed": (2, 2)}
if _CFG: cells = _CFG.CELLS
dark2 = (a2.astype(int).sum(2) < 250)
if _CFG and getattr(_CFG, "REG_SILHOUETTE", False):   # light hair: register cells on the whole head silhouette
    dark2 = np.abs(a2.astype(int) - BG2.astype(int)).sum(2) > 40
def cell_origin(r, c):
    sub = dark2[r * 418:(r + 1) * 418, c * 418:(c + 1) * 418]; yy, xx = np.nonzero(sub)
    return np.array([c * 418 + xx.min(), r * 418 + yy.min()], float)
# refine registration on the hair silhouette (hair never changes between cells)
def hair_mask(r, c, o):
    x, y = int(o[0]), int(o[1]); m = dark2[y:y + 120, x - 10:x + 250]; return m.astype(np.float32)
o0 = cell_origin(0, 0); ref = hair_mask(0, 0, o0)
reg = {}
for k, (r, c) in cells.items():
    o = cell_origin(r, c); best = (1e9, 0, 0)
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            m = hair_mask(r, c, o + (dx, dy)); e = np.abs(m - ref).sum()
            if e < best[0]: best = (e, dx, dy)
    reg[k] = o + (best[1], best[2])
    iou_m = hair_mask(r, c, reg[k]) > 0
    print(f"{k:9s} cell offset {reg[k] - reg['neutral']} hair IoU {((iou_m & (ref > 0)).sum() / ((iou_m | (ref > 0)).sum())):.3f}")

# A2 neutral landmarks in A2 coords
def a2_features(k):
    o = reg[k]; x, y = int(o[0]) - 40, int(o[1])
    crop = a2s[y:y + 360, x:x + 320]
    # A2 feature boxes: mapped from A4 boxes through the inverse similarity (set below), fallback broad
    return crop, (x, y)
crop0, off0 = a2_features("neutral")
ring2 = np.zeros(crop0.shape[:2], bool); ring2[150:260, 60:240] = True
c2 = crop0[ring2].astype(int); sk = (c2[:, 0] > 190) & (c2[:, 0] - c2[:, 2] > 70)
SKIN2 = np.median(c2[sk], 0)
print("skin A4", SKIN4, "skin A2", SKIN2)
_b = _CFG.FACE_BROAD if _CFG else (100, 290, 40, 200)
broad = np.zeros(crop0.shape[:2], bool); broad[_b[0]:_b[1], _b[2]:_b[3]] = True
F0, a0, core0, _ = feature_layer(crop0, SKIN2, broad)
e2 = eye_centres(F0, a0, core0 & (np.arange(crop0.shape[0])[:, None] < 230), off0)
print("A2 eyes", [p.round(1).tolist() for p in e2])
# similarity A2 -> A4 from the two eye centres
v2 = e2[1] - e2[0]; v4 = e4[1] - e4[0]
s = np.linalg.norm(v4) / np.linalg.norm(v2); th = np.arctan2(v4[1], v4[0]) - np.arctan2(v2[1], v2[0])
Rm = s * np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]])
t = e4[0] - Rm @ e2[0]
SIM = np.hstack([Rm, t[:, None]])
print(f"A2->A4 scale {s:.3f} rotation {np.degrees(th):.2f} deg")
inv = cv2.invertAffineTransform(SIM)
def to_a2(pt): return inv[:, :2] @ np.array(pt, float) + inv[:, 2]

report = {"a2_to_a4": {"scale": s, "rot_deg": float(np.degrees(th)), "matrix": SIM.tolist()}, "faces": {}}
for k in cells:
    if k == "neutral_a4": continue
    crop, off = a2_features(k)
    # A4 feature boxes mapped into this cell's crop
    reg_ = np.zeros(crop.shape[:2], bool)
    for bx in (EYE_BOX, MOUTH_BOX):
        p0 = to_a2((bx[0], bx[1])) - off + (reg[k] - reg["neutral"]); p1 = to_a2((bx[2], bx[3])) - off + (reg[k] - reg["neutral"])
        reg_[max(0, int(p0[1])):int(p1[1]) + 1, max(0, int(p0[0])):int(p1[0]) + 1] = True
    F, a, core, _ = feature_layer(crop, SKIN2, reg_)
    # colour: shift A2 feature colours so A2 skin -> A4 skin is consistent (features keep their darkness)
    F = F + (np.float32(SKIN4) - np.float32(SKIN2)) * (1 - np.clip((np.float32(SKIN2) - F).mean(2, keepdims=True) / 120, 0, 1))
    # warp into A4 head-local space: crop px -> A2 px (+off, minus cell shift) -> A4 model -> head local
    shift = reg[k] - reg["neutral"]
    T1 = np.array([[1, 0, off[0] - shift[0]], [0, 1, off[1] - shift[1]], [0, 0, 1]], float)
    S3 = np.vstack([SIM, [0, 0, 1]])
    T2 = np.array([[1, 0, -ho[0]], [0, 1, -ho[1]], [0, 0, 1]], float)
    M = (T2 @ S3 @ T1)[:2]
    prem = np.dstack([F * a[..., None], a]).astype(np.float32)
    w = cv2.warpAffine(prem, M, (hW, hH), flags=cv2.INTER_LINEAR)
    aw = w[..., 3] * FACEM; Fw = np.where(aw[..., None] > 1e-4, w[..., :3] / np.maximum(aw[..., None], 1e-4), 0)
    name = k
    faces[name] = save_face(name, Fw, aw, ho)
    ec = eye_centres(Fw, aw, (aw > 0.9) & boxmask(head.shape, EYE_BOX, ho), ho) if k not in ("closed",) else []
    report["faces"][name] = {"eye_centres": [p.round(2).tolist() for p in ec]}
report["a4_eyes"] = [p.round(2).tolist() for p in e4]
report["skin_a4"] = SKIN4.tolist(); report["skin_a2"] = SKIN2.tolist()
json.dump({"faces": faces, "report": report}, open(os.path.join(CH, "build", "face.json"), "w"), indent=1)
for k, v in report["faces"].items():
    if v["eye_centres"] and len(v["eye_centres"]) == 2:
        dd = [np.linalg.norm(np.array(v["eye_centres"][i]) - e4[i]) for i in range(2)]
        print(f"{k:10s} eye-centre offset vs A4 neutral: {dd[0]:.2f}, {dd[1]:.2f} px")

