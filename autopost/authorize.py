#!/usr/bin/env python3
"""One-time local helper in CMD: log in as the account and get a 60-day token.

  set APP_ID=...         (the THREADS app ID, or the INSTAGRAM app ID; not the main Meta app ID)
  set APP_SECRET=...
  set REDIRECT_URI=https://...   (must match the redirect URL saved in the Meta app settings)
  python authorize.py threads      or      python authorize.py instagram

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


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in CFG:
        sys.exit("usage: python authorize.py threads|instagram")
    run(sys.argv[1])
