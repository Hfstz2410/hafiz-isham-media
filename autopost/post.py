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
SPAM_CODE = "2207051"   # Meta anti-spam subcode at media_publish


class NoRetry(api.ApiError):
    """Failure that must not be retried automatically (post may be live)."""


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


def threads_find_live(uid, tok, text, minutes):
    """Id of a Threads post from the last `minutes` whose text starts like ours, else None."""
    try:
        r = api.http("GET", f"{api.THREADS_API}/{uid}/threads",
                     {"fields": "id,text,timestamp", "limit": 10, "access_token": tok})
    except api.ApiError:
        return None
    want = text.strip()[:40]
    now = datetime.now(timezone.utc)
    for m in r.get("data", []):
        try:
            ts = datetime.strptime(m.get("timestamp", ""), "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            continue
        if now - ts <= timedelta(minutes=minutes) and (m.get("text") or "").strip()[:40] == want:
            return m["id"]
    return None


def threads_wait(container, tok):
    """Wait until Meta has finished preparing the container (publishing too early gives HTTP 500 code 1)."""
    for _ in range(12):
        time.sleep(SLEEP * 5)
        try:
            s = api.http("GET", f"{api.THREADS_API}/{container}",
                         {"fields": "status,error_message", "access_token": tok})
        except api.ApiError:
            continue
        if s.get("status") == "FINISHED":
            return
        if s.get("status") in ("ERROR", "EXPIRED"):
            raise api.ApiError(f"threads container {container} {s.get('status')}: {s.get('error_message', '')}")
    # Still not FINISHED after ~60s: try to publish anyway, Meta answers with the real reason.


def post_threads(p):
    tok = api.need("THREADS_TOKEN")
    uid = api.http("GET", f"{api.THREADS_API}/me", {"fields": "id", "access_token": tok})["id"]
    if p.get("_retry"):
        # An earlier attempt failed. Never post twice: if it went live anyway, use that post.
        live = threads_find_live(uid, tok, p["text"], minutes=24 * 60)
        if live:
            print(f"earlier attempt is live -> {live}")
            return live
    c = api.http("POST", f"{api.THREADS_API}/{uid}/threads",
                 {"media_type": "TEXT", "text": p["text"], "access_token": tok})["id"]
    threads_wait(c, tok)
    try:
        return api.http("POST", f"{api.THREADS_API}/{uid}/threads_publish",
                        {"creation_id": c, "access_token": tok})["id"]
    except api.ApiError:
        time.sleep(SLEEP * 10)
        live = threads_find_live(uid, tok, p["text"], minutes=10)
        if live:
            print(f"publish errored but post is live -> {live}")
            return live
        raise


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
    except api.ApiError as e:
        if SPAM_CODE not in str(e):
            raise
        # 2207051 = Meta's anti-spam check. Seen twice (test-ig-001, 2026-12-03-ig-test-ch4): the post
        # still went live. Treat the container as consumed: its publish was attempted and may have
        # succeeded, so it is never published again and the item is never retried automatically.
        time.sleep(SLEEP * 30)
        live = ig_find_live(uid, tok, caption)
        if live:
            print(f"{SPAM_CODE} but post is live -> {live}")
            return live
        raise NoRetry(f"{SPAM_CODE}, check IG manually (container {c}): {str(e)[:200]}")


def ig_find_live(uid, tok, caption, minutes=10):
    """Media id of a post made in the last `minutes` whose caption starts like ours, else None."""
    try:
        r = api.http("GET", f"{api.IG_API}/{uid}/media",
                     {"fields": "id,caption,timestamp,permalink", "limit": 10, "access_token": tok})
    except api.ApiError:
        return None
    want = caption.strip()[:40]
    now = datetime.now(timezone.utc)
    for m in r.get("data", []):
        try:
            ts = datetime.strptime(m.get("timestamp", ""), "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            continue
        if now - ts <= timedelta(minutes=minutes) and (m.get("caption") or "").strip()[:40] == want:
            return m["id"]
    return None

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
        if st.get("status") in ("posted", "missed") or (st.get("status") == "failed" and (st.get("no_retry") or SPAM_CODE in st.get("error", "")
                                             or st.get("tries", 0) >= MAX_TRIES)):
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
            p = dict(resolve_images(p), _retry=bool(st.get("tries")))
            validate(p)
            if DRY:
                print(f"DRY-RUN would post {pid} [{p['platform']}/{p.get('type','text')}]: {p.get('text','')[:70]!r}")
                continue
            post_id = post_threads(p) if p["platform"] == "threads" else post_instagram(p)
            state[pid] = {"status": "posted", "post_id": post_id, "at": now.isoformat()}
            print(f"POSTED {pid} -> {post_id}")
        except NoRetry as e:
            failed_any = True
            state[pid] = {"status": "failed", "tries": st.get("tries", 0) + 1, "no_retry": True,
                          "error": str(e)[:300], "at": now.isoformat()}
            print(f"FAILED {pid} (no retry): {e}")
            print(f"::warning::{pid}: {SPAM_CODE}, check IG manually. Not retried to avoid a double post.")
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
