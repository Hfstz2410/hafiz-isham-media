#!/usr/bin/env python3
"""Post due items from queue.json to Threads and Instagram.

queue.json  = written by Claude (the CMO). Only ever appended to.
state.json  = written by this script. Records posted / missed / failed per id.

Zero Claude tokens are used here. Run: python3 post.py
Test without posting: DRY_RUN=1 python3 post.py
"""
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import api

HERE = Path(__file__).parent
QUEUE = Path(os.environ.get("QUEUE_FILE", HERE / "queue.json"))
STATE = Path(os.environ.get("STATE_FILE", HERE / "state.json"))
MYT = timezone(timedelta(hours=8))
MAX_AGE_H = 12   # older than this and still unposted -> marked "missed", never posted late
MAX_TRIES = 3
DRY = os.environ.get("DRY_RUN") == "1"
SLEEP = 0 if os.environ.get("NO_SLEEP") == "1" else 1


def load(path, default):
    if path.exists() and path.read_text().strip():
        return json.loads(path.read_text())
    return default


def validate(p):
    plat, kind = p["platform"], p.get("type", "text")
    if plat == "threads":
        if kind != "text":
            raise ValueError("threads: only type=text is supported (text-only plan)")
        if not p.get("text") or len(p["text"]) > 500:
            raise ValueError("threads text must be 1-500 chars")
    elif plat == "instagram":
        urls = p.get("image_urls", [])
        if kind == "image" and len(urls) != 1:
            raise ValueError("instagram image needs exactly 1 image_url")
        if kind == "carousel" and not 2 <= len(urls) <= 10:
            raise ValueError("instagram carousel needs 2-10 image_urls")
        if kind not in ("image", "carousel"):
            raise ValueError("instagram type must be image or carousel")
        if any(not u.startswith("https://") for u in urls):
            raise ValueError("image_urls must be public https URLs")
        if len(p.get("text", "")) > 2200:
            raise ValueError("instagram caption max 2200 chars")
    else:
        raise ValueError("platform must be threads or instagram")


def post_threads(p):
    tok = api.need("THREADS_TOKEN")
    uid = api.http("GET", f"{api.THREADS_API}/me", {"fields": "id", "access_token": tok})["id"]
    c = api.http("POST", f"{api.THREADS_API}/{uid}/threads",
                 {"media_type": "TEXT", "text": p["text"], "access_token": tok})["id"]
    time.sleep(SLEEP * 5)
    return api.http("POST", f"{api.THREADS_API}/{uid}/threads_publish",
                    {"creation_id": c, "access_token": tok})["id"]


def ig_wait(container, tok):
    for _ in range(30):
        s = api.http("GET", f"{api.IG_API}/{container}", {"fields": "status_code", "access_token": tok})
        code = s.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise api.ApiError(f"container {container} status {code}")
        time.sleep(SLEEP * 4)
    raise api.ApiError(f"container {container} not ready in time")


def post_instagram(p):
    tok = api.need("IG_TOKEN")
    uid = api.ig_user(tok)
    caption = p.get("text", "")
    if p["type"] == "image":
        c = api.http("POST", f"{api.IG_API}/{uid}/media",
                     {"image_url": p["image_urls"][0], "caption": caption, "access_token": tok})["id"]
    else:
        kids = []
        for u in p["image_urls"]:
            k = api.http("POST", f"{api.IG_API}/{uid}/media",
                         {"image_url": u, "is_carousel_item": "true", "access_token": tok})["id"]
            ig_wait(k, tok)
            kids.append(k)
        c = api.http("POST", f"{api.IG_API}/{uid}/media",
                     {"media_type": "CAROUSEL", "children": ",".join(kids),
                      "caption": caption, "access_token": tok})["id"]
    ig_wait(c, tok)
    try:
        return api.http("POST", f"{api.IG_API}/{uid}/media_publish",
                        {"creation_id": c, "access_token": tok})["id"]
    except api.ApiError:
        # Meta sometimes returns an error although the post went live. Never retry a live post.
        time.sleep(SLEEP * 10)
        try:
            s = api.http("GET", f"{api.IG_API}/{c}", {"fields": "status_code", "access_token": tok})
        except api.ApiError:
            s = {}
        if s.get("status_code") == "PUBLISHED":
            return f"published-container-{c}"
        raise


def url_ok(url):
    """True when the public URL answers 200 (Instagram can only fetch public https images)."""
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20) as r:
            return r.status == 200
    except Exception:
        return False


def resolve_images(p):
    """If the item has "slides" and no image_urls, point to the drawn files in this repo and wait until they are public."""
    if p["platform"] != "instagram" or not p.get("slides") or p.get("image_urls"):
        return p
    repo = os.environ.get("GITHUB_REPOSITORY") or os.environ.get("MEDIA_REPO")
    if not repo:
        raise ValueError("slides needs GITHUB_REPOSITORY (or MEDIA_REPO=owner/repo)")
    branch = os.environ.get("GITHUB_REF_NAME") or os.environ.get("MEDIA_BRANCH", "main")
    n = len(p["slides"]["slides"])
    urls = [f"https://raw.githubusercontent.com/{repo}/{branch}/autopost/media/{p['id']}/slide-{i}.jpg"
            for i in range(1, n + 1)]
    if not DRY:
        for u in urls:
            for _ in range(12):
                if url_ok(u):
                    break
                time.sleep(SLEEP * 5)
            else:
                raise api.ApiError(f"image not public yet: {u} (repo must be public and render must have run)")
    q = dict(p)
    q["image_urls"] = urls
    q["type"] = "image" if n == 1 else "carousel"
    return q


def due_time(p):
    return datetime.strptime(f"{p['date']} {p['time']}", "%Y-%m-%d %H:%M").replace(tzinfo=MYT)


def main():
    queue, state = load(QUEUE, []), load(STATE, {})
    now = datetime.now(MYT)
    failed_any = False
    for p in sorted(queue, key=due_time):
        pid = p["id"]
        st = state.get(pid, {})
        if st.get("status") in ("posted", "missed") or (st.get("status") == "failed" and st.get("tries", 0) >= MAX_TRIES):
            continue
        due = due_time(p)
        if due > now:
            continue
        if now - due > timedelta(hours=MAX_AGE_H):
            print(f"MISSED {pid} (due {due:%Y-%m-%d %H:%M})")
            if not DRY:
                state[pid] = {"status": "missed", "at": now.isoformat()}
            continue
        try:
            p = resolve_images(p)
            validate(p)
            if DRY:
                print(f"DRY-RUN would post {pid} [{p['platform']}/{p.get('type','text')}]: {p.get('text','')[:70]!r}")
                continue
            post_id = post_threads(p) if p["platform"] == "threads" else post_instagram(p)
            state[pid] = {"status": "posted", "post_id": post_id, "at": now.isoformat()}
            print(f"POSTED {pid} -> {post_id}")
        except (api.ApiError, ValueError, KeyError) as e:
            failed_any = True
            tries = st.get("tries", 0) + 1
            state[pid] = {"status": "failed", "tries": tries, "error": str(e)[:300], "at": now.isoformat()}
            print(f"FAILED {pid} (try {tries}/{MAX_TRIES}): {e}")
        if not DRY:
            STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False))
    if not DRY:
        STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False))
    return 1 if failed_any else 0


if __name__ == "__main__":
    sys.exit(main())
