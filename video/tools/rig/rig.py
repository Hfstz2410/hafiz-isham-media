"""Amir rig: manifest writer + reference renderer (Python, used for Stage 3 tests; the GSAP loader in Stage 4
reads the same manifest.json and must produce the same pixels).
Model space = A4 pixels (1024x1536), origin top-left, y down, ground line y=1471. Angles: + = clockwise on screen."""
import importlib, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import premul, over, unpremul_u8, rot_about, compose

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CH = os.path.join(ROOT, "assets", "chars", os.environ.get("RIG_CHAR", "amir"))

# id: (parent, joint, z, (min, max) degrees, note)
SKELETON = {
    "pelvis":        (None,            "root",          18, (-5, 5),    "root; hidden hip block"),
    "thigh_far":     ("pelvis",        "hip_far",       22, (-6, 6),  ""),
    "shin_far":      ("thigh_far",     "knee_far",      21, (-12, 2),   "knee bend = negative"),
    "foot_far":      ("shin_far",      "ankle_far",     20, (-6, 6),  ""),
    "thigh_near":    ("pelvis",        "hip_near",      25, (-6, 6),  ""),
    "shin_near":     ("thigh_near",    "knee_near",     24, (-12, 2),   "knee bend = negative"),
    "foot_near":     ("shin_near",     "ankle_near",    23, (-6, 6),  ""),
    "torso":         ("pelvis",        "waist",         40, (-6, 6),    ""),
    "neck":          ("torso",         "neck_base",     35, (-6, 6),    ""),
    "head":          ("neck",          "head",          45, (-10, 10),  "face features are a child slot"),
    "brows":         ("head",          "head",          47, (0, 0),     "swappable brows (slide with brows_dy)"),
    "eyes":          ("head",          "head",          46, (0, 0),     "swappable eyes incl. half-closed lids"),
    "mouth":         ("head",          "head",          48, (0, 0),     "swappable mouth"),
    "apron_skirt":   ("pelvis",        "waist",         50, (-4, 4),    "secondary motion"),
    "upperarm_far":  ("torso",         "shoulder_far",  43, (-8, 72),  "reach forward = positive"),
    "forearm_far":   ("upperarm_far",  "elbow_far",     41, (-5, 115),  "elbow flex = positive"),
    "hand_far":      ("forearm_far",   "wrist_far",     42, (-20, 20),  ""),
    "upperarm_near": ("torso",         "shoulder_near", 62, (-8, 60),  "reach forward = positive"),
    "forearm_near":  ("upperarm_near", "elbow_near",    60, (-5, 115),  "elbow flex = positive"),
    "hand_near":     ("forearm_near",  "wrist_near",    61, (-20, 20),  ""),
}

def write_manifest(extra_variants=None):
    body = json.load(open(os.path.join(CH, "build", "body.json")))
    J = body["joints"]
    parts = []
    for pid, (parent, joint, z, lim, note) in SKELETON.items():
        b = body["parts"].get(pid) or (extra_variants or {}).get("__parts__", {}).get(pid)
        if b is None: continue
        jx, jy = J[joint]
        entry = {
            "id": pid, "parent": parent, "view": "q3_left",
            "file": f"parts/{pid}.png",
            "original_size": b.get("raw_size", b["size"]), "canvas_size": b["size"],
            "origin": b["origin"],                       # top-left in model space, rest pose
            "pivot_model": [jx, jy],                     # joint in model space
            "pivot_local": [jx - b["origin"][0], jy - b["origin"][1]],
            "joint": joint, "rot": 0, "z": z, "limits": list(lim), "note": note,
            "variants": {},
        }
        parts.append(entry)
    man = {
        "character": os.environ.get("RIG_CHAR", "amir"), "version": 1, "source": "source rigging pose (approved)",
        "model_space": {"width": body["canvas"][0], "height": body["canvas"][1], "origin": "top-left, y down",
                        "ground_y": 1471, "head_height_px": 276, "units": "A4 pixels, 1:1, no upscale"},
        "angles": "degrees, positive = clockwise on screen, relative to parent, rest pose = 0",
        "view": "q3_left (three-quarter, facing screen-left). far = his right (screen-left), near = his left",
        "transform": "world(part) = world(parent) * rotate(pivot_model, rot); image drawn at origin",
        "joints": J, "parts": parts,
    }
    if extra_variants:
        for p in man["parts"]:
            p["variants"] = extra_variants.get(p["id"], {})
    json.dump(man, open(os.path.join(CH, "manifest.json"), "w"), indent=1)
    return man

_cache = {}
def _img(path):
    if path not in _cache:
        im = cv2.imread(os.path.join(CH, path), cv2.IMREAD_UNCHANGED)
        _cache[path] = premul(cv2.cvtColor(im, cv2.COLOR_BGRA2RGBA))
    return _cache[path]

def world_mats(man, pose):
    byid = {p["id"]: p for p in man["parts"]}
    mats = {}
    def M(pid):
        if pid in mats: return mats[pid]
        p = byid[pid]
        ang = pose.get(pid, 0.0)
        lo, hi = p["limits"]
        if not (lo - 1e-6 <= ang <= hi + 1e-6):
            raise ValueError(f"{pid} angle {ang} outside limits {lo}..{hi}")
        R = rot_about(*p["pivot_model"], ang)
        tx, ty = pose.get(pid + "_dx", 0.0), pose.get(pid + "_dy", 0.0)
        if tx or ty: R = compose(np.array([[1, 0, tx], [0, 1, ty]], float), R)
        if p["parent"]: m = compose(M(p["parent"]), R)
        else:
            off = pose.get("_offset", (0, 0))
            m = compose(np.array([[1, 0, off[0]], [0, 1, off[1]]], float), R)
        mats[pid] = m
        return m
    for p in man["parts"]: M(p["id"])
    return mats

def render(man, pose=None, size=(1024, 1536), shift=(0, 0), scale=1.0, hide=(), only=None):
    """Returns premultiplied float RGBA. pose: {part: deg, '_var': {part: variant}, '_offset': (dx,dy)}"""
    pose = pose or {}
    var = dict(pose.get("_var", {}))
    if "face" in var:   # convenience: one expression for all three face layers (explicit layer values win)
        for k in ("brows", "eyes", "mouth"): var.setdefault(k, var["face"])
    mats = world_mats(man, pose)
    W, H = size
    canvas = np.zeros((H, W, 4), np.float32)
    view = np.array([[scale, 0, shift[0]], [0, scale, shift[1]]], float)
    for p in sorted(man["parts"], key=lambda q: q["z"]):
        if p["id"] in hide or (only and p["id"] not in only): continue
        v = var.get(p["id"])
        if v:
            vd = p["variants"][v]; path, org = vd["file"], vd["origin"]
        else:
            path, org = p["file"], p["origin"]
        if path is None: continue
        im = _img(path)
        T = np.array([[1, 0, org[0]], [0, 1, org[1]]], float)
        A = compose(view, compose(mats[p["id"]], T))
        layer = cv2.warpAffine(im, A, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        canvas = over(canvas, layer)
    return canvas

def on_bg(canvas, rgb):
    bg = np.zeros_like(canvas); bg[..., :3] = np.float32(rgb) / 255; bg[..., 3] = 1
    return unpremul_u8(over(bg, canvas))[..., :3]
