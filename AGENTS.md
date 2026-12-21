# AGENTS.md

Canonical agent guide for **citizix.com**. Cross-tool standard (Claude Code, Cursor, Codex, etc.). Keep it accurate; for exhaustive detail see [`.claude/agents.md`](.claude/agents.md).

## 1. Project overview

Citizix is a technical blog covering Linux, DevOps, databases, containers, Kubernetes, and cloud tooling.

- **Slogan:** Automate. Innovate. Optimize.
- **Live URL:** https://citizix.com
- **Content:** ~495 posts in `content/post/`, plus static pages in `content/page/`.

## 2. Tech stack

- **Hugo** (extended, ~v0.172.4) — static site generator, with **Dart Sass** for the theme stylesheet (`brew install sass/sass/sass` locally; `build.sh` fetches it on Linux).
- **Theme:** [`hugo-theme-stack`](themes/hugo-theme-stack), pulled in as a **git submodule**.
- **Config:** `config.yaml` (YAML), base URL `https://citizix.com`.
- **Deploy:** Cloudflare (Workers/Pages free plan), git-connected. **Every push to `main` deploys to production.** Cloudflare's build command is `./build.sh` (output `public`); `make hugo` and CI run the same script. No Docker, nginx, or deploy workflow in this repo.
- **Scripts:** Python in `scripts/`, which is a self-contained **[uv](https://docs.astral.sh/uv/)** project (Python **3.14**, pinned in `scripts/.python-version`; deps in `scripts/pyproject.toml`, locked in `scripts/uv.lock`). Run any script **from the repo root** with `uv run --project scripts scripts/<name>.py` — the `--project scripts` flag points uv at the project while cwd stays at the repo root so `content/post` resolves correctly; uv provisions the interpreter and deps (e.g. Pillow) automatically. Never call `python3 scripts/...` or hand-roll a venv.

## 3. Repo layout

```
.
├── config.yaml                 # Hugo site config (YAML)
├── content/
│   ├── _index.md               # Homepage content
│   ├── post/                   # ~495 blog posts
│   └── page/                   # about-us, contact-us, privacy-policy, search
├── layouts/                    # Local theme overrides (_default, partials, shortcodes, ...)
├── static/                     # Favicons, robots.txt, ads.txt, images
├── scripts/                    # uv project + Python tooling (run from repo root: `uv run --project scripts scripts/<name>.py`)
│   ├── pyproject.toml          # uv project (Python 3.14) + deps
│   ├── uv.lock                 # locked deps (committed)
│   ├── .python-version         # pins Python 3.14 for uv
│   ├── content_sanity.py       # CI content sanity check
│   ├── refresh_triage.py       # rank posts needing a refresh
│   ├── seo_audit.py / seo_fix.py / seo_apply.py  # SEO description tooling
│   └── generate_og_image.py    # branded OG image (needs Pillow)
├── themes/
│   └── hugo-theme-stack/       # Theme submodule — DO NOT edit directly
├── .github/workflows/
│   ├── ci.yml                  # PR checks: production build, content sanity, link check
│   ├── external-links.yml      # Weekly outbound link check (opens an issue)
│   └── markdownlint.yaml       # Markdown lint
├── build.sh                    # Production build — Cloudflare build command; `make hugo` wraps it
├── Makefile
└── .claude/agents.md           # Detailed legacy guide
```

**Permalinks:** posts default to `/p/:slug/`, but most posts set an explicit `url:` in front matter (e.g. `/how-to-merge-multiple-kubeconfig-files-into-one/`) which overrides. Pages -> `/:slug/`.

## 4. Common commands

| Task | Command |
|------|---------|
| Local dev server (incl. drafts) | `make serve` |
| **All CI checks (run before pushing)** | **`make check`** |
| Production build | `make hugo` |
| Content sanity check | `make content-sanity` |
| Internal link check (lychee) | `make link-check` |
| Enable git hooks (once per clone) | `make hooks` |
| Rank posts needing a refresh | `make refresh-triage` |
| Monthly GA4 + Search Console KPIs | `make ga-report` (`MONTH=YYYY-MM`, `INDEX=1`) |
| Ping IndexNow (Bing) after a deploy | `make indexnow` (`DAYS=N`, `ALL=1`) |
| Cloudflare deploy status + build log | `make cf-logs` (`DEPLOY=<id>`, `LINES=N`) |
| Regenerate branded OG image | `make og-image` |
| Run any Python script | `uv run --project scripts scripts/<name>.py` |
| Get ISO 8601 timestamp | `date -u +"%Y-%m-%dT%H:%M:%S+00:00"` |
| Init/update theme submodule | `git submodule update --init --recursive` |
| Clean build artifacts | `make clean` |

## 5. Creating a blog post

**Prefer the `create-blog` skill** at `.claude/skills/create-blog/` — it scaffolds SEO-ready posts with the correct front matter and slug. When asked to create a post, use it first.

Manual fallback: create `content/post/<kebab-slug>.md` and use the canonical front matter below. Get the date via `date -u +"%Y-%m-%dT%H:%M:%S+00:00"`.

```yaml
---
title: "Keyword-Rich Title in Title Case"   # 50-60 chars
description: "Compelling summary with the primary keyword."  # 150-160 chars
author: Eutychus Towett
type: post
url: /seo-friendly-slug/
date: 2026-06-06T10:00:00+00:00   # ISO 8601 with timezone
categories:
  - Linux
tags:
  - ubuntu
draft: false
---
```

Optional fields: `lastmod` (update on substantive edits), `image` (featured/OG image path).

**Do not add `toc: true`.** The theme (hugo-theme-stack) renders the sidebar Table
of Contents site-wide — it is enabled once in `config.yaml` under
`params.widgets.page` (`- type: toc`) and shows automatically on any post with
enough headings. A per-post `toc` does nothing either way: `toc: true` is redundant,
and `toc: false` does **not** opt a page out — the theme computes
`default .Site.Params.article.toc .Params.toc`, and Hugo's `default` treats `false`
as empty, so the site-wide `true` wins. Leave `toc` out of front matter entirely;
suppressing the TOC on one page would need a layout override.

## 5a. Refreshing an existing post

**Prefer the `refresh-post` skill** at `.claude/skills/refresh-post/` — it audits,
validates, fixes, and modernizes an existing post (outdated versions, EOL distros,
deprecated commands, dead links, SEO) **conservatively**, preserving the author's
voice and structure. It sets `lastmod`, leaves the original `date` and published
`url` untouched, runs `make content-sanity`, and reports a changelog. It does not
commit or publish.

To decide **which** posts to refresh first, run `make refresh-triage`
(`scripts/refresh_triage.py`) — a dependency-free heuristic ranker that scores
every post by staleness (age, missing `lastmod`, EOL software, deprecated
commands, SEO gaps). Tune the signal tables at the top of the script as releases
age out.

## 6. Conventions

- **File naming:** kebab-case, optional `YYYY-MM-DD-` prefix (e.g. `2021-11-12-how-to-install-erlang-on-fedora-35.md`).
- **Categories:** pick from the list below. **Do not invent a new one** — a category with one
  post is thin content, and the previous version of this list was wrong (it named two categories
  that did not exist and omitted 27 that did), which is how the archive grew to 41 categories for
  497 posts. If nothing fits, use the closest match and add a specific **tag** instead.

  | Category | Posts | | Category | Posts |
  |---|--:|---|---|--:|
  | `Linux` | 223 | | `Terraform` | 18 |
  | `Database` | 114 | | `DevOps` | 17 |
  | `Containers` | 69 | | `Logging` | 13 |
  | `Open Source` | 68 | | `Queueing` | 11 |
  | `Kubernetes` | 65 | | `Caching` | 9 |
  | `Monitoring` | 58 | | `GCP` | 9 |
  | `How-To` | 47 | | `BSD` | 8 |
  | `Automation` | 35 | | `Cloud` | 6 |
  | `Security` | 30 | | `Infrastructure` | 6 |
  | `Programming` | 28 | | `Virtualization` | 6 |
  | `AWS` | 26 | | `Networking` | 5 |
  | `CICD` | 22 | | `Web Servers` | 5 |
  | | | | `Disaster Recovery`, `GitOps`, `AI`, `Self-Hosting` | 1–2 |

  Note `CICD`, not `CI/CD` — a slash in a term makes a messy URL.

- **Tags:** reuse existing ones; they are free-form and specific. Use lowercase kebab-case
  (`rocky-linux`, `docker-compose`), never spaces or mixed case — variants like `rocky linux` and
  `almalinux`/`alma-linux` split one topic across separate term pages.
- **Code fences:** always specify a language (` ```bash `, ` ```yaml `, ...).
- **Internal links:** link to related posts where relevant.
- **Edits:** update `lastmod` on substantive content changes.

## 7. SEO rules

- **Title:** 50-60 chars, keyword-rich, Title Case.
- **Description:** 150-160 chars, includes the primary keyword.
- **No `keywords:` front matter.** The field is retired. Search engines have ignored
  `<meta name="keywords">` since 2009, so the theme no longer renders it and it is not
  emitted in JSON-LD either. Existing values on ~141 older posts are inert; leave them
  alone, but do not add the field to new posts. Put the keyword work into the **title**,
  **description** and **headings**, which are what actually rank.
- **Slug:** clean, descriptive, set via `url:`.
- **Headings:** proper H2-H4 hierarchy (don't skip levels).
- **Internal linking:** cross-link to related posts.
- **OG image:** set/expect an `image` for sharing previews.

## 8. Git & PR workflow

- **No AI attribution, anywhere.** Commits and pull requests carry **no** `Co-Authored-By: Claude`
  trailer, **no** `Claude-Session:` link, and **no** "🤖 Generated with Claude Code" footer. This is
  a personal blog under a byline; the history should read as the author's. It is enforced in three
  places, so you do not have to remember it:
  1. `.claude/settings.json` sets `attribution` to empty strings (`commit`, `pr`) with
     `sessionUrl: false` — Claude Code never appends the footer in the first place.
  2. `.claude/hooks/guard-attribution.sh` (a `PreToolUse` hook on `Bash`) **blocks** any
     `git commit` / `gh pr create` / `gh pr edit` whose message or body still contains one.
  3. `.githooks/commit-msg` **strips** it from any commit, from any tool — run `make hooks` once
     per clone to enable it (git does not track `.git/hooks`).
- **No worktrees. Work in the current working tree.** Make every change in the checkout the session
  started in, on whatever branch is checked out — do not run `EnterWorktree` or `git worktree add`,
  and do not create a branch per change. This overrides any global "worktree before touching files"
  rule. Use a worktree only when the user explicitly asks for one in the current conversation.
  Small edits pile up in one tree and ship together; one PR per tweak is noise.
- **Commit messages:** imperative subject; blank line; body explaining **why**. The diff already
  shows *what* changed.
- **Never commit to `main` directly** if the change is non-trivial — branch, then open a PR.
- **Run `make check` before pushing** anything that touches `content/`. It runs exactly what CI runs
  (production build, content sanity, link check) in ~5s. `.githooks/pre-push` runs it automatically
  once `make hooks` is enabled; `git push --no-verify` bypasses it.

## 9. Guardrails

- **Cloudflare deploys the site**, not GitHub Actions. Do not add a deploy workflow, Dockerfile, or nginx config. Path redirects go in `static/_redirects` (Cloudflare syntax: splats/placeholders, no regex); host redirects (`www` -> apex) live in the Cloudflare dashboard.
- **Bumping Hugo** means three places: `ci.yml`, `external-links.yml`, and `HUGO_VERSION` in the Cloudflare dashboard. Dart Sass is pinned once, as `DART_SASS_VERSION` in `build.sh`.
- **A merge to `main` is a production deploy.** Run `make check` and keep `main` green.
- **ALWAYS run `make content-sanity` before committing.** CI fails the build on any future-dated or expired pages (drafts are only reported).
- **Never link to an unrendered post.** A link to a post that is `draft: true` or future-dated builds
  clean in Hugo but dangles on the live site — `make link-check` (lychee) is what catches it, and CI
  fails on it. Before adding a "Related content" link, confirm the target actually renders.
- **Never set `draft: false`** unless the post is ready to publish.
- **Dates must be ISO 8601 with timezone** (`+00:00`).
- **Do not edit the theme submodule** (`themes/hugo-theme-stack/`) directly — override in local `layouts/` instead.

## 10. More detail

For the exhaustive legacy guide, see [`.claude/agents.md`](.claude/agents.md).

Analytics and search access (GA4, Search Console, Bing, IndexNow, AdSense) and the monthly KPI
routine: [`docs/analytics.md`](docs/analytics.md). Cloudflare Pages deploy status and build logs (`make cf-logs`): [`docs/cloudflare.md`](docs/cloudflare.md). This repo is self-contained: keep the docs it needs in `docs/`
and do not link to docs in other repos.

`CLAUDE.md` is a symlink to this file — Claude Code auto-loads `CLAUDE.md`, so the symlink is what
makes these rules reach a session rather than sitting in a file nobody reads. Keep the rules here.
