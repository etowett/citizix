#!/usr/bin/env python3
"""
Apply AI-generated SEO descriptions to Hugo posts, deterministically and safely.

Reads a JSON file of generated descriptions and writes each into the matching
post's front matter with a single targeted line edit (the rest of the front
matter is left byte-for-byte unchanged). Generation is done elsewhere (by AI);
this script is the dumb, auditable apply step.

Input JSON: either
    [ {"file": "content/post/x.md", "description": "..."}, ... ]
or  { "content/post/x.md": "...", ... }

Hard post-condition (the safeguard the first pass lacked): a description is only
applied if MIN <= len <= MAX. Anything outside the band is reported and skipped
(use --loose to apply out-of-band values anyway).

Safety / idempotency mirrors seo_fix.py:
  * Backs up every modified file to --backup-dir before writing.
  * Skips files whose description already equals the target (no-op re-runs).
  * DRY-RUN by default; pass --apply to write.

Usage:
    uv run --project scripts scripts/seo_apply.py --map seo-descriptions.json            # preview
    uv run --project scripts scripts/seo_apply.py --map seo-descriptions.json --apply    # write
"""
import argparse
from pathlib import Path
import tempfile
import difflib
import json
import os
import re
import shutil
import sys


def split_front_matter(text):
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "\n".join(lines[1:i]), i
    return None, None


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
        lines.insert((title_idx + 1) if title_idx is not None else 1, new_line)
    return "\n".join(lines)


def validate_paths(pairs):
    root = Path("content/post").resolve()
    seen = set()
    for name, description in pairs:
        if not isinstance(name, str) or not isinstance(description, str) or not description.strip():
            raise ValueError("expected a filename and nonempty description")
        path = Path(name)
        resolved = path.resolve()
        if (path.is_symlink() or resolved.parent != root or resolved.suffix != ".md"
                or not resolved.is_file() or resolved in seen):
            raise ValueError(f"invalid or duplicate post: {name}")
        seen.add(resolved)


def load_map(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        return list(data.items())
    pairs = []
    for entry in data:
        pairs.append((entry["file"], entry["description"]))
    return pairs


def normalize_desc(d):
    return re.sub(r"\s+", " ", d).strip()


def main(argv=None):
    ap = argparse.ArgumentParser(description="Apply generated SEO descriptions.")
    ap.add_argument("--map", required=True, help="JSON of {file, description} entries")
    ap.add_argument("--min", type=int, default=150)
    ap.add_argument("--max", type=int, default=160)
    ap.add_argument("--backup-dir", default="seo-backups")
    ap.add_argument("--apply", action="store_true", help="write changes (default: dry-run)")
    ap.add_argument("--loose", action="store_true", help="apply even if outside MIN-MAX")
    args = ap.parse_args(argv)

    try:
        pairs = load_map(args.map)
        validate_paths(pairs)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        ap.error(str(exc))
    pending = []
    applied = skipped_same = out_of_band = missing = 0

    for path, desc in pairs:
        desc = normalize_desc(desc)
        if not os.path.exists(path):
            print("!! missing file: %s" % path, file=sys.stderr)
            missing += 1
            continue
        n = len(desc)
        if not (args.min <= n <= args.max) and not args.loose:
            print("!! OUT OF BAND (%d chars), skipped: %s" % (n, path), file=sys.stderr)
            out_of_band += 1
            continue

        original = Path(path).read_text(encoding="utf-8")
        fm, _ = split_front_matter(original)
        if fm is None:
            missing += 1
            print("!! no front matter: %s" % path, file=sys.stderr)
            continue
        if get_field(fm, "description") == desc:
            skipped_same += 1
            continue

        updated = set_description(original, desc)
        if updated == original:
            skipped_same += 1
            continue

        band = "" if args.min <= n <= args.max else "  [OUT OF BAND]"
        print("=" * 78)
        print("%s (%d chars)%s" % (path, n, band))
        diff = difflib.unified_diff(
            original.splitlines(keepends=True), updated.splitlines(keepends=True),
            fromfile=path, tofile=path + " (new)", n=1,
        )
        sys.stdout.writelines(diff)
        print()

        pending.append((path, updated))
        applied += 1

    if args.apply and pending:
        if missing or out_of_band:
            ap.error("invalid entries, no files written")
        os.makedirs(args.backup_dir, exist_ok=True)
        backup = Path(tempfile.mkdtemp(dir=args.backup_dir, prefix="seo-"))
        for path, _ in pending:
            shutil.copy2(path, backup / Path(path).name)
        print(f"Originals saved in {backup}")
        for path, updated in pending:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                                             dir=Path(path).parent, delete=False) as fh:
                fh.write(updated)
            try:
                shutil.copymode(path, fh.name)
                os.replace(fh.name, path)
            finally:
                Path(fh.name).unlink(missing_ok=True)

    mode = "APPLIED" if args.apply else "DRY-RUN (no files written; pass --apply to write)"
    print("=" * 78)
    print("%s — %d to change, %d already current, %d out-of-band skipped, %d missing."
          % (mode, applied, skipped_same, out_of_band, missing))
    return 1 if (out_of_band or missing) else 0


if __name__ == "__main__":
    raise SystemExit(main())
