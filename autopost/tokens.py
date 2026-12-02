#!/usr/bin/env python3
"""Token helper.

  python tokens.py check                 -> test THREADS_TOKEN and IG_TOKEN
  python tokens.py exchange              -> short-lived -> 60-day token (local, one time)
       needs: THREADS_SHORT_TOKEN + THREADS_APP_SECRET   and/or   IG_SHORT_TOKEN + IG_APP_SECRET
  python tokens.py refresh OUT_DIR       -> refresh both 60-day tokens, write threads.txt / ig.txt in OUT_DIR
"""
import os
import sys
from pathlib import Path

import api


def check():
    ok = True
    t = os.environ.get("THREADS_TOKEN", "").strip()
    if t:
        try:
            r = api.http("GET", f"{api.THREADS_API}/me", {"fields": "id,username", "access_token": t})
            print("Threads OK:", r.get("username"), r.get("id"))
        except api.ApiError as e:
            ok = False
            print("Threads FAIL:", e)
    else:
        print("Threads: THREADS_TOKEN not set")
    t = os.environ.get("IG_TOKEN", "").strip()
    if t:
        try:
            r = api.http("GET", f"{api.IG_API}/me", {"fields": "user_id,username", "access_token": t})
            print("Instagram OK:", r.get("username"), r.get("user_id") or r.get("id"))
        except api.ApiError as e:
            ok = False
            print("Instagram FAIL:", e)
    else:
        print("Instagram: IG_TOKEN not set")
    return 0 if ok else 1


def exchange():
    if os.environ.get("THREADS_SHORT_TOKEN"):
        r = api.http("GET", "https://graph.threads.net/access_token", {
            "grant_type": "th_exchange_token", "client_secret": api.need("THREADS_APP_SECRET"),
            "access_token": os.environ["THREADS_SHORT_TOKEN"]})
        print("THREADS long-lived token (save as GitHub secret THREADS_TOKEN):\n", r["access_token"])
    if os.environ.get("IG_SHORT_TOKEN"):
        r = api.http("GET", "https://graph.instagram.com/access_token", {
            "grant_type": "ig_exchange_token", "client_secret": api.need("IG_APP_SECRET"),
            "access_token": os.environ["IG_SHORT_TOKEN"]})
        print("IG long-lived token (save as GitHub secret IG_TOKEN):\n", r["access_token"])
    return 0


def refresh(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rc = 0
    t = os.environ.get("THREADS_TOKEN", "").strip()
    if t:
        try:
            r = api.http("GET", "https://graph.threads.net/refresh_access_token",
                         {"grant_type": "th_refresh_token", "access_token": t})
            (out / "threads.txt").write_text(r["access_token"])
            print("Threads token refreshed, expires_in", r.get("expires_in"))
        except api.ApiError as e:
            rc = 1
            print("Threads refresh FAIL:", e)
    t = os.environ.get("IG_TOKEN", "").strip()
    if t:
        try:
            r = api.http("GET", "https://graph.instagram.com/refresh_access_token",
                         {"grant_type": "ig_refresh_token", "access_token": t})
            (out / "ig.txt").write_text(r["access_token"])
            print("Instagram token refreshed, expires_in", r.get("expires_in"))
        except api.ApiError as e:
            rc = 1
            print("Instagram refresh FAIL:", e)
    return rc


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check":
        sys.exit(check())
    if cmd == "exchange":
        sys.exit(exchange())
    if cmd == "refresh":
        sys.exit(refresh(sys.argv[2] if len(sys.argv) > 2 else "tokens_out"))
    sys.exit("usage: tokens.py check|exchange|refresh OUT_DIR")
