#!/usr/bin/env python3
"""Offline mock tests for post.py (no network, no tokens).  Run: python3 autopost/test_post.py"""
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
os.environ.update(IG_TOKEN="T", IG_USER_ID="178", THREADS_TOKEN="T", NO_SLEEP="1")
import api   # noqa: E402
import post  # noqa: E402

post.SLEEP = 0
SPAM = ('POST https://graph.facebook.com/v25.0/178/media_publish -> HTTP 403: {"error":{"code":4,'
        '"error_subcode":2207051,"message":"Application request limit reached"}}')
CAPTION = "Circle of Safety: why your team hides mistakes from you. Read this."


def fake_api(publish_error=None, live=None):
    """live = list of media dicts returned by GET /{uid}/media."""
    calls = []

    def http(method, url, params=None):
        calls.append((method, url.split("?")[0]))
        if url.endswith("/media_publish"):
            if publish_error:
                raise api.ApiError(publish_error)
            return {"id": "PUB1"}
        if url.endswith("/media") and method == "POST":
            return {"id": "C1"}
        if url.endswith("/media") and method == "GET":
            return {"data": live or []}
        if params and params.get("fields") == "status_code":
            return {"status_code": "FINISHED"}
        if url.endswith("/threads_publish"):
            return {"id": "TH1"}
        if url.endswith("/threads"):
            return {"id": "TC1"}
        if url.endswith("/me"):
            return {"id": "U1"}
        return {}
    api.http = http
    return calls


def ts(minutes_ago):
    return (datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%S+0000")


ITEM = {"type": "carousel", "image_urls": ["https://a/1.jpg", "https://a/2.jpg"], "text": CAPTION}
ok = 0


def check(name, cond):
    global ok
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        sys.exit(1)
    ok += 1


# 1. normal carousel publish
fake_api()
check("normal publish returns media id", post.post_instagram(dict(ITEM)) == "PUB1")

# 2. 2207051, post live (recent, same caption start) -> posted with live media id
calls = fake_api(SPAM, live=[{"id": "OLD", "caption": CAPTION, "timestamp": ts(60)},
                              {"id": "LIVE9", "caption": CAPTION + " #extra", "timestamp": ts(1)}])
check("2207051 + live post found -> returns live id", post.post_instagram(dict(ITEM)) == "LIVE9")
check("publish attempted exactly once", sum(1 for c in calls if c[1].endswith("media_publish")) == 1)

# 3. 2207051, only an old post / different caption -> NoRetry
fake_api(SPAM, live=[{"id": "OLD", "caption": CAPTION, "timestamp": ts(60)},
                     {"id": "OTHER", "caption": "Something else entirely, not ours at all.", "timestamp": ts(1)}])
try:
    post.post_instagram(dict(ITEM))
    check("2207051 + not found raises NoRetry", False)
except post.NoRetry as e:
    check("2207051 + not found raises NoRetry", "check IG manually" in str(e) and "C1" in str(e))

# 4. other API error -> normal ApiError (retryable), not NoRetry
fake_api('HTTP 500: {"error":{"code":2}}')
try:
    post.post_instagram(dict(ITEM))
    check("other error raises ApiError", False)
except post.NoRetry:
    check("other error is not NoRetry", False)
except api.ApiError:
    check("other error raises plain ApiError (retryable)", True)

# 5. main(): NoRetry is stored with no_retry and never retried on the next run
with tempfile.TemporaryDirectory() as d:
    q, s = Path(d) / "queue.json", Path(d) / "state.json"
    now = datetime.now(post.MYT)
    item = {"id": "t-ig", "date": now.strftime("%Y-%m-%d"), "time": (now - timedelta(minutes=5)).strftime("%H:%M"),
            "platform": "instagram", "type": "carousel", "text": CAPTION,
            "image_urls": ["https://a/1.jpg", "https://a/2.jpg"]}
    legacy = dict(item, id="t-legacy")
    q.write_text(json.dumps([item, legacy]))
    s.write_text(json.dumps({"t-legacy": {"status": "failed", "tries": 1, "error": "... error_subcode 2207051 ..."}}))
    post.QUEUE, post.STATE = q, s
    fake_api(SPAM, live=[])
    post.main()
    st = json.loads(s.read_text())
    check("main stores failed + no_retry", st["t-ig"]["status"] == "failed" and st["t-ig"]["no_retry"] is True)
    calls = fake_api()   # next run: publish would succeed, but must not be attempted
    post.main()
    check("next run does not retry no_retry item", not any(c[1].endswith("media_publish") for c in calls))
    check("legacy 2207051 entry not retried", json.loads(s.read_text())["t-legacy"]["status"] == "failed")

# 6. threads still posts
fake_api()
check("threads publish", post.post_threads({"text": "hi"}) == "TH1")

print(f"\n{ok} checks passed")
