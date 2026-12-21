# Local checks and maintenance

Run commands from the repository root. Use `make doctor` to check installed tools,
theme availability and hook configuration. Use `make test` for offline regression tests.

## Editorial checks

- `make content-lint-changed` compares working files and untracked posts with the merge base of HEAD and origin/main. Set `BASE=<commit>` to override. Without origin/main the fallback is HEAD. CI supplies the PR base.
- `make content-lint` audits all posts. Legacy metadata warnings are advisory. The archive audit ignores retired fields. New posts and changes introducing retired fields have stricter checks.
- `uv run --project scripts scripts/content_lint.py --json` prints severity, path and message triples.
- `make check` runs tests, changed metadata checks, a production build, content sanity and offline links. Absolute Citizix links are mapped to public/. CI also reports advisory spelling and Markdown lint results.
- `make refresh-triage` excludes drafts. To include them run `uv run --project scripts scripts/refresh_triage.py --include-drafts`.

## Writes and external requests

Preview bulk edits without `--apply` and review the diff. The SEO description
importer accepts existing Markdown posts directly under content/post/. It validates
the batch before applying, backs up originals in a fresh directory under seo-backups/
and replaces each file atomically. A filesystem failure can still interrupt a batch.
Restore affected files from the printed backup directory before retrying.

The old media cleanup was specific to a past migration. Its archived text
matches arbitrary remote images and must not be run on current articles.

Use `make indexnow DRY_RUN=1` to preview the local sitemap without submitting.
Only submit with `make indexnow` after confirming the same revision is live
using [Cloudflare logs](cloudflare.md). See [analytics](analytics.md) for access.
