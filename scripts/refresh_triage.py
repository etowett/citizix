#!/usr/bin/env python3
"""
Refresh triage for the citizix.com Hugo site.

Scans every .md file under content/post/ and scores how badly each post is likely
to need a refresh, so you can work the worst offenders first (pairs with the
`refresh-post` skill). Purely offline and heuristic — it flags *candidates*; the
skill does the real audit/verification per post.

Signals (each capped so no single one dominates):
  * age            — years since front-matter `date`
  * never-refreshed— no `lastmod`, or a `lastmod` far older than today
  * EOL software   — distro/runtime versions past end-of-life (Fedora 3x, Ubuntu
                     18.04, CentOS, Python 2, old k8s, ...) matched in title+body
  * deprecated cmd — commands replaced by modern equivalents (apt-key,
                     docker-compose v1, easy_install, ...)
  * insecure links — http:// external links (candidates to bump to https)
  * SEO gaps       — missing/short/long description, no image, no H2 headings,
                     an H1 in the body, thin body, no internal links

Score is clamped to 0-100 for display but posts are ranked by the raw score.

No third-party dependencies (PyYAML is not required).

Usage:
    uv run --project scripts scripts/refresh_triage.py                     # top 40, human report
    uv run --project scripts scripts/refresh_triage.py --top 0             # all posts
    uv run --project scripts scripts/refresh_triage.py --min-score 50      # only score >= 50
    uv run --project scripts scripts/refresh_triage.py --json --out triage.json
    uv run --project scripts scripts/refresh_triage.py --dir content/post --today 2026-07-01
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys

# --- shared front-matter helpers (kept self-contained so the script stands alone) ---


def split_front_matter(text):
    """Return (front_matter_text, body_text) or (None, text) if no front matter."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:])
    return None, text  # unterminated front matter


def unquote_yaml_scalar(value):
    v = value.strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return re.sub(r"\\(.)", r"\1", v[1:-1])
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def get_field(front_matter, key):
    """Return the unquoted value of a top-level single-line key, or None."""
    if front_matter is None:
        return None
    m = re.search(r"(?m)^%s:[ \t]*(.*)$" % re.escape(key), front_matter)
    if not m:
        return None
    raw = m.group(1).strip()
    return None if raw == "" else unquote_yaml_scalar(raw)


def has_key(front_matter, key):
    """True if a top-level `key:` line exists (even if its value is on next lines)."""
    if front_matter is None:
        return False
    return re.search(r"(?m)^%s:(\s|$)" % re.escape(key), front_matter) is not None


# --- signal tables (edit these to tune what triage considers stale) ---

# End-of-life / clearly-dated software. (regex, label, weight). Case-insensitive.
# Kept deliberately conservative to avoid false positives on still-supported
# versions. Update the numeric ranges as releases age out.
EOL_PATTERNS = [
    (r"fedora[\s-]*(?:[12]\d|3\d)\b", "EOL:fedora", 12),          # Fedora <= 39
    (r"ubuntu[\s-]*(?:1[0-9]|20)\.04", "EOL:ubuntu-lts", 12),     # 20.04 & older LTS
    (r"ubuntu[\s-]*(?:1[0-9]|2[01])\.10", "EOL:ubuntu", 10),      # old interim releases
    (r"cent\s*os[\s-]*(?:stream[\s-]*8|[6-8])\b", "EOL:centos", 12),
    (r"\brhel[\s-]*(?:[5-7])\b", "EOL:rhel", 10),
    (r"debian[\s-]*(?:[7-9]|10|11|wheezy|jessie|stretch|buster|bullseye)\b", "EOL:debian", 10),
    (r"\bpython[\s-]*2(?:\.\d+)?\b", "EOL:python2", 12),
    (r"\bpython2\b", "EOL:python2", 12),
    (r"kubernetes[\s-]*1\.(?:1\d|2[0-6])\b", "EOL:k8s", 10),      # k8s <= 1.26
    (r"\bk8s[\s-]*1\.(?:1\d|2[0-6])\b", "EOL:k8s", 10),
]

# Commands / patterns with a modern replacement. (regex, label, weight).
DEPRECATED_PATTERNS = [
    (r"\bapt-key\b", "dep:apt-key", 12),                         # -> signed-by keyring
    (r"\bdocker-compose\b", "dep:docker-compose-v1", 8),         # -> `docker compose`
    (r"\beasy_install\b", "dep:easy_install", 8),                # -> pip
    (r"python[\s_-]*setup\.py\s+install", "dep:setup.py-install", 6),  # -> pip/build
    (r"\bservice\s+[\w.@-]+\s+(?:start|stop|restart|status|reload)\b", "dep:service", 4),  # -> systemctl
    (r"\bntpdate\b", "dep:ntpdate", 4),                          # -> chrony/timedatectl
    (r"\bgpg\s+--keyserver\b", "dep:gpg-keyserver", 4),
]

# --- scoring ---


def year_fraction(d_from, d_to):
    """Approximate years between two datetime.date values (>= 0)."""
    return max(0.0, (d_to - d_from).days / 365.25)


def parse_date(value):
    """Parse the leading YYYY-MM-DD of a front-matter date value, or None."""
    if not value:
        return None
    m = re.match(r"\s*(\d{4}-\d{2}-\d{2})", value)
    if not m:
        return None
    try:
        return datetime.date.fromisoformat(m.group(1))
    except ValueError:
        return None


def body_signals(body):
    """Return dict of structural facts about the markdown body (code-fence aware).

    `prose` is the running text with code fences, the trailing Related-links
    section, and link URLs removed — used for EOL matching so that cross-links to
    sibling distro guides don't masquerade as the post's own subject.
    """
    in_code = False
    has_h2 = False
    h1_in_body = False
    in_related = False
    words = 0
    prose_lines = []
    for raw in body.split("\n"):
        s = raw.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_code = not in_code
            continue
        if in_code:
            continue
        # a "Related"/"See also" heading starts a link dump we should ignore
        if re.match(r"^#{1,6}\s+.*\b(related|see also|further reading)\b", s, re.IGNORECASE):
            in_related = True
        if re.match(r"^#\s+\S", s):
            h1_in_body = True
        elif re.match(r"^##\s+\S", s):
            has_h2 = True
        if s and not s.startswith("#"):
            words += len(s.split())
            if not in_related:
                prose_lines.append(s)
    # links (whole body is fine; code-fenced links are rare and harmless here)
    links = re.findall(r"\[[^\]]*\]\((\S+?)\)", body)
    http_links = [u for u in links if u.startswith("http://")]
    internal_links = [u for u in links if u.startswith("/") or "citizix.com" in u]
    # drop link URLs (keep visible text) so slugs like /...-fedora-35/ don't match EOL
    prose = re.sub(r"\]\(\S+?\)", "]", "\n".join(prose_lines))
    return {
        "has_h2": has_h2,
        "h1_in_body": h1_in_body,
        "words": words,
        "http_links": len(http_links),
        "internal_links": len(internal_links),
        "prose": prose.lower(),
    }


def match_patterns(haystack, table, per_cat_cap, scale=1.0):
    """Return (points, labels) for a pattern table, capped at per_cat_cap points."""
    points, labels = 0, []
    for pat, label, weight in table:
        if re.search(pat, haystack, re.IGNORECASE):
            points += weight * scale
            labels.append(label)
    return min(round(points), per_cat_cap), labels


def score_post(path, today):
    text = open(path, encoding="utf-8").read()
    fm, body = split_front_matter(text)
    title = get_field(fm, "title") or ""
    desc = get_field(fm, "description")
    date = parse_date(get_field(fm, "date"))
    lastmod = parse_date(get_field(fm, "lastmod"))
    b = body_signals(body)

    score = 0
    age = None
    reasons = []

    # age
    if date is not None:
        age = year_fraction(date, today)
        score += min(round(age * 7), 45)
        reasons.append("age %.1fy" % age)
    else:
        score += 5
        reasons.append("no-date")

    # never refreshed / stale lastmod
    if lastmod is None:
        score += 12
        reasons.append("no-lastmod")
    elif date is not None and year_fraction(lastmod, today) > 2:
        score += 6
        reasons.append("lastmod %.1fy old" % year_fraction(lastmod, today))

    # EOL software: strong signal in the title (post is *about* it), weak in prose
    # (Related-links and code already stripped from b["prose"]).
    eol_t_pts, eol_t = match_patterns(title.lower(), EOL_PATTERNS, per_cat_cap=24)
    eol_b_pts, eol_b = match_patterns(b["prose"], EOL_PATTERNS, per_cat_cap=12, scale=1 / 3)
    score += eol_t_pts + eol_b_pts
    reasons.extend(sorted(set(eol_t) | set(eol_b)))

    # deprecated commands: scan title + full body (these live inside code fences)
    dep_pts, dep_labels = match_patterns((title + "\n" + body).lower(),
                                         DEPRECATED_PATTERNS, per_cat_cap=26)
    score += dep_pts
    reasons.extend(sorted(set(dep_labels)))

    # insecure links
    if b["http_links"]:
        score += min(b["http_links"] * 2, 8)
        reasons.append("http-links:%d" % b["http_links"])

    # SEO / structure gaps
    if desc is None:
        score += 8
        reasons.append("desc:missing")
    elif len(desc) < 150:
        score += 4
        reasons.append("desc:short(%d)" % len(desc))
    elif len(desc) > 165:
        score += 2
        reasons.append("desc:long(%d)" % len(desc))
    # No `keywords` signal: the field was retired (see AGENTS.md §7). Search
    # engines have ignored <meta name="keywords"> since 2009, the theme no longer
    # renders it, and it is absent from JSON-LD, so its absence says nothing about
    # whether a post needs refreshing.
    if not b["has_h2"]:
        score += 5
        reasons.append("no-H2")
    if b["h1_in_body"]:
        score += 4
        reasons.append("h1-in-body")
    if b["words"] < 250:
        score += 6
        reasons.append("thin:%dw" % b["words"])
    if b["internal_links"] == 0:
        score += 3
        reasons.append("no-internal-links")

    return {
        "file": path,
        "score": min(score, 100),
        "raw": score,
        "age": age,
        "title": title,
        "draft": (get_field(fm, "draft") or "").lower() == "true",
        "reasons": reasons,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Triage Hugo posts that need a refresh.")
    ap.add_argument("--analytics", action="store_true", help="include GA4 and Search Console traffic")
    ap.add_argument("--include-drafts", action="store_true")
    ap.add_argument("--dir", default="content/post", help="directory of .md posts")
    ap.add_argument("--top", type=int, default=40, help="show top N (0 = all)")
    ap.add_argument("--min-score", type=int, default=0, help="only show score >= this")
    ap.add_argument("--today", default=None, help="override today's date (YYYY-MM-DD)")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a report")
    ap.add_argument("--out", default=None, help="also write output to this file")
    args = ap.parse_args(argv)

    today = parse_date(args.today) if args.today else datetime.datetime.now(datetime.timezone.utc).date()
    if today is None:
        print("bad --today value (want YYYY-MM-DD): %r" % args.today, file=sys.stderr)
        return 2

    files = sorted(glob.glob(os.path.join(args.dir, "*.md")))
    if not files:
        print("No .md files found in %s" % args.dir, file=sys.stderr)
        return 1

    records = [score_post(p, today) for p in files]
    if not args.include_drafts:
        records = [r for r in records if not r["draft"]]
    if args.analytics:
        import refresh_metrics
        import subprocess
        try:
            print(refresh_metrics.enrich(records, today), file=sys.stderr)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print(f"Analytics unavailable: {exc}. See docs/analytics.md or omit --analytics.", file=sys.stderr)
            return 1
    # rank by raw score, then oldest first (age None sorts last)
    records.sort(key=lambda r: (-r["raw"], -(r["age"] or 0), r["file"]))
    records = [r for r in records if r["raw"] >= args.min_score]
    shown = records if args.top in (0, None) else records[: args.top]

    if args.json:
        out = json.dumps(shown, indent=2, ensure_ascii=False) + "\n"
    else:
        lines = []
        lines.append("Refresh triage — %s  (as of %s)" % (args.dir, today.isoformat()))
        lines.append("=" * 72)
        lines.append("Scored %d posts; showing %d (min-score %d). Higher = refresh sooner."
                     % (len(records), len(shown), args.min_score))
        lines.append("-" * 72)
        lines.append("RANK  SCORE  FILE")
        for i, r in enumerate(shown, 1):
            lines.append("%-5d %-6d %s" % (i, r["score"], r["file"]))
            lines.append("             %s" % " · ".join(r["reasons"]))
        out = "\n".join(lines) + "\n"

    sys.stdout.write(out)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(out)
        sys.stderr.write("\nWritten to %s\n" % args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
