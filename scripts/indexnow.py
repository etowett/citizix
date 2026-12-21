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
import itertools
import os
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit
import sys
import urllib.error
import urllib.request

KEY = "c40f9296b79e4f61a2c54207c00106ce"
HOST = "citizix.com"
SITEMAP = "public/sitemap.xml"


def sitemap_urls(path, cutoff):
    root = ET.parse(path).getroot()
    if root.tag.split("}")[-1] != "urlset":
        raise ValueError("expected a URL sitemap")
    for entry in root.findall("{*}url"):
        url = entry.findtext("{*}loc", "").strip()
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.netloc != HOST:
            raise ValueError(f"unexpected sitemap URL: {url}")
        stamp = entry.findtext("{*}lastmod")
        if cutoff is None or (stamp and dt.datetime.fromisoformat(stamp) >= cutoff):
            yield url


def main():
    days = int(os.environ.get("DAYS") or 7)
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    urls = list(sitemap_urls(SITEMAP, None if os.environ.get("ALL") == "1" else cutoff))
    if not urls:
        print(f"No sitemap URLs changed in the last {days} days; nothing to submit.")
        return
    if os.environ.get("DRY_RUN") == "1":
        print(f"Would submit {len(urls)} URLs")
        print(*urls, sep="\n")
        return
    for batch in itertools.batched(urls, 10000):
        submit(batch)


def submit(urls):
    body = {"host": HOST, "key": KEY, "keyLocation": f"https://{HOST}/{KEY}.txt", "urlList": urls}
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
