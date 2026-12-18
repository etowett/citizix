#!/usr/bin/env python3
"""
Generate / repair SEO descriptions for citizix.com Hugo posts.

For every post whose `description` is MISSING or SHORT (< MIN chars), this builds
a new description of MIN-MAX characters from the post's title, its existing
description (if any) and the first non-empty prose paragraph(s) of the body, then
updates the front matter IN PLACE with a single targeted line edit (the rest of
the front matter is left byte-for-byte unchanged).

Safety / idempotency:
  * Files that already have a description >= MIN chars are NEVER touched.
  * The generated description is always >= MIN chars when enough source text
    exists, so re-running the script is a no-op (the file is now "OK").
  * Every file is backed up before modification (default dir: ./seo-backups/).
  * DRY-RUN by default: prints a unified diff of every proposed change and
    writes nothing. Pass --apply to actually modify files.

No third-party dependencies (PyYAML is not required).

Usage:
    uv run --project scripts scripts/seo_fix.py                 # preview diffs, change nothing
    uv run --project scripts scripts/seo_fix.py --apply         # write changes (+ backups)
    uv run --project scripts scripts/seo_fix.py --apply --dir content/post --min 150 --max 160
"""
import argparse
import difflib
import glob
import html
import os
import re
import shutil
import sys

# --- shared front-matter helpers (self-contained so the script stands alone) ---


def split_front_matter(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text, None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), "\n".join(lines[i + 1:]), i
    return None, text, None


def unquote_yaml_scalar(value):
    v = value.strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        return re.sub(r"\\(.)", r"\1", v[1:-1])
    if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def get_field(front_matter, key):
    if front_matter is None:
        return None
    m = re.search(r"(?m)^%s:[ \t]*(.*)$" % re.escape(key), front_matter)
    if not m:
        return None
    raw = m.group(1).strip()
    return None if raw == "" else unquote_yaml_scalar(raw)


# --- markdown -> plain prose ---


def clean_md(s):
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)            # images
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)        # links -> text
    s = re.sub(r"\{\{[<%].*?[%>]\}\}", "", s)             # hugo shortcodes
    s = re.sub(r"<[^>]+>", "", s)                          # html tags
    s = re.sub(r"`([^`]+)`", r"\1", s)                     # inline code
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)               # **bold**
    s = re.sub(r"__([^_]+)__", r"\1", s)                   # __bold__
    s = re.sub(r"\*([^*]+)\*", r"\1", s)                   # *italic*
    s = re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"\1", s)        # _italic_
    s = re.sub(r"^\s*#+\s*", "", s)                        # stray heading marks
    s = html.unescape(s)                                   # &amp; &#xA0; &nbsp; ...
    s = re.sub(r"\w+://\S+", "", s)                        # bare URLs / URIs
    s = re.sub(r"[\(\[]\s*[\)\]]", "", s)                  # empty ()/[] left behind
    s = s.replace("\xa0", " ")                             # non-breaking space
    s = re.sub(r"\s+", " ", s).strip()
    return s


def extract_prose_paragraphs(body):
    """Ordered list of plain-text prose paragraphs, skipping non-prose blocks."""
    paras, cur, in_code = [], [], False
    for raw in body.split("\n"):
        s = raw.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if not s:
            if cur:
                paras.append(" ".join(cur))
                cur = []
            continue
        # block-level non-prose lines flush the current paragraph and are skipped
        if s.startswith("#") or s in ("---", "***", "___"):
            if cur:
                paras.append(" ".join(cur))
                cur = []
            continue
        if (
            s.startswith("{{")
            or s.startswith("<!--")
            or s.startswith("<")
            or s.startswith("|")
            or s.startswith("![")
            or s.startswith(">")
        ):
            continue
        cur.append(s)
    if cur:
        paras.append(" ".join(cur))
    cleaned = [clean_md(p) for p in paras]
    return [p for p in cleaned if p]


# --- description builder ---


def fit(text, lo, hi):
    """Trim `text` to land within [lo, hi] chars, preferring a clean boundary.

    Never overshoots `hi` by more than a few chars: an ordinary long word that
    straddles the window is kept whole (tidier than a mid-word cut); a giant
    unsplittable token is dropped instead of ballooning the description.
    """
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= hi:
        return text  # best effort; may be < lo if there isn't enough source text
    # 1) sentence boundary (period/!/? followed by space or end) within [lo, hi]
    best = -1
    for m in re.finditer(r"[.!?](?=\s|$)", text):
        p = m.end()
        if p > hi:
            break
        if p >= lo:
            best = p
    if best != -1:
        return text[:best].strip()
    # 2) accumulate whole words up to <= hi
    words = text.split(" ")
    out = ""
    for i, w in enumerate(words):
        cand = w if not out else out + " " + w
        if len(cand) <= hi:
            out = cand
        else:
            break
    if len(out) >= lo:
        return out.rstrip(" ,;:-")
    # 3) the next word crosses the window. Keep it whole if that's a small
    #    overshoot (ordinary word); drop it if it's a giant token (e.g. a path).
    nxt = words[len(out.split(" "))] if out else words[0]
    extended = (out + " " + nxt).strip()
    if len(extended) <= hi + 6:
        return extended.rstrip(" ,;:-")
    return out.rstrip(" ,;:-") if out else text[:hi]


def build_description(title, existing, prose_paras, lo, hi):
    parts = []
    existing_clean = clean_md(existing).strip() if existing else ""
    if existing_clean:
        if not existing_clean.endswith((".", "!", "?", ":")):
            existing_clean += "."
        parts.append(existing_clean)
    body_clean = " ".join(prose_paras).strip()
    if body_clean:
        parts.append(body_clean)
    pool = re.sub(r"\s+", " ", " ".join(parts)).strip()
    if len(pool) < lo and title:
        # not enough body text — pad the pool with the title for context
        pool = re.sub(r"\s+", " ", (clean_md(title).strip() + ". " + pool)).strip()
    if not pool:
        pool = clean_md(title).strip()
    return fit(pool, lo, hi)


# --- in-place front-matter edit ---


def yaml_dq(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _desc_value_span(lines, di, end):
    """Physical line range (start, end_inclusive) covered by the description value.

    A double-quoted YAML scalar may wrap across several physical lines; replacing
    only the `description:` line would orphan the continuation and corrupt the YAML.
    """
    m = re.match(r"^description:[ \t]*(.*)$", lines[di])
    val = m.group(1) if m else ""
    if not val or val[0] not in "\"'":
        return di, di
    q = val[0]

    def closed(s):
        i = 0
        while i < len(s):
            if q == '"' and s[i] == "\\":
                i += 2
                continue
            if s[i] == q:
                return True
            i += 1
        return False

    if closed(val[1:]):
        return di, di
    j = di + 1
    while j < end:
        if closed(lines[j]):
            return di, j
        j += 1
    return di, di  # unterminated; fall back to single line


def set_description(text, new_desc):
    """Replace or insert the top-level `description:` line; preserve all else."""
    new_line = "description: " + yaml_dq(new_desc)
    lines = text.split("\n")
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        raise ValueError("no front matter terminator")
    desc_idx = title_idx = None
    for i in range(1, end):
        if re.match(r"^description:(\s|$)", lines[i]):
            desc_idx = i
            break
    if desc_idx is not None:
        s, e = _desc_value_span(lines, desc_idx, end)
        lines[s:e + 1] = [new_line]
    else:
        for i in range(1, end):
            if re.match(r"^title:(\s|$)", lines[i]):
                title_idx = i
                break
        insert_at = (title_idx + 1) if title_idx is not None else 1
        lines.insert(insert_at, new_line)
    return "\n".join(lines)


# --- driver ---


def main(argv=None):
    ap = argparse.ArgumentParser(description="Fix Hugo post SEO descriptions in place.")
    ap.add_argument("--dir", default="content/post", help="directory of .md posts")
    ap.add_argument("--min", type=int, default=150, help="minimum acceptable length")
    ap.add_argument("--max", type=int, default=160, help="ideal maximum length")
    ap.add_argument("--backup-dir", default="seo-backups", help="where to store backups")
    ap.add_argument("--apply", action="store_true", help="write changes (default: dry-run)")
    args = ap.parse_args(argv)

    files = sorted(glob.glob(os.path.join(args.dir, "*.md")))
    if not files:
        print("No .md files found in %s" % args.dir, file=sys.stderr)
        return 1

    changed = skipped_ok = below_min = 0
    for path in files:
        original = open(path, encoding="utf-8").read()
        fm, body, _ = split_front_matter(original)
        if fm is None:
            print("!! skipping (no front matter): %s" % path, file=sys.stderr)
            continue
        existing = get_field(fm, "description")
        if existing is not None and len(existing) >= args.min:
            skipped_ok += 1
            continue  # already OK — never touch

        title = get_field(fm, "title") or ""
        prose = extract_prose_paragraphs(body)
        new_desc = build_description(title, existing, prose, args.min, args.max)

        if existing is not None and new_desc == existing:
            continue  # nothing better to do
        updated = set_description(original, new_desc)
        if updated == original:
            continue

        flag = ""
        if len(new_desc) < args.min:
            below_min += 1
            flag = "  [WARN: only %d chars — too little source text, review manually]" % len(new_desc)

        print("=" * 78)
        print("%s%s" % (path, flag))
        print("  old: %s (%s chars)" % (
            ("MISSING" if existing is None else repr(existing)),
            (0 if existing is None else len(existing)),
        ))
        print("  new: %r (%d chars)" % (new_desc, len(new_desc)))
        diff = difflib.unified_diff(
            original.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=path, tofile=path + " (new)", n=1,
        )
        sys.stdout.writelines(diff)
        print()

        if args.apply:
            os.makedirs(args.backup_dir, exist_ok=True)
            shutil.copy2(path, os.path.join(args.backup_dir, os.path.basename(path) + ".bak"))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(updated)
        changed += 1

    mode = "APPLIED" if args.apply else "DRY-RUN (no files written; pass --apply to write)"
    print("=" * 78)
    print("%s — %d file(s) to change, %d already OK (skipped), %d under %d chars (flagged)."
          % (mode, changed, skipped_ok, below_min, args.min))
    if args.apply:
        print("Backups saved in: %s/" % args.backup_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
