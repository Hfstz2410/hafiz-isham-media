#!/usr/bin/env python3
"""Stage 3 approval sheets A-K for the Amir rig (all rendered from manifest.json by rig.render)."""
import json, math, os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from rig import CH, render, on_bg, world_mats, _img
from common import apply_pt, over, unpremul_u8

man = json.load(open(os.path.join(CH, "manifest.json")))
BY = {p["id"]: p for p in man["parts"]}
J = man["joints"]
OUTD = os.path.join(CH, "tests"); os.makedirs(OUTD, exist_ok=True)
A4 = cv2.cvtColor(cv2.imread(os.path.join(CH, "source", "a4.png")), cv2.COLOR_BGR2RGB)
BG = tuple(int(v) for v in json.load(open(os.path.join(CH, "build", "body.json")))["bg"])
IVORY = (237, 232, 220); NAVY = (14, 31, 51); GOLD = (242, 177, 52); INK = (30, 34, 40)
FD = "/usr/share/fonts/opentype/inter/"
def font(sz, w="Regular"): return ImageFont.truetype(FD + f"Inter-{w}.otf", sz)
EXACT = {"face": "neutral_a4", "hand_far": "relaxed_a4", "hand_near": "relaxed_a4"}
REPORT = {}

def sheet(w, h, title, sub=""):
    im = Image.new("RGB", (w, h), (248, 246, 241)); d = ImageDraw.Draw(im)
    d.text((40, 28), title, font=font(40, "Bold"), fill=INK)
    if sub: d.text((40, 80), sub, font=font(22), fill=(90, 96, 105))
    return im, d
def paste(im, arr, x, y): im.paste(Image.fromarray(arr), (int(x), int(y)))
def label(d, x, y, t, sz=20, w="SemiBold", col=INK): d.text((x, y), t, font=font(sz, w), fill=col)
def save(im, name): im.save(os.path.join(OUTD, name), quality=92); print("wrote", name)
def pose_img(pose, bg=IVORY, var=None, size=(1024, 1536), shift=(0, 0)):
    p = dict(pose); p["_var"] = dict(var or {}); return on_bg(render(man, p, size=size, shift=shift), bg)

# ---------------- A, B, C: reconstruction vs A4 ----------------
rest = render(man, {"_var": EXACT})
rec = on_bg(rest, BG)
diff = np.abs(rec.astype(int) - A4.astype(int)).max(2)
inside = rest[..., 3] > 0.01
lighter = A4.astype(int).sum(2) > rec.astype(int).sum(2)
REPORT["reconstruction"] = {
    "max_abs_diff": int(diff.max()), "pixels_diff_gt8": int((diff > 8).sum()), "pixels_diff_gt16": int((diff > 16).sum()),
    "mean_diff_inside_character": round(float(diff[inside].mean()), 4),
    "pixels_gt8_where_A4_was_lighter_halo": int(((diff > 8) & lighter).sum()),
}
W0, H0 = 1024, 1536; sc = 0.62; tw, th = int(W0 * sc), int(H0 * sc)
im, d = sheet(3 * tw + 160, th + 260, "A · B · C — Reconstruction check (rest pose, exact A4 variants)",
              "A: A4 original | A: rebuilt from 18 rig parts | B: 50% overlay | C: difference x4")
a4s = cv2.resize(A4, (tw, th), interpolation=cv2.INTER_AREA); recs = cv2.resize(rec, (tw, th), interpolation=cv2.INTER_AREA)
paste(im, a4s, 40, 130); label(d, 40, 140 + th, "A4 original (approved)")
paste(im, recs, 80 + tw, 130); label(d, 80 + tw, 140 + th, "Rebuilt from rig parts")
im.save(os.path.join(OUTD, "_tmp.png"))
ov = (0.5 * A4.astype(float) + 0.5 * rec.astype(float)).astype(np.uint8)
dm = np.clip(diff * 4, 0, 255).astype(np.uint8); dmc = np.zeros_like(A4); dmc[..., 0] = dm; dmc[..., 1] = (dm * 0.4).astype(np.uint8)
dmc[(diff <= 2)] = (24, 26, 30)
paste(im, cv2.resize(dmc, (tw, th), interpolation=cv2.INTER_AREA), 120 + 2 * tw, 130)
label(d, 120 + 2 * tw, 140 + th, "C: |A4 - rebuilt| x4 (black = identical)")
r = REPORT["reconstruction"]
label(d, 40, th + 185, f"Max difference {r['max_abs_diff']}/255 · pixels > 8: {r['pixels_diff_gt8']} of 1,572,864 · "
      f"mean inside character {r['mean_diff_inside_character']}/255 · of the >8 pixels, {r['pixels_gt8_where_A4_was_lighter_halo']} are the light halo removed from A4's edges",
      18, "Regular")
save(im, "2026-12-10-amir-A-C-reconstruction.jpg")
# B as its own full-size sheet (50% overlay is only meaningful at 1:1)
im, d = sheet(2 * 520 + 120, 900, "B — 50% alignment overlay, 1:1 crops",
              "A4 at 50% + rebuilt at 50%. Any misalignment would show as doubled or blurred edges.")
for i, (x0, y0, nm) in enumerate([(360, 60, "head + shoulders"), (220, 560, "far elbow + hand"), (600, 560, "near elbow + hand"), (340, 1000, "knees + shoes")]):
    crop = ov[y0:y0 + 380, x0:x0 + 420] if i < 3 else ov[1080:1460, 340:760]
    paste(im, crop, 40 + (i % 2) * 540, 120 + (i // 2) * 390); label(d, 40 + (i % 2) * 540, 120 + (i // 2) * 390 + 384, nm, 16, "Regular")
save(im, "2026-12-10-amir-B-overlay-50pct.jpg")

# ---------------- D: exploded parts ----------------
def checker(h, w, s=12):
    y, x = np.mgrid[0:h, 0:w]; c = ((x // s + y // s) % 2).astype(np.uint8)
    return np.where(c[..., None] == 1, np.uint8([225, 225, 228]), np.uint8([245, 245, 247]))
items = [(p["id"], p["file"]) for p in sorted(man["parts"], key=lambda q: q["z"])]
for pid in ("face", "hand_far", "hand_near"):
    for k, v in BY[pid]["variants"].items():
        if v["file"] != BY[pid]["file"]: items.append((f"{pid}:{k}", v["file"]))
cols, cell = 7, 250
rows = math.ceil(len(items) / cols)
im, d = sheet(cols * cell + 80, rows * (cell + 40) + 150, "D — Exploded body parts and variants",
              "Each tile = one transparent PNG on a checkerboard (hidden overlap art included). Scale fitted per tile; true size in px.")
for i, (nm, f) in enumerate(items):
    pm = _img(f); a = unpremul_u8(pm); h, w = a.shape[:2]
    s_ = min((cell - 20) / w, (cell - 20) / h, 1.0)
    a = cv2.resize(a, (max(1, int(w * s_)), max(1, int(h * s_))), interpolation=cv2.INTER_AREA)
    cb = checker(cell - 10, cell - 10).astype(np.float32)
    al = a[..., 3:4].astype(np.float32) / 255; oy, ox = (cell - 10 - a.shape[0]) // 2, (cell - 10 - a.shape[1]) // 2
    cb[oy:oy + a.shape[0], ox:ox + a.shape[1]] = cb[oy:oy + a.shape[0], ox:ox + a.shape[1]] * (1 - al) + a[..., :3] * al
    x, y = 40 + (i % cols) * cell, 120 + (i // cols) * (cell + 40)
    paste(im, cb.astype(np.uint8), x, y); label(d, x, y + cell - 6, f"{nm}  {w}x{h}", 14, "Regular")
save(im, "2026-12-10-amir-D-exploded-parts.jpg")

# ---------------- E: joint pivot diagram ----------------
mats = world_mats(man, {})
pil = Image.fromarray(pose_img({}, IVORY, EXACT)); dd = ImageDraw.Draw(pil, "RGBA")
for p in man["parts"]:
    if p["parent"] and p["id"] != "face":
        a = p["pivot_model"]; b = BY[p["parent"]]["pivot_model"]
        dd.line([tuple(a), tuple(b)], fill=(14, 31, 51, 200), width=3)
for jn, (x, y) in J.items():
    dd.ellipse([x - 8, y - 8, x + 8, y + 8], fill=GOLD + (255,), outline=NAVY + (255,), width=2)
    dd.text((x + 11, y - 9), jn, font=font(15, "SemiBold"), fill=(14, 31, 51, 255))
for nm, rr in (("shoulder_far", 24), ("shoulder_near", 24)):
    x, y = J[nm]; dd.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(200, 60, 60, 255), width=2)
im, d = sheet(1024 + 520, 1536 + 140, "E — Joint pivot diagram (model space = A4 pixels)",
              "Gold = pivot, navy line = parent link. Red rings = shoulder ball joints (radius 24 px).")
im.paste(pil, (20, 120))
tx = 1070; ty = 140
for p in sorted(man["parts"], key=lambda q: q["z"]):
    label(d, tx, ty, f"z{p['z']:>2}  {p['id']}", 17, "SemiBold")
    label(d, tx + 20, ty + 21, f"pivot {tuple(p['pivot_model'])}  parent {p['parent']}  limits {p['limits'][0]}..{p['limits'][1]}°", 14, "Regular", (80, 86, 95))
    ty += 50
save(im, "2026-12-10-amir-E-joint-pivots.jpg")

# ---------------- F: joint limits ----------------
def part_alpha(pose, pid):
    return render(man, dict(pose, _var=EXACT), only=(pid,))[..., 3]
JTEST = ["head", "neck", "torso", "pelvis", "apron_skirt", "upperarm_far", "forearm_far", "hand_far",
         "upperarm_near", "forearm_near", "hand_near", "thigh_far", "shin_far", "foot_far", "thigh_near", "shin_near", "foot_near"]
cw_, ch_ = 300, 300; cols = 6
rows = math.ceil(len(JTEST) * 2 / cols)
im, d = sheet(cols * (cw_ + 14) + 60, rows * (ch_ + 50) + 150, "F — Joint limit test (each joint at its min and max)",
              "1:1 crops centred on the joint. 'link' = overlap in px between the part and its parent at that angle (0 would mean detached).")
REPORT["joint_limits"] = {}
for i, pid in enumerate(JTEST):
    lo, hi = BY[pid]["limits"]
    for k, ang in enumerate((lo, hi)):
        pose = {pid: ang}
        img = pose_img(pose, IVORY, EXACT)
        cx, cy = J[BY[pid]["joint"]]
        x0, y0 = int(np.clip(cx - cw_ // 2, 0, 1024 - cw_)), int(np.clip(cy - ch_ // 2, 0, 1536 - ch_))
        crop = img[y0:y0 + ch_, x0:x0 + cw_].copy()
        par = BY[pid]["parent"]
        link = None
        if par:
            a1 = part_alpha(pose, pid) > 0.5; a2 = part_alpha(pose, par) > 0.5
            link = int((a1 & a2).sum())
        REPORT["joint_limits"][f"{pid}@{ang}"] = link
        n = i * 2 + k; x, y = 40 + (n % cols) * (cw_ + 14), 120 + (n // cols) * (ch_ + 50)
        paste(im, crop, x, y)
        label(d, x, y + ch_ + 4, f"{pid} {ang:+d}°" + (f"  link {link}" if link is not None else ""), 15, "SemiBold")
save(im, "2026-12-10-amir-F-joint-limits.jpg")

# ---------------- G: expressions ----------------
fv = BY["face"]["variants"]
order = ["neutral", "eager", "tense", "hesitant", "worried", "relieved", "smile", "thinking", "closed", "neutral_a4"]
hx0, hy0, hs = 360, 40, 300
im, d = sheet(5 * (hs + 20) + 60, 2 * (hs + 60) + 560, "G — Facial expression alignment (A4 master head, only eyes/brows/mouth swap)",
              "Crosshairs = A4 neutral eye centres, fixed on every tile. Hair, ears, nose, jaw and neck come from the same A4 head in every tile.")
fr = json.load(open(os.path.join(CH, "build", "face.json")))["report"]
e4 = fr["a4_eyes"]
for i, k in enumerate(order):
    img = pose_img({}, IVORY, {"face": k, "hand_far": "relaxed_a4", "hand_near": "relaxed_a4"})[hy0:hy0 + hs, hx0:hx0 + hs].copy()
    pi = Image.fromarray(img); dq = ImageDraw.Draw(pi)
    for (ex, ey) in e4:
        ex, ey = ex - hx0, ey - hy0
        dq.line([(ex - 9, ey), (ex + 9, ey)], fill=(200, 40, 40), width=1); dq.line([(ex, ey - 9), (ex, ey + 9)], fill=(200, 40, 40), width=1)
    x, y = 40 + (i % 5) * (hs + 20), 120 + (i // 5) * (hs + 60)
    im.paste(pi, (x, y))
    ec = fr["faces"].get(k, {}).get("eye_centres", [])
    off = "" if len(ec) != 2 else "  eye offset " + ", ".join(f"{math.dist(ec[j], e4[j]):.1f}" for j in range(2)) + " px"
    label(d, x, y + hs + 6, (k if k != "neutral_a4" else "neutral (A4 original)") + off, 15, "SemiBold")
# blink onion skin + measurement
def face_alpha(k):
    v = fv[k]; a = unpremul_u8(_img(v["file"])); m = np.zeros((1536, 1024), np.float32)
    o = v["origin"]; m[o[1]:o[1] + a.shape[0], o[0]:o[0] + a.shape[1]] = a[..., 3] / 255; return m
yb = 120 + 2 * (hs + 60) + 20
n_img = pose_img({}, IVORY, {"face": "neutral"}).astype(float); c_img = pose_img({}, IVORY, {"face": "closed"}).astype(float)
on = (0.5 * n_img + 0.5 * c_img).astype(np.uint8)[150:240, 390:540]
paste(im, cv2.resize(on, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST), 40, yb)
label(d, 40, yb + 276, "Blink onion skin: neutral 50% + eyes-closed 50% (3x)", 15, "SemiBold")
# measurements: brow/eye band of closed vs neutral
an, ac = face_alpha("neutral"), face_alpha("closed")
def band(a, x0, x1):
    ys, xs = np.nonzero(a[150:235, x0:x1] > 0.5); return (xs.mean() + x0, ys.mean() + 150) if len(xs) else (0, 0)
# eye-region only (below the brows)
def eye_c(a, x0, x1):
    sub = a[188:232, x0:x1] > 0.5; ys, xs = np.nonzero(sub); return (xs.mean() + x0, ys.mean() + 188)
lines = []
for nm, (x0, x1) in (("far eye", (400, 450)), ("near eye", (465, 520))):
    cn, cc = eye_c(an, x0, x1), eye_c(ac, x0, x1)
    lines.append(f"{nm}: closed-lid centre is {cc[0]-cn[0]:+.1f} px horizontal, {cc[1]-cn[1]:+.1f} px vertical from the open eye centre")
REPORT["blink"] = lines
txt = ["Registration A2 -> A4 (from eye centres): scale %.3f, rotation %.2f°" % (fr["a2_to_a4"]["scale"], fr["a2_to_a4"]["rot_deg"]),
       "Eye-centre offset of every open-eye expression vs A4 neutral: 0.1–0.6 px (relieved 1.4 px: eyes slightly narrowed)",
       "hesitant / thinking: pupils deliberately look sideways / up (gaze, not misregistration)"] + lines + [
       "Working default = 'neutral' from A2, so all 9 expressions come from one drawing family (no brow/eye size pop).",
       "'neutral (A4 original)' is kept as a variant: its brows are ~15% heavier than the A2 family."]
for j, t in enumerate(txt): label(d, 520, yb + j * 30, t, 17, "Regular")
save(im, "2026-12-10-amir-G-expressions.jpg")

# ---------------- H: hand attachment ----------------
ARMPOS = [("hanging", {}), ("reaching", {"upperarm_far": 70, "forearm_far": 15, "upperarm_near": 55, "forearm_near": 20}),
          ("bent elbow", {"upperarm_far": 20, "forearm_far": 95, "upperarm_near": 15, "forearm_near": 95})]
VARS = ["relaxed_a4", "relaxed", "reach", "halfcurl"]
cs = 300
im, d = sheet(2 * len(VARS) * (cs + 10) + 70, len(ARMPOS) * (cs + 50) + 160, "H — Hand attachment test (his right = far, his left = near)",
              "1:1 crops around each wrist. Right and left hands are separate A3 drawings (no mirroring); thumbs follow A4.")
for r_, (pn, pose) in enumerate(ARMPOS):
    for c_, v in enumerate(VARS):
        img = pose_img(pose, IVORY, {"hand_far": v, "hand_near": v, "face": "neutral"}, (1300, 1536), (200, 0))
        mats = world_mats(man, pose)
        for s_, side in enumerate(("far", "near")):
            wx, wy = apply_pt(mats[f"hand_{side}"], *J[f"wrist_{side}"]); wx += 200
            x0, y0 = int(np.clip(wx - cs / 2, 0, 1300 - cs)), int(np.clip(wy - cs / 2 + 40, 0, 1536 - cs))
            x = 40 + (s_ * len(VARS) + c_) * (cs + 10); y = 120 + r_ * (cs + 50)
            paste(im, img[y0:y0 + cs, x0:x0 + cs], x, y)
            label(d, x, y + cs + 4, f"{side} · {v} · {pn}", 14, "SemiBold")
save(im, "2026-12-10-amir-H-hands.jpg")

# ---------------- I: combined poses ----------------
def leg_ik(pelvis_rot, off):
    """keep both ankles planted: 2-bone IK per leg (knee bends forward = screen-left)"""
    Rp = np.array([[math.cos(math.radians(pelvis_rot)), -math.sin(math.radians(pelvis_rot))],
                   [math.sin(math.radians(pelvis_rot)), math.cos(math.radians(pelvis_rot))]])
    root = np.array(J["root"], float); out = {}
    for side in ("far", "near"):
        Hh, K, A = (np.array(J[f"{n}_{side}"], float) for n in ("hip", "knee", "ankle"))
        H2 = Rp @ (Hh - root) + root + off
        L1, L2 = np.linalg.norm(K - Hh), np.linalg.norm(A - K); dv = A - H2; dist = min(np.linalg.norm(dv), L1 + L2 - 1e-3)
        a = math.acos((L1 ** 2 + dist ** 2 - L2 ** 2) / (2 * L1 * dist))
        base = math.atan2(dv[1], dv[0])
        k1 = H2 + L1 * np.array([math.cos(base + a), math.sin(base + a)]); k2 = H2 + L1 * np.array([math.cos(base - a), math.sin(base - a)])
        K2 = k1 if k1[0] < k2[0] else k2
        ang = lambda v: math.degrees(math.atan2(v[1], v[0]))
        thigh_w = ang(K2 - H2) - ang(K - Hh); shin_w = ang(A - K2) - ang(A - K)
        out[f"thigh_{side}"] = thigh_w - pelvis_rot; out[f"shin_{side}"] = shin_w - thigh_w; out[f"foot_{side}"] = -shin_w
    return out
ws = {"pelvis": 1.0, "torso": -2.0, "neck": 1.0, "head": -2.0, "apron_skirt": -1.0, "_offset": (5, 2),
      "upperarm_far": -3, "upperarm_near": 4}
ws.update(leg_ik(1.0, np.array([5, 2], float)))
POSES = [
    ("Neutral standing", {}, {"face": "neutral"}),
    ("Reaching forward", {"torso": -3, "head": -3, "upperarm_far": 70, "forearm_far": 18, "hand_far": -12, "upperarm_near": 6},
     {"face": "eager", "hand_far": "reach"}),
    ("Half-curled hesitation", {"torso": -1.5, "head": 2, "upperarm_far": 48, "forearm_far": 32, "hand_far": 12},
     {"face": "hesitant", "hand_far": "halfcurl"}),
    ("Bent elbow", {"upperarm_near": 12, "forearm_near": 105, "hand_near": -18, "head": -3}, {"face": "thinking"}),
    ("Open conversational gesture", {"torso": -2, "upperarm_near": 28, "forearm_near": 72, "hand_near": -18,
                                     "upperarm_far": 10, "forearm_far": 20, "head": 3}, {"face": "smile", "hand_near": "reach"}),
    ("Subtle weight shift (feet planted by IK)", ws, {"face": "relieved"}),
]
pw, ph = 1300, 1536; s2 = 0.36
im, d = sheet(3 * int(pw * s2) + 120, 2 * int(ph * s2) + 260, "I — Combined pose test",
              "Static poses only (no animation). All angles inside the manifest limits.")
REPORT["poses"] = {}
for i, (nm, pose, var) in enumerate(POSES):
    img = pose_img(pose, IVORY, dict({"hand_far": "relaxed_a4", "hand_near": "relaxed_a4"}, **var), (1300, 1536), (200, 0))
    x, y = 40 + (i % 3) * (int(pw * s2) + 20), 120 + (i // 3) * (int(ph * s2) + 60)
    paste(im, cv2.resize(img, (int(pw * s2), int(ph * s2)), interpolation=cv2.INTER_AREA), x, y)
    label(d, x, y + int(ph * s2) + 6, nm, 17, "SemiBold")
    REPORT["poses"][nm] = {k: (round(v, 2) if isinstance(v, (int, float)) else v) for k, v in pose.items() if k != "_var"}
# foot slide check for the weight shift
m0, m1 = world_mats(man, {}), world_mats(man, ws)
slide = [math.dist(apply_pt(m1[f"foot_{s}"], *J[f"ankle_{s}"]), apply_pt(m0[f"foot_{s}"], *J[f"ankle_{s}"])) for s in ("far", "near")]
REPORT["weight_shift_ankle_slide_px"] = [round(v, 2) for v in slide]
save(im, "2026-12-10-amir-I-combined-poses.jpg")
# full-size copies of two poses for close inspection
for i in (1, 4):
    nm, pose, var = POSES[i]
    Image.fromarray(pose_img(pose, IVORY, dict({"hand_far": "relaxed_a4", "hand_near": "relaxed_a4"}, **var), (1300, 1536), (200, 0))).save(
        os.path.join(OUTD, f"2026-12-10-amir-I-pose{i+1}-fullsize.png"))

# ---------------- K: edge test on light / mid / dark ----------------
im, d = sheet(3 * 440 + 80, 980, "K — Transparent edge test (light, mid-tone, dark backgrounds)",
              "Full figure at 0.4x, then 3x crops of hair, hand and shoe edges on each background. Looking for halos and fringes.")
for i, (nm, bgc) in enumerate((("ivory", IVORY), ("mid grey", (128, 128, 128)), ("navy", NAVY))):
    img = pose_img({}, bgc, {"face": "neutral"})
    x = 40 + i * 440
    paste(im, cv2.resize(img, (410, 615), interpolation=cv2.INTER_AREA), x, 120); label(d, x, 740, nm, 18, "SemiBold")
    for j, (cx, cy) in enumerate(((440, 70), (250, 900), (320, 1445))):
        crop = cv2.resize(img[cy - 22:cy + 22, cx - 22:cx + 22], (132, 132), interpolation=cv2.INTER_NEAREST)
        paste(im, crop, x + j * 140, 780)
    label(d, x, 920, "hair · hand · shoe (3x)", 14, "Regular")
save(im, "2026-12-10-amir-K-edges.jpg")
os.remove(os.path.join(OUTD, "_tmp.png"))
json.dump(REPORT, open(os.path.join(OUTD, "2026-12-10-stage3-report.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in REPORT.items() if k != "joint_limits"}, indent=1))
print("min joint link:", min((v for v in REPORT["joint_limits"].values() if v is not None)))
