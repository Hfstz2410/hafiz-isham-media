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


def fake_api(publish_error=None, live=None, th_publish_error=None, th_live=None, th_status="FINISHED"):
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
            if th_publish_error:
                raise api.ApiError(th_publish_error)
            return {"id": "TH1"}
        if url.endswith("/threads") and method == "GET":
            return {"data": th_live or []}
        if url.endswith("/threads"):
            return {"id": "TC1"}
        if params and params.get("fields") == "status,error_message":
            return {"status": th_status}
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

# 6. threads: waits for container FINISHED, then publishes
calls = fake_api()
check("threads publish", post.post_threads({"text": "hi"}) == "TH1")
check("threads checked container status before publish",
      [c[1].split("/")[-1] for c in calls].index("TC1") < [c[1].split("/")[-1] for c in calls].index("threads_publish"))

TXT = "67% say costs. 43% say staff. That's a survey of 415 SMEs."
TH500 = 'POST .../threads_publish -> HTTP 500: {"error":{"message":"An unknown error has occurred.","code":1}}'

# 7. threads publish 500 but live -> returns live id
fake_api(th_publish_error=TH500, th_live=[{"id": "LIVE_T", "text": TXT, "timestamp": ts(1)}])
check("threads 500 + live -> live id", post.post_threads({"text": TXT}) == "LIVE_T")

# 8. threads publish 500, not live -> ApiError (retryable)
fake_api(th_publish_error=TH500, th_live=[{"id": "OLD", "text": TXT, "timestamp": ts(60)}])
try:
    post.post_threads({"text": TXT})
    check("threads 500 + not live raises", False)
except api.ApiError:
    check("threads 500 + not live raises ApiError", True)

# 9. retry: earlier attempt went live -> no new container, no publish
calls = fake_api(th_live=[{"id": "EARLIER", "text": TXT, "timestamp": ts(300)}])
check("retry finds earlier live post", post.post_threads({"text": TXT, "_retry": True}) == "EARLIER")
check("retry made no new post", not any(c[0] == "POST" for c in calls))

# 10. container ERROR -> ApiError, never published
calls = fake_api(th_status="ERROR")
try:
    post.post_threads({"text": TXT})
    check("container ERROR raises", False)
except api.ApiError:
    check("container ERROR raises, not published", not any(c[1].endswith("threads_publish") for c in calls))

print(f"\n{ok} checks passed")
