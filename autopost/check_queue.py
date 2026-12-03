#!/usr/bin/env python3
"""Check queue.json before pushing. Posts nothing, needs no tokens.

  python3 autopost/check_queue.py        -> lists every item with its status, exits 1 on any error
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).parent
MYT = timezone(timedelta(hours=8))


def main():
    try:
        queue = json.loads((HERE / "queue.json").read_text(encoding="utf-8") or "[]")
    except json.JSONDecodeError as e:
        print(f"ERROR queue.json is not valid JSON: {e}")
        return 1
    state = json.loads((HERE / "state.json").read_text(encoding="utf-8") or "{}") if (HERE / "state.json").exists() else {}
    if not isinstance(queue, list):
        print("ERROR queue.json must be a list [ ... ]")
        return 1
    now = datetime.now(MYT)
    errors, seen = 0, set()
    for i, p in enumerate(queue, 1):
        pid = p.get("id", f"#{i}")
        bad = []
        if not re.fullmatch(r"[A-Za-z0-9_-]+", str(p.get("id", ""))):
            bad.append("id: only letters, numbers, - and _")
        if pid in seen:
            bad.append("id used twice")
        seen.add(pid)
        try:
            due = datetime.strptime(f"{p['date']} {p['time']}", "%Y-%m-%d %H:%M").replace(tzinfo=MYT)
        except (KeyError, ValueError):
            due = None
            bad.append("date YYYY-MM-DD and time HH:MM needed")
        plat, kind, text = p.get("platform"), p.get("type", "text"), p.get("text", "")
        if plat == "threads":
            if kind != "text":
                bad.append("threads type must be text")
            if not 1 <= len(text) <= 500:
                bad.append(f"threads text {len(text)} chars (1-500)")
        elif plat == "instagram":
            if len(text) > 2200:
                bad.append(f"caption {len(text)} chars (max 2200)")
            sl, urls = p.get("slides"), p.get("image_urls")
            if bool(sl) == bool(urls):
                bad.append("give EITHER slides OR image_urls")
            if sl:
                n = len(sl.get("slides", []))
                if not 1 <= n <= 10:
                    bad.append(f"{n} slides (1-10)")
                for j, s in enumerate(sl.get("slides", []), 1):
                    if not s.get("head"):
                        bad.append(f"slide {j} has no head")
                    if s.get("bg", "light") not in ("dark", "light"):
                        bad.append(f"slide {j} bg must be dark or light")
            if urls:
                if kind == "image" and len(urls) != 1:
                    bad.append("image needs exactly 1 url")
                if kind == "carousel" and not 2 <= len(urls) <= 10:
                    bad.append("carousel needs 2-10 urls")
                if any(not u.startswith("https://") for u in urls):
                    bad.append("urls must be https")
        else:
            bad.append("platform must be threads or instagram")
        st = state.get(pid, {}).get("status")
        if st:
            note = st + (f" (try {state[pid].get('tries')}/3: {state[pid].get('error', '')[:80]})" if st == "failed" else "")
            if state[pid].get("no_retry"):
                note += " NO RETRY: check IG by hand, re-queue with a new id only if not live"
        elif due and now - due > timedelta(hours=12):
            note = "TOO LATE, will be marked missed"
        elif due and due <= now:
            note = "due, posts at next run"
        else:
            note = "waiting"
        flag = "ERROR" if bad else "ok"
        errors += bool(bad)
        print(f"{flag:5} {pid:32} {p.get('date')} {p.get('time')} {plat}: {note}")
        for b in bad:
            print(f"      - {b}")
    print(f"\n{len(queue)} items, {errors} with errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
