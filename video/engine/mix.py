#!/usr/bin/env python3
"""Mix voice + music bed + sound effects for a time range of an episode (all sounds made in code: free to use).

  python3 engine/mix.py episodes/ep01 --start 0 --end 13.3 --out mix.wav

episodes/<ep>/sfx.json: [{"scene": "hook", "at": "p1.start+0.2", "fx": "printer", "gain": -18}, ...]
"at" uses: start | end | pN.start | pN.end, plus/minus seconds. Room tone per scene: {"scene": id, "room": "cafe"|"memory"|"none"}.
Targets: voice on top, music -22 dB under speech / -14 dB in gaps, final -14 LUFS, true peak -1 dBTP.
"""
import argparse, json, os, re, subprocess
import numpy as np, soundfile as sf

SR = 48000
rng = np.random.default_rng(7)  # deterministic noise


def db(x): return 10 ** (x / 20)


def lowpass(x, a):  # one-pole, a in (0,1): smaller = darker
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x): acc += a * (v - acc); y[i] = acc
    return y


def fx(kind, sr=SR):
    t = lambda d: np.arange(int(d * sr)) / sr
    if kind == "printer":   # receipt printer: buzzy clicks then tear
        tt = t(0.42); s = np.sign(np.sin(2 * np.pi * 52 * tt)) * (rng.random(len(tt)) * 0.6 + 0.4) * 0.5
        s *= np.where(tt < 0.34, 1, 0) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * tt) ** 2)
        tear = rng.standard_normal(len(tt)) * np.exp(-(tt - 0.36) ** 2 / 0.0008) * 0.8
        return lowpass(s + tear, 0.35)
    if kind == "whoosh":
        tt = t(0.6); n = rng.standard_normal(len(tt)); env = np.sin(np.pi * tt / 0.6) ** 2
        return lowpass(n * env, 0.08) * 3
    if kind == "flash":     # soft shimmer for the memory cut
        tt = t(0.9); env = np.exp(-tt * 4)
        return sum(np.sin(2 * np.pi * f * tt) for f in (880, 1320, 1760)) * env * 0.15
    if kind == "tick":
        tt = t(0.05); return np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 120) * 0.6
    if kind == "thump":     # low hit when the hand freezes
        tt = t(0.5); return np.sin(2 * np.pi * (70 - 30 * tt) * tt) * np.exp(-tt * 9) * 1.2
    if kind == "steps":     # 4 soft footsteps
        out = np.zeros(int(1.5 * sr))
        for k in range(4):
            tt = t(0.12); s = lowpass(rng.standard_normal(len(tt)), 0.15) * np.exp(-tt * 40) * 1.5
            o = int(k * 0.32 * sr); out[o:o + len(s)] += s
        return out
    if kind == "pop":
        tt = t(0.12); return np.sin(2 * np.pi * (600 + 900 * tt) * tt) * np.exp(-tt * 40) * 0.5
    raise ValueError(kind)


def room(kind, n):
    if kind == "none": return np.zeros(n)
    base = lowpass(rng.standard_normal(n), 0.02 if kind == "memory" else 0.06) * (6 if kind == "memory" else 4)
    if kind == "cafe":  # distant cup clinks on a fixed grid
        for k in range(int(n / SR / 1.7)):
            o = int((k * 1.7 + (k * 0.37) % 0.9) * SR); tt = np.arange(int(0.08 * SR)) / SR
            c = np.sin(2 * np.pi * (2600 + 300 * (k % 3)) * tt) * np.exp(-tt * 60) * 0.12
            base[o:o + len(c)] += c[: max(0, n - o)]
    return base


def at(expr, sc):
    m = re.fullmatch(r"(start|end|p(\d+)\.(start|end))\s*([+-]\s*[\d.]+)?", expr.strip())
    base = sc[m.group(1)] if not m.group(2) else sc["phrases"][int(m.group(2))][m.group(3)]
    return base + (float(m.group(4).replace(" ", "")) if m.group(4) else 0)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ep"); ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float); ap.add_argument("--out", required=True); a = ap.parse_args()
    name = os.path.basename(os.path.normpath(a.ep))
    cues = json.load(open(os.path.join(os.path.dirname(__file__), "..", "build", name, "cues.json")))
    end = a.end or cues["duration"]; n = int((end - a.start) * SR) + SR
    vo, sfx, amb = np.zeros(n), np.zeros(n), np.zeros(n)
    plan = json.load(open(os.path.join(a.ep, "sfx.json"))) if os.path.exists(os.path.join(a.ep, "sfx.json")) else []
    scenes = {s["id"]: s for s in cues["scenes"]}
    for s in cues["scenes"]:
        for p in s["phrases"]:
            x, sr = sf.read(p["file"])
            if sr != SR: x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
            o = int((p["start"] - a.start) * SR)
            if o + len(x) <= 0 or o >= n: continue
            lo = max(0, -o); vo[o + lo:o + len(x)] += x[lo: n - o]
    for item in plan:
        sc = scenes.get(item["scene"])
        if not sc: continue
        if "room" in item:
            o0, o1 = int((sc["start"] - a.start) * SR), int((sc["end"] - a.start) * SR)
            lo, hi = max(0, o0), min(n, o1)
            if hi > lo: amb[lo:hi] += room(item["room"], o1 - o0)[lo - o0: hi - o0] * db(item.get("gain", -30))
            continue
        x = fx(item["fx"]) * db(item.get("gain", -18)); o = int((at(item["at"], sc) - a.start) * SR)
        if 0 <= o < n: sfx[o:o + len(x)] += x[: n - o]
    # music bed: warm pad, C-Am-F-G at 78 bpm, ducked by the voice envelope
    tt = (np.arange(n) / SR) + a.start; bar = 4 * 60 / 78
    chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    idx = (tt // bar).astype(int) % 4; ph = (tt % bar) / bar
    env = np.minimum(1, ph / 0.15) * np.minimum(1, (1 - ph) / 0.15)
    mus = np.zeros(n)
    for j in range(3):
        f = np.array([chords[i][j] for i in range(4)])[idx]
        mus += (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(2 * np.pi * f / 2 * tt)) * env
    mus = mus / (np.abs(mus).max() + 1e-9)
    speech = np.convolve((np.abs(vo) > 0.01).astype(float), np.ones(int(0.35 * SR)) / (0.35 * SR), "same") > 0.04
    gain = np.where(speech, db(-24), db(-15)); gain = np.convolve(gain, np.ones(4800) / 4800, "same")
    vo_n = vo / (np.abs(vo).max() + 1e-9) * 0.8
    mix = vo_n + mus * gain * 0.8 + sfx + amb
    mix = mix[: int((end - a.start) * SR)]
    raw = a.out + ".raw.wav"; sf.write(raw, mix / (np.abs(mix).max() + 1e-9) * 0.8, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-14:TP=-1:LRA=7", "-ar", str(SR), a.out], check=True)
    os.remove(raw); print("mix ->", a.out)


if __name__ == "__main__":
    main()
