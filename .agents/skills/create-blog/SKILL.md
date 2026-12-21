---
name: create-blog
description: >-
  Create an SEO-friendly Hugo blog post for the citizix.com Linux/DevOps site
  from supplied content. Use this skill whenever the user wants to create,
  scaffold, generate, draft, or publish a blog post or article for this Hugo
  blog — especially when they provide an input file (raw notes, a draft .md, or
  a .txt) or paste content. Trigger phrasings include "create a blog",
  "create-blog", "turn this file into a blog post", "scaffold a post", "publish
  this draft", "write an SEO post from <file>", "make a blog post from these
  notes", and "generate a Hugo article". The skill reads the input, derives an
  SEO title/description/slug, reuses the existing taxonomy
  (categories/tags), writes a correctly front-mattered post to content/post/,
  and validates it.
---

# create-blog

Turn supplied content into a polished, SEO-friendly Hugo blog post under
`content/post/` for the citizix.com Linux/DevOps blog, with correct front
matter, ready for publishing, and validated.

Follow these steps in order.

Search existing articles for overlapping intent before creating a file. Check
filenames, URLs and aliases for collisions. Never overwrite an existing article.
Keep requested drafts unpublished. Set `draft: false` only for a finished article
intended for publication. Verify version-sensitive instructions against upstream sources.

## 1. Obtain the input content

- If the user passed a file path as an argument (e.g. `/create-blog ./draft.md`,
  a `.md`, `.txt`, or notes file), read it with the **Read** tool. Use the
  absolute path.
- If the user pasted content inline, use that text directly.
- If **no** content or file path was provided, stop and ask the user to supply
  the content or a path to an input file before continuing.

## 2. Analyze the content

Read the input fully, then derive:

- **Primary topic** — what the post is fundamentally about.
- **Target keyword** — the main search phrase a reader would type (e.g.
  "install erlang on fedora 35", "merge kubeconfig files").
- **Secondary terms** — supporting phrases found in the content, to weave into
  the description and headings.
- **Appropriate category and tags** for a Linux/DevOps audience.

## 3. Reuse the existing taxonomy

Do **not** invent new categories or tags when an existing one fits.

- Pick the closest category; the list in `scripts/categories.txt` is the only valid list (e.g. `CICD`, not `CI/CD`).
- To discover existing **tags** already in use, grep the front matter of
  existing posts, for example:

  ```bash
  grep -rhA15 '^tags:' content/post/ | grep -E '^\s*-\s' | sort | uniq -c | sort -rn | head -50
  ```

  Prefer matching tags that already exist; only add a new tag if nothing
  suitable is present.
- You may also scan related posts to find internal-link targets for the
  "Related Content" section (step 6):

  ```bash
  grep -rl '<related-keyword>' content/post/
  ```

## 4. Generate SEO metadata

Produce:

- **title** — 50–60 characters, Title Case, keyword-rich.
- **description** — 150–160 characters, compelling, includes the primary
  keyword.
- **url** — a clean kebab-case slug, e.g. `/how-to-install-x-on-ubuntu-24-04/`.

> Do **not** add a `keywords:` field. It is retired — search engines have ignored
> `<meta name="keywords">` since 2009, the theme no longer renders it, and it is not
> emitted in JSON-LD. Put the keyword work into the title, description and headings.

- **date** — the current timestamp. Generate it with Bash so it is never
  future-dated (CI fails on future-dated posts):

  ```bash
  date -u +"%Y-%m-%dT%H:%M:%S+00:00"
  ```

  Use the exact output as the `date` value.

## 5. Write the post file

Write to `content/post/<kebab-slug>.md` (you may optionally prefix the filename
with `YYYY-MM-DD-`, e.g. `content/post/2026-06-06-how-to-...md`). Use the
**Write** tool.

Use this EXACT front-matter template:

```yaml
---
title: "..."
description: "..."
author: Eutychus Towett
type: post
url: /seo-friendly-slug/
date: <output of the date command>
categories:
  - <existing category>
tags:
  - <existing tag>
draft: true
---
```

Do **not** add `toc: true`. The theme renders the sidebar Table of Contents
site-wide (enabled once in `config.yaml` under `params.widgets.page: - type: toc`),
so a per-post `toc: true` is a redundant no-op, and `toc: false` does not opt a
page out either (the theme's `default` treats `false` as empty). Leave `toc` out
of front matter.

Optional fields the user may add: `lastmod` (an ISO 8601 timestamp of the last
edit) and `image` (a header/social image path). Only include them if relevant.

## 6. Shape the body for SEO and quality

Enforce all of the following when writing the post body:

- **Strong intro paragraph** that states what the reader will learn and
  includes the primary keyword early (ideally in the first sentence or two).
- **Heading hierarchy**: use H2 through H4 without skipping levels. The H1 comes from
  the title — never add an H1 in the body. The theme TOC uses heading levels
  2–4.
- **Code blocks must specify a language** for syntax highlighting — use
  ```bash, ```yaml, ```python, ```json, etc. Never use a bare ``` fence.
- **Step-by-step, practical, production-oriented content** — this blog's style
  is installation guides, how-tos, and complete walkthroughs. Number the steps
  or use clear H2 sections.
- **Related Content / internal links**: add a section linking to related
  existing posts where relevant. Prefer root-relative `/<slug>/` links discovered in step 3.
- **Conclusion**: a short closing section summarizing what was accomplished.
- **Fidelity**: preserve the user's technical substance. Do not fabricate
  commands, flags, or output — keep examples faithful to the source content.

## 7. Validate

Run `make content-sanity` and `make content-lint-changed`. Run `make check` for
publication-ready articles. Drafts are excluded from the production build, so
preview them with `make serve` and verify link targets separately. Report
untested commands and unresolved issues. Do not commit, push or deploy without a request.

## 8. Final output

Tell the user:

- The created file path (absolute).
- The slug / URL.
- The chosen category and tags.
- A note to preview locally with `make serve` (http://localhost:1313).
