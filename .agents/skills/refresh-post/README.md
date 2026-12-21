# refresh-post

A project-level Claude Code skill for the citizix.com Hugo blog that audits,
validates, fixes, and **modernizes an existing post** — as opposed to `create-blog`,
which scaffolds new ones. Given a post (path, filename, slug, or URL) it
verifies technical claims, fixes rot (outdated versions, EOL distros, deprecated
commands like `apt-key`/`docker-compose` v1, dead links), tightens SEO (title,
description, headings, internal links), sets `lastmod`, validates with
`make content-sanity`, and reports a changelog — all while preserving the
author's voice and structure (conservative refresh, not a rewrite). It never
commits or publishes on its own.

Companion triage helper — rank every post by how badly it needs a refresh:

```bash
make refresh-triage                                              # top 40 by staleness score
uv run --project scripts scripts/refresh_triage.py --top 20      # or call it directly
uv run --project scripts scripts/refresh_triage.py --json --out triage.json
```

Example usage: `/refresh-post content/post/2021-10-14-...-postgres-14-ubuntu-20-04.md`
(or "which of my old posts need updating first?" to run triage, then
"refresh the top one").
