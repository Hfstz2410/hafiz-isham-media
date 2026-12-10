#!/usr/bin/env python3
"""Frame-accurate renderer: drives stage.html with seek(t) and captures each frame with headless Chromium.

  python3 engine/render.py episodes/ep01 --stills hook@1.0,quote@6 --out build/ep01/stills
  python3 engine/render.py episodes/ep01 --scenes hook,recap --out build/ep01/preview.mp4
  python3 engine/render.py episodes/ep01 --out build/ep01/full.mp4            (whole episode)

Needs build/<ep>/cues.json (engine/tts.py) and engine/mix.py for sound. Deterministic: the GSAP timeline is
paused and seeked to t = frame / 30; nothing runs on wall-clock time.
"""
import argparse, json, os, subprocess, sys
from playwright.sync_api import sync_playwright

FPS, W, H = 30, 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ep"); ap.add_argument("--out", required=True)
    ap.add_argument("--scenes", default=""); ap.add_argument("--stills", default="")
    ap.add_argument("--crf", default="18")
    a = ap.parse_args()
    name = os.path.basename(os.path.normpath(a.ep))
    build = os.path.join(HERE, "..", "build", name)
    cues = json.load(open(os.path.join(build, "cues.json")))
    url = "file://" + os.path.join(HERE, "stage.html") + f"?ep={name}"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        pg.add_init_script(f"window.CUES = {json.dumps(cues)};")
        pg.on("pageerror", lambda e: print("PAGE ERROR:", e, file=sys.stderr))
        pg.goto(url); pg.wait_for_function("window.READY === true", timeout=30000)
        pg.evaluate("document.fonts.ready.then(() => true)")
        if a.stills:
            os.makedirs(a.out, exist_ok=True)
            for item in a.stills.split(","):
                sid, t = item.split("@"); sc = next(s for s in cues["scenes"] if s["id"] == sid)
                pg.evaluate(f"seek({sc['start'] + float(t)})")
                pg.screenshot(path=os.path.join(a.out, f"{sid}_{t}.jpg"), type="jpeg", quality=92)
            print("stills ->", a.out); b.close(); return
        want = [s for s in cues["scenes"] if not a.scenes or s["id"] in a.scenes.split(",")]
        t0, t1 = want[0]["start"], want[-1]["end"]
        n = int(round((t1 - t0) * FPS))
        silent = a.out + ".video.tmp.mp4"
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-b:v", "12M", "-maxrate", "16M", "-bufsize", "24M", "-pix_fmt", "yuv420p",
                               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", silent], stdin=subprocess.PIPE)
        for i in range(n):
            pg.evaluate(f"seek({t0 + i / FPS})")
            ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
            if i % 150 == 0: print(f"frame {i}/{n}", flush=True)
        ff.stdin.close(); ff.wait(); b.close()
        if ff.returncode: sys.exit("ffmpeg failed")
    mix = os.path.join(build, f"mix_{t0:.2f}_{t1:.2f}.wav")
    subprocess.run([sys.executable, os.path.join(HERE, "mix.py"), a.ep, "--start", str(t0), "--end", str(t1), "--out", mix], check=True)
    tmp = a.out + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, a.out); os.remove(silent)
    print(f"done {a.out} ({t1 - t0:.2f} s, {n} frames)")


if __name__ == "__main__":
    main()
