"""Monthly KPI report for citizix.com: GA4 + Search Console, printed as markdown.

    make ga-report                      # last full month vs the month before
    make ga-report MONTH=2026-10        # a specific month
    make ga-report INDEX=1              # also URL-inspect every sitemap post (~5 min, quota 2000/day)

Auth: impersonates the read-only ga-reader service account via gcloud, so no key file.
Setup, troubleshooting and the monthly routine: docs/analytics.md. Bing rows need a Bing
Webmaster API key in the macOS keychain (`bing-webmaster-api`) or BING_API_KEY. Override the human
account with GA_REPORT_ACCOUNT. Paste the output as a comment on the roadmap issue (#140).

"Human" here means Organic Search sessions: ~75% of all sessions are bots (#130), and
bots rarely arrive with a search referrer. AdSense has no API access set up, so its
page RPM is filled in by hand from the AdSense Reports page.

Run it after the 3rd of the month: Search Console data lags 2-3 days.
"""

import argparse
import calendar
import collections
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

SA = "ga-reader@citizix-513409.iam.gserviceaccount.com"
ACCOUNT = os.environ.get("GA_REPORT_ACCOUNT", "ektowett@gmail.com")
GA_PROPERTY = "404070720"
GSC_SITE = "sc-domain:citizix.com"
SITEMAP = "public/sitemap.xml"


def token(scope):
    return subprocess.check_output(
        ["gcloud", "auth", "print-access-token", f"--account={ACCOUNT}",
         f"--impersonate-service-account={SA}", f"--scopes=https://www.googleapis.com/auth/{scope}"],
        text=True).strip()


def post(url, tok, body):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def month_range(ym):
    y, m = map(int, ym.split("-"))
    return f"{ym}-01", f"{ym}-{calendar.monthrange(y, m)[1]:02d}"


def prev_month(ym):
    y, m = map(int, ym.split("-"))
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


def ga(tok, ym, dims, metrics, flt=None, limit=1000, order=None):
    s, e = month_range(ym)
    body = {"dateRanges": [{"startDate": s, "endDate": e}], "dimensions": [{"name": d} for d in dims],
            "metrics": [{"name": m} for m in metrics], "limit": limit}
    if flt:
        body["dimensionFilter"] = flt
    if order:
        body["orderBys"] = [{"metric": {"metricName": order}, "desc": True}]
    r = post(f"https://analyticsdata.googleapis.com/v1beta/properties/{GA_PROPERTY}:runReport", tok, body)
    keys = dims + metrics
    return [dict(zip(keys, [v["value"] for v in row.get("dimensionValues", [])] + [v["value"] for v in row["metricValues"]]))
            for row in r.get("rows", [])]


def channel(name):
    return {"filter": {"fieldName": "sessionDefaultChannelGroup", "stringFilter": {"value": name}}}


def ga_kpis(tok, ym):
    allm = ga(tok, ym, [], ["sessions"])
    org = ga(tok, ym, [], ["sessions", "engagedSessions", "engagementRate", "screenPageViewsPerSession"], channel("Organic Search"))
    google = ga(tok, ym, [], ["sessions"], {"andGroup": {"expressions": [
        channel("Organic Search"), {"filter": {"fieldName": "sessionSource", "stringFilter": {"value": "google"}}}]}})
    pages = ga(tok, ym, ["landingPage"], ["sessions"], channel("Organic Search"))
    nf = ga(tok, ym, ["pagePath"], ["screenPageViews"],
            {"filter": {"fieldName": "pageTitle", "stringFilter": {"matchType": "CONTAINS", "value": "404"}}}, 15, order="screenPageViews")
    z = {"sessions": "0", "engagedSessions": "0", "engagementRate": "0", "screenPageViewsPerSession": "0"}
    return {"all": (allm or [z])[0], "organic": (org or [z])[0], "google": int((google or [z])[0]["sessions"]),
            "pages": {p["landingPage"]: int(p["sessions"]) for p in pages}, "404": nf}


def bing_key():
    """BING_API_KEY, else the macOS keychain item `bing-webmaster-api`; None if neither."""
    if os.environ.get("BING_API_KEY"):
        return os.environ["BING_API_KEY"]
    try:
        return subprocess.check_output(["security", "find-generic-password", "-s", "bing-webmaster-api", "-w"],
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def bing(key):
    """Bing clicks/impressions per YYYY-MM from GetRankAndTrafficStats (about 6 months of daily rows)."""
    q = urllib.parse.urlencode({"siteUrl": "https://citizix.com/", "apikey": key})
    with urllib.request.urlopen(f"https://ssl.bing.com/webmaster/api.svc/json/GetRankAndTrafficStats?{q}", timeout=60) as r:
        rows = json.load(r)["d"]
    months = collections.defaultdict(lambda: [0, 0])
    for x in rows:  # Date is "/Date(1730000000000)/"
        ms = int(re.search(r"\d+", x["Date"]).group())
        ym = dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m")
        months[ym][0] += x["Clicks"]
        months[ym][1] += x["Impressions"]
    return months


def gsc(tok, ym):
    s, e = month_range(ym)
    site = urllib.parse.quote(GSC_SITE, safe="")
    r = post(f"https://searchconsole.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query", tok,
             {"startDate": s, "endDate": e, "dimensions": [], "rowLimit": 1})
    row = (r.get("rows") or [{"clicks": 0, "impressions": 0, "ctr": 0, "position": 0}])[0]
    return row


def index_coverage(tok):
    """URL-inspect every post URL in the local sitemap (run `make hugo` first)."""
    urls = [u for u in re.findall(r"<loc>([^<]+)</loc>", open(SITEMAP).read())
            if not re.search(r"/(tags|categories|page|post|about-us|contact-us|privacy-policy|search)/|citizix\.com/$", u)]

    def one(u):
        try:
            r = post("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect", tok,
                     {"inspectionUrl": u, "siteUrl": GSC_SITE})
            return r["inspectionResult"]["indexStatusResult"].get("coverageState", "?")
        except Exception as exc:  # one bad URL must not sink a 5-minute run
            return f"error: {exc.__class__.__name__}"

    with ThreadPoolExecutor(8) as pool:
        states = list(pool.map(one, urls))
    return len(urls), collections.Counter(states)


def pct(x):
    return f"{float(x) * 100:.1f}%"


def delta(now, before):
    if not before:
        return "n/a"
    return f"{(now - before) / before * 100:+.0f}%"


def main():
    last = (dt.date.today().replace(day=1) - dt.timedelta(days=1)).strftime("%Y-%m")
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default=os.environ.get("MONTH") or last, help="YYYY-MM (default: last full month)")
    ap.add_argument("--index", action="store_true", default=os.environ.get("INDEX") == "1")
    a = ap.parse_args()
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", a.month):
        sys.exit(f"--month must be YYYY-MM, got {a.month!r}")
    ym, pm = a.month, prev_month(a.month)
    if ym == last and dt.date.today().day <= 3:
        print(f"> Note: Search Console lags 2-3 days; {ym} GSC numbers may be incomplete.\n")

    ga_tok, sc_tok = token("analytics.readonly"), token("webmasters.readonly")
    cur, prv = ga_kpis(ga_tok, ym), ga_kpis(ga_tok, pm)
    gc, gp = gsc(sc_tok, ym), gsc(sc_tok, pm)

    print(f"## citizix.com KPIs: {ym} (vs {pm})\n")
    print(f"| KPI | {ym} | {pm} | Δ |\n|---|--:|--:|--:|")
    rows = [
        ("Organic sessions (human proxy)", int(cur["organic"]["sessions"]), int(prv["organic"]["sessions"])),
        ("Organic sessions from Google", cur["google"], prv["google"]),
        ("Organic engaged sessions", int(cur["organic"]["engagedSessions"]), int(prv["organic"]["engagedSessions"])),
        ("All sessions (incl. bots)", int(cur["all"]["sessions"]), int(prv["all"]["sessions"])),
        ("GSC clicks", round(gc["clicks"]), round(gp["clicks"])),
        ("GSC impressions", round(gc["impressions"]), round(gp["impressions"])),
    ]
    for name, n, p in rows:
        print(f"| {name} | {n:,} | {p:,} | {delta(n, p)} |")
    print(f"| Organic engagement rate | {pct(cur['organic']['engagementRate'])} | {pct(prv['organic']['engagementRate'])} | |")
    print(f"| Organic pages/session | {float(cur['organic']['screenPageViewsPerSession']):.2f} | "
          f"{float(prv['organic']['screenPageViewsPerSession']):.2f} | |")
    print(f"| GSC CTR | {pct(gc['ctr'])} | {pct(gp['ctr'])} | |")
    print(f"| GSC avg position | {gc['position']:.1f} | {gp['position']:.1f} | |")
    key = bing_key()
    if key:
        b = bing(key)
        for label, idx in (("Bing clicks", 0), ("Bing impressions", 1)):
            n, p = b[ym][idx], b[pm][idx]
            print(f"| {label} | {n:,} | {p:,} | {delta(n, p)} |")
    else:
        print("| Bing | no API key (keychain `bing-webmaster-api` or BING_API_KEY) | | |")
    print("| AdSense page RPM (manual) | TODO | | |")

    print(f"\n### Top 20 organic landing pages, {ym}\n\n| Page | Sessions | MoM |\n|---|--:|--:|")
    for page, n in sorted(cur["pages"].items(), key=lambda kv: -kv[1])[:20]:
        print(f"| `{page}` | {n} | {delta(n, prv['pages'].get(page, 0))} |")

    if cur["404"]:
        print(f"\n### 404 paths, {ym}\n\n| Path | Views |\n|---|--:|")
        for r in cur["404"]:
            print(f"| `{r['pagePath']}` | {r['screenPageViews']} |")

    if a.index:
        n, counts = index_coverage(sc_tok)
        print(f"\n### Index coverage today ({n} post URLs in sitemap)\n\n| State | Posts |\n|---|--:|")
        for s, c in counts.most_common():
            print(f"| {s} | {c} |")


if __name__ == "__main__":
    main()
