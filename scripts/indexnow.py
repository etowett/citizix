"""Tell Bing (and Yandex, Seznam, Naver via IndexNow) which URLs changed.

    make indexnow            # URLs with sitemap lastmod in the last 7 days (run after a deploy)
    make indexnow DAYS=30
    make indexnow ALL=1      # every URL in the sitemap (one-off resync)

Reads the local public/sitemap.xml, so run it on the commit that is live (`make hugo` first).
The key is public by design: IndexNow verifies ownership by fetching static/<key>.txt.
Google does not use IndexNow; it reads the sitemap. See docs/analytics.md.
"""

import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request

KEY = "c40f9296b79e4f61a2c54207c00106ce"
HOST = "citizix.com"
SITEMAP = "public/sitemap.xml"


def main():
    days = int(os.environ.get("DAYS") or 7)
    entries = re.findall(r"<loc>([^<]+)</loc>\s*(?:<lastmod>([^<]+)</lastmod>)?", open(SITEMAP).read())
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    if os.environ.get("ALL") == "1":
        urls = [u for u, _ in entries]
    else:
        urls = [u for u, lm in entries if lm and dt.datetime.fromisoformat(lm) >= cutoff]
    if not urls:
        print(f"No sitemap URLs changed in the last {days} days; nothing to submit.")
        return
    body = {"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls[:10000]}
    req = urllib.request.Request("https://api.indexnow.org/IndexNow", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"IndexNow: HTTP {r.status}, submitted {len(urls)} URLs")
    except urllib.error.HTTPError as e:
        sys.exit(f"IndexNow rejected the submission: HTTP {e.code} {e.read().decode()[:300]}")
    for u in urls[:20]:
        print(" ", u)


if __name__ == "__main__":
    main()
