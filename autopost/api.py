"""Tiny shared helpers. Standard library only, no pip installs needed."""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

THREADS_API = "https://graph.threads.net/v1.0"
# Instagram via Meta "Unified login" (Facebook Login for Business, system-user token).
IG_API = "https://graph.facebook.com/v25.0"


class ApiError(Exception):
    pass


def http(method, url, params=None):
    """Call a Meta API. Returns parsed JSON. Raises ApiError with the response body."""
    params = params or {}
    data = None
    if method == "GET":
        if params:
            url = url + "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise ApiError(f"{method} {url.split('?')[0]} -> HTTP {e.code}: {body[:400]}")
    except urllib.error.URLError as e:
        raise ApiError(f"{method} {url.split('?')[0]} -> {e.reason}")


def need(name):
    v = os.environ.get(name, "").strip()
    if not v:
        raise SystemExit(f"Missing env var {name}")
    return v


def ig_user(tok):
    """Instagram professional account ID. Set as secret IG_USER_ID (authorize.py unified prints it)."""
    return need("IG_USER_ID")
