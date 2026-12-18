#!/usr/bin/env python3
"""
Content sanity check for Hugo.

Fails if there are future-dated or expired pages, or if any post has an
unterminated code fence. Drafts are only reported; they do not fail the check.

Run locally with: make content-sanity  or  uv run --project scripts scripts/content_sanity.py
"""
import re
import subprocess
import sys
from pathlib import Path

POSTS = Path("content/post")

# An opening fence is >=3 backticks or tildes, optionally indented, with an
# optional info string. A closing fence must use the SAME character, be AT LEAST
# AS LONG, and carry no info string (CommonMark 4.5).
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")


def count(kind: str) -> int:
    """Return the number of pages in the given Hugo list (drafts, future, or expired)."""
    # `hugo list <kind>` prints a CSV header line, then one data line per page.
    # Count only data lines (skip the header).
    lines = [line for line in subprocess.check_output(["hugo", "list", kind], text=True).splitlines() if line.strip()]
    return max(0, len(lines) - 1)


def unterminated_fences() -> list[tuple[str, int, str]]:
    """Return (filename, line number, marker) for every post that ends inside a code fence.

    Counting ``` markers and flagging odd totals — the check used during the
    WordPress cleanup — cannot catch a fence opened with N markers and closed
    with fewer, because the total stays even. That is exactly how a four-backtick
    fence closed by three backticks survived in the Puppet post, swallowing the
    back half of the article into a code block. Track marker length instead.
    """
    offenders: list[tuple[str, int, str]] = []

    for path in sorted(POSTS.glob("*.md")):
        text = path.read_text(encoding="utf-8", errors="replace")

        # Skip front matter so a `---` delimiter never confuses the scan.
        body = text
        if text.startswith("---"):
            end = text.find("\n---", 3)
            if end != -1:
                body = text[end + 4 :]

        marker = ""
        opened_at = 0
        for lineno, line in enumerate(body.splitlines(), start=1):
            m = FENCE_RE.match(line)
            if not m:
                continue
            found, info = m.group(1), m.group(2).strip()
            if not marker:
                marker, opened_at = found, lineno
            elif found[0] == marker[0] and len(found) >= len(marker) and not info:
                marker = ""

        if marker:
            offenders.append((path.name, opened_at, marker))

    return offenders


def main() -> int:
    """Run content sanity checks; exit 1 on future/expired pages or unterminated fences."""
    drafts = count("drafts")
    future = count("future")
    expired = count("expired")

    print(f"drafts: {drafts}")
    print(f"future: {future}")
    print(f"expired: {expired}")

    fences = unterminated_fences()
    print(f"unterminated fences: {len(fences)}")

    failed = False

    # Fail the build if something would be unexpectedly hidden on publish.
    if future > 0 or expired > 0:
        print("error: fix or remove future/expired content so CI can pass", file=sys.stderr)
        failed = True

    if fences:
        for name, lineno, marker in fences:
            print(
                f"error: {name}: fence opened with {len(marker)} '{marker[0]}' at body line {lineno} is never closed "
                f"— a closing fence must use the same character and be at least as long",
                file=sys.stderr,
            )
        failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
