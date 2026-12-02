#!/usr/bin/env python3
"""Pull recent Threads + Instagram numbers into stats/insights.csv (zero Claude tokens).
The CMO daily study reads this CSV instead of calling Windsor."""
import csv
import os
from pathlib import Path

import api

OUT = Path(os.environ.get("OUT_FILE", Path(__file__).parent / "stats" / "insights.csv"))
COLS = ["platform", "id", "timestamp", "permalink", "text", "views", "likes", "replies",
        "reposts", "quotes", "reach", "saved", "comments"]

WARNED = set()


def metrics(base, mid, tok, names):
    out = {}
    try:
        r = api.http("GET", f"{base}/{mid}/insights", {"metric": names, "access_token": tok})
        for m in r.get("data", []):
            out[m["name"]] = (m.get("values") or [{}])[0].get("value", m.get("total_value", {}).get("value", ""))
    except api.ApiError as e:
        if base not in WARNED:
            WARNED.add(base)
            print(f"insights not available ({base}): {str(e)[:300]}")
    return out


def threads_rows():
    tok = os.environ.get("THREADS_TOKEN", "").strip()
    if not tok:
        return []
    rows = []
    r = api.http("GET", f"{api.THREADS_API}/me/threads",
                 {"fields": "id,text,timestamp,permalink", "limit": 50, "access_token": tok})
    for t in r.get("data", []):
        m = metrics(api.THREADS_API, t["id"], tok, "views,likes,replies,reposts,quotes")
        rows.append({"platform": "threads", "id": t["id"], "timestamp": t.get("timestamp", ""),
                     "permalink": t.get("permalink", ""), "text": (t.get("text") or "").replace("\n", " ")[:200],
                     **{k: m.get(k, "") for k in ("views", "likes", "replies", "reposts", "quotes")}})
    return rows


def ig_rows():
    tok = os.environ.get("IG_TOKEN", "").strip()
    if not tok:
        return []
    rows = []
    r = api.http("GET", f"{api.IG_API}/{api.ig_user(tok)}/media",
                 {"fields": "id,caption,timestamp,like_count,comments_count,permalink",
                  "limit": 30, "access_token": tok})
    for t in r.get("data", []):
        m = metrics(api.IG_API, t["id"], tok, "reach,saved,views")
        rows.append({"platform": "instagram", "id": t["id"], "timestamp": t.get("timestamp", ""),
                     "permalink": t.get("permalink", ""), "text": (t.get("caption") or "").replace("\n", " ")[:200],
                     "likes": t.get("like_count", ""), "comments": t.get("comments_count", ""),
                     "views": m.get("views", ""), "reach": m.get("reach", ""), "saved": m.get("saved", "")})
    return rows


def main():
    rows = threads_rows() + ig_rows()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in COLS})
    print(f"wrote {len(rows)} rows -> {OUT}")


if __name__ == "__main__":
    main()
