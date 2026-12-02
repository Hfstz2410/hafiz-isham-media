#!/usr/bin/env python3
"""Draw Instagram slides for queue items that carry a "slides" block. Free, zero Claude tokens.

  python render.py plan   -> prints how many items need drawing (sets GITHUB_OUTPUT n=...)
  python render.py run    -> draws them into autopost/media/<id>/slide-N.jpg

Queue item example:
  {"id":"2026-12-03-ig-0753","date":"2026-12-03","time":"07:53","platform":"instagram",
   "type":"carousel","text":"caption",
   "slides":{"handle":"@hafiz.isham","slides":[{"bg":"dark","head":"...","body":"..."}]}}
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
QUEUE = Path(os.environ.get("QUEUE_FILE", HERE / "queue.json"))
STATE = Path(os.environ.get("STATE_FILE", HERE / "state.json"))
MEDIA = Path(os.environ.get("MEDIA_DIR", HERE / "media"))
MYT = timezone(timedelta(hours=8))


def load(path, default):
    return json.loads(path.read_text()) if path.exists() and path.read_text().strip() else default


def todo():
    queue, state = load(QUEUE, []), load(STATE, {})
    now = datetime.now(MYT)
    out = []
    for p in queue:
        if p.get("platform") != "instagram" or not p.get("slides"):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_-]+", p["id"]):
            print(f"skip {p['id']}: id may only use letters, numbers, - and _")
            continue
        if state.get(p["id"], {}).get("status") in ("posted", "missed"):
            continue
        due = datetime.strptime(f"{p['date']} {p['time']}", "%Y-%m-%d %H:%M").replace(tzinfo=MYT)
        if due < now - timedelta(hours=12) or due > now + timedelta(hours=36):
            continue
        n = len(p["slides"]["slides"])
        if all((MEDIA / p["id"] / f"slide-{i}.jpg").exists() for i in range(1, n + 1)):
            continue
        out.append(p)
    return out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "plan"
    items = todo()
    if cmd == "plan":
        print(len(items))
        gh = os.environ.get("GITHUB_OUTPUT")
        if gh:
            with open(gh, "a") as f:
                f.write(f"n={len(items)}\n")
        return 0
    for p in items:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as t:
            json.dump(p["slides"], t)
        out = MEDIA / p["id"]
        subprocess.run([sys.executable, str(HERE / "render_slides.py"), t.name, str(out)], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
