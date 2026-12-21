"""Optional page-level traffic signals for refresh_triage."""
import csv
import datetime as dt
import io
import subprocess
from urllib.parse import quote, urlsplit

import ga_report


def windows(today):
    # Allow three complete days for Search Console processing.
    end = today - dt.timedelta(days=4)
    for offset in (0, 28):
        last = end - dt.timedelta(days=offset)
        yield (last - dt.timedelta(days=27)).isoformat(), last.isoformat()


def page_key(value):
    parsed = urlsplit(value)
    if parsed.hostname and parsed.hostname not in {"citizix.com", "www.citizix.com"}:
        return None
    if not parsed.path.startswith("/"):
        return None
    return parsed.path.rstrip("/") or "/"


def fetch(start, end, ga_token, sc_token):
    report = ga_report.post(
        f"https://analyticsdata.googleapis.com/v1beta/properties/{ga_report.GA_PROPERTY}:runReport",
        ga_token, {"dateRanges": [{"startDate": start, "endDate": end}],
                   "dimensions": [{"name": "landingPage"}], "metrics": [{"name": "sessions"}],
                   "dimensionFilter": ga_report.channel("Organic Search"), "limit": 100000})
    site = quote(ga_report.GSC_SITE, safe="")
    search = ga_report.post(
        f"https://searchconsole.googleapis.com/webmasters/v3/sites/{site}/searchAnalytics/query",
        sc_token, {"startDate": start, "endDate": end, "dimensions": ["page"], "rowLimit": 25000})
    if report.get("rowCount", 0) > 100000 or len(search.get("rows", [])) == 25000:
        raise ValueError("traffic report may be truncated")
    pages = {}
    for row in report.get("rows", []):
        key = page_key(row["dimensionValues"][0]["value"])
        if key:
            page = pages.setdefault(key, {})
            page["sessions"] = page.get("sessions", 0) + int(row["metricValues"][0]["value"])
    for row in search.get("rows", []):
        key = page_key(row["keys"][0])
        if key:
            page = pages.setdefault(key, {})
            for metric in ("clicks", "impressions"):
                page[metric] = page.get(metric, 0) + int(row[metric])
    return pages


def boost(current, previous):
    points = 0
    reasons = []
    for metric in ("sessions", "clicks"):
        # Missing rows can mean reporting gaps. Only compare observed values.
        if metric in current and metric in previous:
            loss = previous[metric] - current[metric]
            if loss >= 10:
                points += min(10, loss // 10)
                reasons.append(f"{metric} {previous[metric]} → {current[metric]}")
    impressions = current.get("impressions", 0)
    if impressions >= 500 and current["clicks"] / impressions < 0.02:
        points += min(10, impressions // 500)
        reasons.append(f"{current['clicks']} clicks / {impressions} impressions")
    return points, reasons


def enrich(records, today):
    output = subprocess.check_output(["hugo", "list", "published"], text=True)
    urls = {row["path"]: page_key(row["permalink"]) for row in csv.DictReader(io.StringIO(output))}
    ga = ga_report.token("analytics.readonly")
    sc = ga_report.token("webmasters.readonly")
    periods = list(windows(today))
    current, previous = [fetch(*period, ga, sc) for period in periods]
    matched = 0
    for record in records:
        key = urls.get(record["file"])
        if not key or key not in current:
            continue
        matched += 1
        now, before = current[key], previous.get(key, {})
        points, reasons = boost(now, before)
        record["traffic"] = dict(periods=periods, current=now, previous=before, points=points)
        record["raw"] += points
        record["score"] = min(100, record["raw"])
        record["reasons"].extend(reasons)
    if not matched:
        raise ValueError("no current analytics rows match published Hugo posts")
    return f"Traffic: {periods[0]} vs {periods[1]}, matched {matched} posts"
