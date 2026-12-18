#!/usr/bin/env python3
"""Remove references to WordPress media that no longer exists.

Every remote image in the archive returns 404 from both the Jetpack CDN and the
origin, so these have been rendering as broken images on the live site. Each is
followed by an italic caption that repeats the alt text, which is noise once the
image is gone, so both lines go.

Prints a full inventory so the removals can be reviewed.

    uv run --project scripts <this>            # dry run
    uv run --project scripts <this> --apply
"""
import glob
import re
import sys

IMG = re.compile(r"^!\[([^\]]*)\]\((https?://[^)]+)\)\s*$")
CAPTION = re.compile(r"^\*([^*].*)\*\s*$")


def norm(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def main():
    apply = "--apply" in sys.argv
    removed = []
    for path in sorted(glob.glob("content/post/*.md")):
        lines = open(path, encoding="utf-8").read().split("\n")
        out, i, changed = [], 0, False
        while i < len(lines):
            m = IMG.match(lines[i])
            if not m:
                out.append(lines[i])
                i += 1
                continue
            alt, url = m.group(1), m.group(2)
            cap = None
            # the caption sits on the next non-blank line
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                cm = CAPTION.match(lines[j])
                # only drop it when it restates the alt text
                if cm and norm(cm.group(1)) == norm(alt):
                    cap = cm.group(1)
            removed.append((path, alt, url, cap))
            changed = True
            i = j + 1 if cap else i + 1
        if not changed:
            continue
        text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).rstrip("\n") + "\n"
        if apply:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)

    print(f"{'APPLIED' if apply else 'DRY RUN'}")
    print(f"image references removed: {len(removed)}")
    by_post = {}
    for path, alt, url, cap in removed:
        by_post.setdefault(path, []).append((alt, url, cap))
    print(f"posts affected: {len(by_post)}\n")
    for path, items in by_post.items():
        print(f"{path}")
        for alt, url, cap in items:
            print(f"    alt:     {alt}")
            print(f"    url:     {url}")
            print(f"    caption: {'(removed) ' + cap if cap else '(none)'}")
    if not apply:
        print("\nre-run with --apply to write")


if __name__ == "__main__":
    main()
