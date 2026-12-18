#!/usr/bin/env python3
"""
SEO description audit for the citizix.com Hugo site.

Scans every .md file under content/post/, reads the `description` field from the
YAML front matter and reports its length and status:

    OK       description present and >= MIN chars
    SHORT    description present but < MIN chars
    MISSING  no description field (or empty value)

Output is sorted MISSING first, then SHORT (shortest first), then OK, and is
written both to stdout and to a report file (default: seo-audit.txt).

No third-party dependencies (PyYAML is not required).

Usage:
    uv run --project scripts scripts/seo_audit.py
    uv run --project scripts scripts/seo_audit.py --dir content/post --out seo-audit.txt --min 150 --max 160
"""
import argparse
import glob
import os
import re
import sys

# --- shared front-matter helpers (kept self-contained so the script stands alone) ---


def split_front_matter(text):
    """Return (front_matter_text, body_text) or (None, text) if no front matter.

    Front matter is the block between the leading `---` line and the next `---`.
    """
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:])
    return None, text  # unterminated front matter


def unquote_yaml_scalar(value):
    """Best-effort unquoting of a single-line YAML scalar for length counting."""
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
    if raw == "":
        return None
    return unquote_yaml_scalar(raw)


# --- audit ---


def audit_file(path, min_len):
    text = open(path, encoding="utf-8").read()
    fm, _ = split_front_matter(text)
    desc = get_field(fm, "description")
    if desc is None:
        return {"path": path, "desc": None, "len": 0, "status": "MISSING"}
    n = len(desc)
    status = "OK" if n >= min_len else "SHORT"
    return {"path": path, "desc": desc, "len": n, "status": status}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audit Hugo post SEO descriptions.")
    ap.add_argument("--dir", default="content/post", help="directory of .md posts")
    ap.add_argument("--out", default="seo-audit.txt", help="report output file")
    ap.add_argument("--min", type=int, default=150, help="minimum acceptable length")
    ap.add_argument("--max", type=int, default=160, help="ideal maximum length (advisory)")
    args = ap.parse_args(argv)

    files = sorted(glob.glob(os.path.join(args.dir, "*.md")))
    if not files:
        print("No .md files found in %s" % args.dir, file=sys.stderr)
        return 1

    records = [audit_file(p, args.min) for p in files]

    rank = {"MISSING": 0, "SHORT": 1, "OK": 2}
    records.sort(key=lambda r: (rank[r["status"]], r["len"], r["path"]))

    n_missing = sum(1 for r in records if r["status"] == "MISSING")
    n_short = sum(1 for r in records if r["status"] == "SHORT")
    n_ok = sum(1 for r in records if r["status"] == "OK")
    n_long = sum(1 for r in records if r["desc"] is not None and r["len"] > args.max)

    lines = []
    lines.append("SEO description audit — %s" % args.dir)
    lines.append("=" * 72)
    lines.append(
        "Total: %d   MISSING: %d   SHORT (<%d): %d   OK (>=%d): %d   [of OK, >%d chars: %d]"
        % (len(records), n_missing, args.min, n_short, args.min, n_ok, args.max, n_long)
    )
    lines.append("Target length: %d-%d characters" % (args.min, args.max))
    lines.append("")
    lines.append("Sorted: MISSING first, then SHORT (shortest first), then OK.")
    lines.append("Columns are TAB-separated: STATUS<TAB>CHARS<TAB>FILE<TAB>DESCRIPTION")
    lines.append("-" * 72)
    lines.append("STATUS\tCHARS\tFILE\tDESCRIPTION")
    for r in records:
        chars = "-" if r["status"] == "MISSING" else str(r["len"])
        desc = "MISSING" if r["desc"] is None else r["desc"]
        lines.append("%s\t%s\t%s\t%s" % (r["status"], chars, r["path"], desc))

    report = "\n".join(lines) + "\n"
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(report)
    sys.stdout.write(report)
    sys.stderr.write("\nReport written to %s\n" % args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
