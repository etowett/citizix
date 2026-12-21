"""Check exact taxonomy redirects against the built Hugo site."""
from pathlib import Path
import sys


def check(root):
    for line in (root / "_redirects").read_text().splitlines():
        fields = line.split()
        if len(fields) < 2 or not fields[0].startswith(("/tags/", "/categories/")):
            continue
        source, destination = fields[:2]
        if "*" in source or ":" in source or not destination.startswith("/"):
            continue
        if (root / source.strip("/") / "index.html").is_file():
            yield f"Remove redirect masking a rendered archive: {source}"
        if not (root / destination.strip("/") / "index.html").is_file():
            yield f"Missing archive destination: {source} -> {destination}"


if __name__ == "__main__":
    errors = list(check(Path("public")))
    for error in errors:
        print(error, file=sys.stderr)
    raise SystemExit(bool(errors))
