"""Compare post metadata with a Git baseline, or audit the full archive."""
import argparse
import csv
import io
import json
import re
import subprocess
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import yaml


def metadata(text):
    parts = re.split(r"^---[ \t]*\r?$", text, maxsplit=2, flags=re.M)
    if len(parts) != 3 or parts[0]:
        raise ValueError("expected YAML front matter")
    data = yaml.safe_load(parts[1])
    if not isinstance(data, dict):
        raise ValueError("expected a front matter mapping")
    return data


def findings(data, old, categories, audit=False):
    new = old is None
    old = old or {}
    for key in ("keywords", "toc"):
        if not audit and key in data and key not in old:
            yield "error", f"remove newly added {key}"
    for key in ("date", "url"):
        if key in old and data.get(key) != old[key]:
            yield "warning", f"confirm change to original {key}"
    for key in ("date", "lastmod"):
        if key == "lastmod" and key not in data:
            continue
        if audit or new or data.get(key) != old.get(key):
            try:
                stamp = datetime.fromisoformat(str(data.get(key)))
                if stamp.tzinfo is None:
                    raise ValueError
            except ValueError:
                yield "warning" if audit else "error", f"{key} needs an ISO timestamp with timezone"
    for key, low, high in (("title", 50, 60), ("description", 150, 160)):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            yield "error" if new else "warning", f"missing {key}"
        elif not low <= len(value) <= high:
            yield "warning", f"{key} length {len(value)}, target {low}-{high}"
    if (new or audit) and not re.fullmatch(r"/[a-z0-9]+(?:-[a-z0-9]+)*/", str(data.get("url"))):
        yield "warning" if audit else "error", "expected /kebab-case/ URL"
    cats = data.get("categories")
    if not isinstance(cats, list) or not cats or any(c not in categories for c in cats):
        yield "error" if new else "warning", "check categories against AGENTS.md"
    tags = data.get("tags")
    if not isinstance(tags, list) or not tags or any(
        not isinstance(t, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", t) for t in tags
    ):
        yield "warning", "use lowercase kebab-case tags"


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="compare working files with this commit")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    posts = sorted(Path("content/post").glob("*.md"))
    tracked = set()
    if args.base:
        tracked = set(git("ls-tree", "-r", "--name-only", args.base, "content/post").splitlines())
        changed = set(git("diff", "--name-only", "--no-renames", args.base, "--", "content/post").splitlines())
        posts = [p for p in posts if str(p) in changed or str(p) not in tracked]
    categories = Path("scripts/categories.txt").read_text().splitlines()
    results = []
    if posts:
        urls = defaultdict(set)
        output = subprocess.check_output(["hugo", "list", "all"], text=True)
        for row in csv.DictReader(io.StringIO(output)):
            urls[row["permalink"]].add(row["path"])
        for url, paths in urls.items():
            if len(paths) > 1 and paths.intersection(map(str, posts)):
                results.append(("error", url, f"duplicate URL in {sorted(paths)}"))
    for path in posts:
        name = str(path)
        try:
            old = metadata(git("show", f"{args.base}:{name}")) if name in tracked else None
            data = metadata(path.read_text())
            if not args.base:
                old = data
            for level, message in findings(data, old, categories, audit=not args.base):
                results.append((level, name, message))
        except (ValueError, yaml.YAMLError) as exc:
            results.append(("error", name, str(exc)))
    if args.json:
        print(json.dumps(results, ensure_ascii=False))
    else:
        for level, name, message in results:
            print(f"{name}: {level}: {message}")
        print(f"Checked {len(posts)} posts, {len(results)} findings")
    return int(any(level == "error" for level, _, _ in results))


if __name__ == "__main__":
    raise SystemExit(main())
