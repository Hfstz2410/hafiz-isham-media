#!/usr/bin/env python3
"""One-time local helper in CMD: log in as the account and get a 60-day token.

  set APP_ID=...         (the THREADS app ID, or the INSTAGRAM app ID; not the main Meta app ID)
  set APP_SECRET=...
  set REDIRECT_URI=https://...   (must match the redirect URL saved in the Meta app settings)
  python authorize.py threads      or      python authorize.py instagram
  python authorize.py unified     (Instagram via Unified login: main Meta APP_ID + APP_SECRET, plus CONFIG_ID)

It prints a login link. Open it, approve, and the browser lands on your redirect address
(the page may show an error, that is fine). Copy the FULL address from the browser bar and paste it here.
The 60-day token is printed once. Paste it straight into GitHub Secrets, then close the CMD window.
"""
import sys
import urllib.parse

import api

CFG = {
    "threads": dict(
        scope="threads_basic,threads_content_publish,threads_manage_insights,threads_manage_replies,threads_read_replies",
        auth="https://threads.net/oauth/authorize",
        token="https://graph.threads.net/oauth/access_token",
        exchange=("https://graph.threads.net/access_token", "th_exchange_token"),
    ),
    "instagram": dict(
        scope="instagram_business_basic,instagram_business_content_publish,instagram_business_manage_insights,instagram_business_manage_comments",
        auth="https://www.instagram.com/oauth/authorize",
        token="https://api.instagram.com/oauth/access_token",
        exchange=("https://graph.instagram.com/access_token", "ig_exchange_token"),
    ),
}


def code_from(url):
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url.strip()).query)
    return q.get("code", [""])[0].split("#")[0]


def short_token(resp):
    return resp.get("access_token") or resp["data"][0]["access_token"]


def run(which, pasted=None):
    c = CFG[which]
    app, secret, redir = api.need("APP_ID"), api.need("APP_SECRET"), api.need("REDIRECT_URI")
    link = c["auth"] + "?" + urllib.parse.urlencode(
        {"client_id": app, "redirect_uri": redir, "scope": c["scope"], "response_type": "code"})
    print("\n1) Open this link in the browser where you are logged in as the right account:\n\n" + link + "\n")
    pasted = pasted or input("2) After approving, paste the FULL address from the browser bar here: ")
    code = code_from(pasted)
    if not code:
        raise SystemExit("No code found in that address.")
    r = api.http("POST", c["token"], {"client_id": app, "client_secret": secret,
                                      "grant_type": "authorization_code", "redirect_uri": redir, "code": code})
    long = api.http("GET", c["exchange"][0], {"grant_type": c["exchange"][1],
                                              "client_secret": secret, "access_token": short_token(r)})
    print("\n60-day token (paste into GitHub Secret; do not share):\n\n" + long["access_token"] + "\n")
    return long["access_token"]


FB = "https://graph.facebook.com/v25.0"


def try_get(path, params):
    try:
        return api.http("GET", f"{FB}/{path}", params)
    except api.ApiError as e:
        return {"_error": str(e)[:200]}


def unified(pasted=None):
    """Instagram API with Unified login: Facebook Login for Business + configuration -> system-user token."""
    app, secret, redir = api.need("APP_ID"), api.need("APP_SECRET"), api.need("REDIRECT_URI")
    cfg = api.need("CONFIG_ID")
    link = "https://www.facebook.com/v25.0/dialog/oauth?" + urllib.parse.urlencode(
        {"client_id": app, "redirect_uri": redir, "config_id": cfg, "response_type": "code",
         "override_default_response_type": "true"})
    print("\n1) Open this link, log in, pick your business + Instagram account, approve:\n\n" + link + "\n")
    pasted = pasted or input("2) After approving, paste the FULL address from the browser bar here: ")
    code = code_from(pasted)
    if not code:
        raise SystemExit("No code found in that address.")
    tok = api.http("GET", f"{FB}/oauth/access_token", {"client_id": app, "client_secret": secret,
                                                       "redirect_uri": redir, "code": code})["access_token"]
    info = try_get("debug_token", {"input_token": tok, "access_token": f"{app}|{secret}"}).get("data", {})
    exp = info.get("expires_at")
    print(f"\nToken type: {info.get('type')}, expires: {'never' if exp in (0, None) else exp}")
    if exp not in (0, None):
        tok = api.http("GET", f"{FB}/oauth/access_token", {"grant_type": "fb_exchange_token", "client_id": app,
                                                           "client_secret": secret, "fb_exchange_token": tok})["access_token"]
        print("Exchanged for a long-lived (60-day) token.")
    print("\nInstagram accounts this token can use (save the id as GitHub secret IG_USER_ID):")
    found = False
    r = try_get("me/assigned_instagram_accounts", {"fields": "id,username", "access_token": tok})
    for a in r.get("data", []):
        found = True
        print(f"  id {a.get('id')}  @{a.get('username')}")
    if not found:
        r = try_get("me/accounts", {"fields": "name,instagram_business_account{id,username}", "access_token": tok})
        for pg in r.get("data", []):
            ig = pg.get("instagram_business_account")
            if ig:
                found = True
                print(f"  id {ig.get('id')}  @{ig.get('username')}  (via Page {pg.get('name')})")
    if not found:
        print("  none found automatically. Tell Claude Code; do not paste the token.")
    print("\nToken (paste into GitHub secret IG_TOKEN; do not share):\n\n" + tok + "\n")
    return tok


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "unified":
        unified()
    elif len(sys.argv) < 2 or sys.argv[1] not in CFG:
        sys.exit("usage: python authorize.py threads|instagram|unified")
    else:
        run(sys.argv[1])
