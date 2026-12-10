#!/usr/bin/env python3
"""Stage 3 / step 4: write assets/chars/amir/manifest.json (parts, pivots, parents, z, limits, variants)."""
import json, os, sys
import cv2
sys.path.insert(0, os.path.dirname(__file__))
from rig import CH, write_manifest

def size_of(path):
    im = cv2.imread(os.path.join(CH, path), cv2.IMREAD_UNCHANGED); return [im.shape[1], im.shape[0]]

faces = json.load(open(os.path.join(CH, "build", "face.json")))["faces"]
FL = json.load(open(os.path.join(CH, "build", "face_layers.json")))
hands = json.load(open(os.path.join(CH, "build", "hands.json")))["hands"]
body = json.load(open(os.path.join(CH, "build", "body.json")))
extra = {"__parts__": {L: {"origin": FL[L]["neutral"]["origin"], "size": FL[L]["neutral"]["size"]} for L in ("brows", "eyes", "mouth")}}
man = write_manifest(extra)
for p in man["parts"]:
    if p["id"] in ("brows", "eyes", "mouth"):
        L = p["id"]; p["file"] = FL[L]["neutral"]["file"]; p["origin"] = FL[L]["neutral"]["origin"]; p["canvas_size"] = FL[L]["neutral"]["size"]
        p["pivot_local"] = [p["pivot_model"][0] - p["origin"][0], p["pivot_model"][1] - p["origin"][1]]
        p["variants"] = {k: {"file": v["file"], "origin": v["origin"], "size": v["size"],
                             "source": ("A4 (exact)" if k == "neutral_a4" else "synthesised half-closed lids from A2 open + closed eyes" if k == "half"
                                        else "A2 expression sheet, registered by eye centres")} for k, v in FL[L].items()}
        p["default_variant"] = "neutral"
    if p["id"] in ("hand_far", "hand_near"):
        side = p["id"].split("_")[1]
        p["variants"] = {"relaxed_a4": {"file": p["file"], "origin": p["origin"], "size": p["canvas_size"], "source": "A4 (exact)"}}
        for key in [k for k in hands if k.startswith(side + "_")]:
            g = key[len(side) + 1:]; h = hands[key]
            p["variants"][g] = {"file": h["file"], "origin": h["origin"], "size": size_of(h["file"]),
                                "source": f"A3 cell {h['a3_cell']}, flattened to A4 skin tones, scale {h['scale_from_a3']}"}
        p["default_variant"] = "relaxed_a4"
    raw = os.path.join(CH, "parts_raw", p["id"] + ".png")
    if os.path.exists(raw) and p["id"] != "head":
        p["original_size"] = size_of(os.path.join("parts_raw", p["id"] + ".png"))
    if p["id"] == "head":
        p["original_size"] = size_of("parts_raw/head_full.png")
for p in man["parts"]:
    p.setdefault("default_variant", None)
man["directories"] = {"source": "approved artwork copies (A2, A3, A4)", "parts": "rig parts incl. hidden overlap art",
                      "parts_raw": "visible pixels only, before hidden-art painting (backups)",
                      "faces": "swappable eyes+brows+mouth layers", "hands": "swappable hand gestures",
                      "build": "intermediate data (joints, labels, reports)", "tests": "Stage 3 approval sheets"}
json.dump(man, open(os.path.join(CH, "manifest.json"), "w"), indent=1)
print("parts:", len(man["parts"]), "face variants:", len(faces), "hand variants:", 2 * 4)
# browser copy: file:// pages cannot fetch JSON, so the stage loads the manifest as a script
with open(os.path.join(CH, "manifest.js"), "w") as f:
    f.write("window.RIG_MANIFESTS = window.RIG_MANIFESTS || {};\nwindow.RIG_MANIFESTS." + man["character"] + " = " + json.dumps(man) + ";\n")
