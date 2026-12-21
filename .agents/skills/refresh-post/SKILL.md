---
name: refresh-post
description: >-
  Audit, validate, fix, and modernize an existing citizix.com Hugo blog post so
  it is technically current, factually correct, and well-optimized for search —
  without rewriting it. Use this skill whenever the user wants to refresh,
  update, modernize, revise, revisit, fact-check, validate, fix, or SEO-improve
  an OLD or EXISTING post (as opposed to creating a new one — use create-blog for
  that). Trigger phrasings include "refresh this post", "update this article",
  "modernize this post", "validate and fix this post", "audit this post", "make
  this post current", "check this old guide", "is this still accurate", and
  "go through my old posts and fix them". Also handles a prioritized sweep: when
  the user asks which posts to update first, run the triage helper to rank all
  posts by staleness. Works on a single post given a path, filename, slug, or URL.
---

# refresh-post

Bring an existing `content/post/*.md` article on the citizix.com Linux/DevOps
blog back up to date: verify its technical claims, fix what has rotted (outdated
versions, EOL distros, deprecated commands, dead links), tighten its SEO, and
record the update — all while **preserving the original author's voice, thesis,
and structure**.

## Operating principles (read first)

This is a **conservative refresh**, not a rewrite. Hold to these throughout:

- **Preserve voice, thesis, and section order.** Do not restructure unless the
  flow is genuinely broken.
- **Keep valid content and code as-is.** Only change what is wrong, outdated, or
  unsafe.
- **Flag — don't silently delete — deprecated commands.** Show the old approach
  and the modern equivalent side by side so readers on older systems aren't
  stranded.
- **Never fabricate.** Do not invent commands, flags, version numbers, or output.
  If you are not sure a command still works or a claim is still true, verify it
  (step 3) or flag it (step 5) — never guess.
- **Clean source.** Do **not** add `<!-- UPDATED -->` markers or change-tracking
  comments to the markdown. The record of what changed is the `lastmod` field,
  the changelog you report (step 8), and the git diff.
- **Push to `main` deploys.** Do not commit, push, or set `draft: false` unless
  the user explicitly asks.

## Success criteria

A refreshed post should satisfy all of these:

- [ ] Every technical claim, version, and command is current or explicitly flagged.
- [ ] Deprecated commands are replaced or paired with a modern equivalent.
- [ ] No dead links; `http://` external links upgraded to `https://` where valid.
- [ ] Internal links resolve to posts that still exist; 1–3 relevant cross-links present.
- [ ] Front matter is canonical: title 50–60 chars, description 150–160, no new `keywords:` field, valid `url`, existing category/tags. Do **not** add `toc: true` (see step 3d).
- [ ] Heading hierarchy is clean: no H1 in the body, no skipped levels (H2→H3→H4).
- [ ] `lastmod` set to now; original `date` untouched.
- [ ] `make content-sanity` passes.

For audit-only requests use review-post and make no edits. Scope technical or
SEO-only requests accordingly. Skip lastmod changes for cosmetic edits and
no-op refreshes. Preserve the publication state, original date and URL.

## 1. Select the target post

- If the user passed a **path, filename, slug, or URL**, resolve it to a file
  under `content/post/`. A slug/URL like `/how-to-install-x/` maps to the post
  whose front-matter `url:` matches — find it with:

  ```bash
  grep -rl 'url: /how-to-install-x/' content/post/
  ```

  A partial title works too: `ls content/post/ | grep -i <keyword>`.
- If the user wants to know **which posts to fix first** (a sweep), or gave no
  target, run the triage helper and pick from the top:

  ```bash
  make refresh-triage          # top 40 by staleness score
  # or: uv run --project scripts scripts/refresh_triage.py --top 20
  ```

  Triage is a heuristic ranker (age, no `lastmod`, EOL software, deprecated
  commands, SEO gaps). It points you at candidates — this skill does the real
  audit. Confirm the target with the user before editing.
- Read the target file **fully** with the **Read** tool (absolute path).

## 2. Establish age and baseline

From the front matter, note: `date` (original publish — never change it),
`lastmod` (if any), `url`, `categories`, `tags`, `keywords`, `description`,
`image`, `draft`. Get today's date so you can state the article's age and later
set `lastmod`:

```bash
date -u +"%Y-%m-%dT%H:%M:%S+00:00"
```

State the age briefly (e.g. "published 2021-10-14, ~4.7 years old") — it frames
how aggressively to fact-check.

## 3. Audit across five dimensions

Go through the post and collect issues under each heading. Do **not** fix yet —
gather first, then apply in step 4.

**a. Technical accuracy & freshness**
- Outdated version numbers, and versions that have since gone EOL.
- **EOL / superseded distros and runtimes** (as of today): Ubuntu ≤ 20.04,
  CentOS (all), Debian ≤ 11, Fedora several releases back, Python 2, old
  Kubernetes (≤ 1.26), etc. Note the current stable release to recommend.
- **Deprecated commands / patterns** with modern replacements, e.g.:
  - `apt-key add` → `gpg --dearmor -o /usr/share/keyrings/<name>.gpg` + a
    `signed-by=` entry in the `.list`/`.sources` file (apt-key was removed).
  - `docker-compose` (v1, hyphen) → `docker compose` (v2 plugin).
  - `service x start` → `systemctl start x`.
  - `easy_install` / `python setup.py install` → `pip install` / `python -m build`.
  - `ntpdate` → `timedatectl` / `chrony`.
- Changed defaults, renamed flags, removed features, repos that moved.
- **When you are not certain a claim is still current, verify it** against an
  authoritative source (official docs, release notes, distro EOL pages) using
  **WebSearch** / **WebFetch**. Cite what you relied on in the changelog.

**b. Links**
- Check external links resolve (not 404/dead). A quick check:

  ```bash
  curl -sS -o /dev/null -w '%{http_code} %{url_effective}\n' -IL <url>
  ```

- Upgrade `http://` → `https://` when the host supports it.
- Verify internal links (`/slug/` or `https://citizix.com/slug/`) still point to
  posts that exist (`grep -rl 'url: /slug/' content/post/`). Replace or drop
  links to removed posts.

**c. SEO structure**
- **Title**: 50–60 chars, Title Case, keyword-rich.
- **Description**: 150–160 chars, includes the primary keyword. (The
  `seo_audit.py` / `seo_fix.py` tooling covers descriptions site-wide; for a
  single post you can just fix it inline.)
- **No `keywords:` field** — it is retired (see `AGENTS.md` §7). Do not add it;
  leave any existing block alone. Put keyword work into title, description, headings.
- **Headings**: only H2–H4 in the body; the H1 is the title — remove any `#`
  H1 in the body and demote accordingly. Don't skip levels.
- **Internal linking**: ensure a "Related" section or inline links to 1–3
  relevant existing posts (find them with `grep -rl '<keyword>' content/post/`).

**d. Front-matter hygiene**
- Canonical fields present and well-formed (see template below).
- `url:` is a clean kebab-case slug — **do not change an existing published
  `url`** (it would break inbound links); only add one if missing.
- `categories` / `tags` reuse the **existing taxonomy** — don't invent new
  categories. Valid categories: the list in `scripts/categories.txt` is the only valid list (e.g. `CICD`, not `CI/CD`).
  Discover existing tags:

  ```bash
  grep -rhA15 '^tags:' content/post/ | grep -E '^\s*-\s' | sort | uniq -c | sort -rn | head -50
  ```
- **Do not add `toc: true`** — and remove it if a post already has it. The theme
  (hugo-theme-stack) renders the sidebar Table of Contents site-wide, enabled once
  in `config.yaml` under `params.widgets.page` (`- type: toc`), so a per-post
  `toc: true` is a redundant no-op, and so is `toc: false` (the theme's `default`
  treats `false` as empty, so the site-wide setting wins). Leave `toc` out of
  front matter. `draft` untouched (leave as-is unless asked).

**e. Readability & formatting**
- Every code fence declares a language (```bash, ```yaml, ```python, ```json…) —
  never a bare ``` fence.
- Fix broken formatting, stray HTML, malformed tables.
- Light copy-editing for clarity is fine; wholesale rewriting is not (conservative).

## 4. Apply the fixes

Edit the file in place with **Edit** (targeted replacements). For each issue
found in step 3:

- **Factual/version/link errors** → correct them.
- **Deprecated commands** → keep the reader unblocked: replace with the modern
  command, and where an older system still needs the old way, show both, e.g.:

  ````markdown
  On modern APT-based systems (Ubuntu 22.04+, Debian 12+):

  ```bash
  curl -fsSL https://example.com/key.gpg | sudo gpg --dearmor \
    -o /usr/share/keyrings/example.gpg
  echo "deb [signed-by=/usr/share/keyrings/example.gpg] https://example.com/apt stable main" \
    | sudo tee /etc/apt/sources.list.d/example.list
  ```

  > On older releases you may still see `apt-key add`, which is now deprecated
  > and removed in newer APT.
  ````

- **SEO/structure** → tighten title/description, fix
  headings, add internal links.
- Preserve everything that is still correct.

## 5. Handle uncertainty explicitly

If, after verifying (step 3a), you still cannot confirm current best practice:

- Do **not** invent a fix. Either leave the original with a brief, dated caveat
  in prose — e.g. *"As of <today>, verify the latest steps in the [official
  docs](…)."* — **or** list it under "Needs your decision" in the report
  (step 8) and leave the content unchanged.
- Prefer flagging over guessing every time.

## 6. Record the update

For substantive edits, set `lastmod` to the timestamp from step 2 (add the field right after `date:` if
it is missing); **leave `date:` unchanged**. Add any missing canonical fields.
Reference template (only fill what's missing — don't reorder existing fields
unnecessarily):

```yaml
---
title: "Keyword-Rich Title in Title Case"
description: "150–160 char summary including the primary keyword."
author: Eutychus Towett
type: post
url: /existing-slug/              # never change an already-published slug
date: 2021-10-14T16:32:05+00:00   # original — unchanged
lastmod: <output of the date command from step 2>
categories:
  - <existing category>
tags:
  - <existing tag>
draft: false   # preserve existing value
---
```

(No `toc:` field — the theme handles the Table of Contents site-wide; see step 3d.)

## 7. Validate

Run `make content-sanity` and `make content-lint-changed`. Run `make check` for
publication-ready articles. Drafts are excluded from the production build, so
preview them with `make serve` and verify link targets separately. Report
untested commands and unresolved issues. Do not commit, push or deploy without a request.

## 8. Report to the user

Summarize the refresh — do not embed this in the post file:

1. **File & age** — path, original date, age, new `lastmod`.
2. **Changelog table**:

   | Issue | Fix | Reason |
   |-------|-----|--------|
   | `apt-key add` (removed in APT) | `signed-by=` keyring | modern APT deprecation |
   | Ubuntu 20.04 (EOL Apr 2025) | note current LTS | keep guide runnable |

3. **SEO summary** — before/after for title length, description length, category/tag
   count, heading fixes, internal links added.
4. **Verified claims** — anything you fact-checked via web, with the source.
5. **Needs your decision** — anything you flagged rather than changed (step 5).

Do **not** commit, push, or publish unless the user explicitly asks. Every push
to `main` deploys to production.

## Batch / sweep mode

To work through many old posts in priority order:

1. `make refresh-triage` (or `uv run --project scripts scripts/refresh_triage.py --top 30`) to get
   a ranked list.
2. Refresh the highest-scoring posts one at a time with steps 1–8.
3. Re-run triage periodically to watch the backlog shrink.

Keep each post a separate, reviewable change — refresh, report, then move on.
