#!/usr/bin/env python3
"""Make the voice track cues for an episode.

  python3 engine/tts.py episodes/ep01 [--scenes hook,recap]

Reads script.json, renders one clip per phrase with Kokoro (open model, no cloning of any real voice),
trims silence, and writes build/<ep>/cues.json with absolute times:
  scenes[i] = {id, start, end, phrases:[{spk, text, file, start, end, words:[[w, t0, t1], ...]}]}
Pauses come from the script ("pause" after each phrase), never from a global slow-down.
Model files: KOKORO_DIR (default video/models) must hold kokoro-v1.0.onnx and voices-v1.0.bin
(github.com/thewh1teagle/kokoro-onnx releases, tag model-files-v1.0).
"""
import argparse, json, os, re
import numpy as np, soundfile as sf

LEAD, TAIL, SR = 0.25, 0.3, 24000


def word_times(text, t0, t1):
    words = text.split()
    w8 = [max(1, len(re.sub(r"[^A-Za-z0-9']", "", w))) + (2 if re.search(r"[,.?!:]$", w) else 0) for w in words]
    tot, cur, out = sum(w8), t0, []
    for w, k in zip(words, w8):
        d = (t1 - t0) * k / tot; out.append([w, round(cur, 3), round(cur + d, 3)]); cur += d
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ep"); ap.add_argument("--scenes", default="")
    a = ap.parse_args()
    from kokoro_onnx import Kokoro
    kd = os.environ.get("KOKORO_DIR", os.path.join(os.path.dirname(__file__), "..", "models"))
    k = Kokoro(os.path.join(kd, "kokoro-v1.0.onnx"), os.path.join(kd, "voices-v1.0.bin"))
    spec = json.load(open(os.path.join(a.ep, "script.json")))
    want = set(filter(None, a.scenes.split(",")))
    name = os.path.basename(os.path.normpath(a.ep))
    out_dir = os.path.join(os.path.dirname(__file__), "..", "build", name); os.makedirs(os.path.join(out_dir, "vo"), exist_ok=True)
    t, scenes = 0.0, []
    for sc in spec["scenes"]:
        if want and sc["id"] not in want: continue
        s0, cur, phs = t, t + LEAD, []
        for i, p in enumerate(sc["phrases"]):
            v = spec["voices"][p["spk"]]
            clean = re.sub(r"\s*\|\s*", " ", p["text"]).strip()
            breaks, n = [], 0
            for part in p["text"].split("|")[:-1]:
                n += len(part.split()); breaks.append(n - 1)
            audio, sr = k.create(p.get("say", clean), voice=v["voice"], speed=p.get("speed", v["speed"]), lang="en-us")
            nz = np.where(np.abs(audio) > 0.008)[0]
            audio = audio[max(0, nz[0] - 240): nz[-1] + 960] if len(nz) else audio
            fn = os.path.join(out_dir, "vo", f"{sc['id']}_{i}.wav"); sf.write(fn, audio, sr)
            d = len(audio) / sr
            phs.append({"spk": p["spk"], "text": clean, "file": os.path.abspath(fn), "start": round(cur, 3), "end": round(cur + d, 3),
                        "words": word_times(clean, cur, cur + d), "breaks": breaks})
            cur += d + p.get("pause", 0.3)
        end = cur + TAIL if sc["phrases"] else t + sc.get("hold", 2.5)
        end = max(end, s0 + sc.get("min", 2.0))
        scenes.append({"id": sc["id"], "start": round(s0, 3), "end": round(end, 3), "highlight": sc.get("highlight", ""),
                       "no_captions": sc.get("no_captions", False), "cap": sc.get("cap", "low"), "phrases": phs})
        t = end
    json.dump({"episode": spec["episode"], "title": spec.get("title", ""), "duration": round(t, 3), "scenes": scenes}, open(os.path.join(out_dir, "cues.json"), "w"), indent=1)
    print(f"cues: {len(scenes)} scenes, {t:.2f} s -> {out_dir}/cues.json")


if __name__ == "__main__":
    main()
