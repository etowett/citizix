# Citizix

Content for personal blog at [citizix.com](https://citizix.com)]

Slogan: Automate. Innovate. Optimize.

## Upgrading the Hugo theme

The site uses [hugo-theme-stack](https://github.com/CaiJimmy/hugo-theme-stack) as a Git submodule. To get the latest changes:

**1. Update the submodule to the latest commit** (default branch, usually `main`):

```sh
git submodule update --remote themes/hugo-theme-stack
```

**2. Commit the new theme reference** in this repo:

```sh
git add themes/hugo-theme-stack
git commit -m "chore: upgrade hugo-theme-stack"
```

**Optional — pin to a specific tag or commit:**

```sh
cd themes/hugo-theme-stack
git fetch --tags
git checkout v3.21.0   # or a specific commit hash
cd ../..
git add themes/hugo-theme-stack
git commit -m "chore: pin hugo-theme-stack to v3.21.0"
```

**If the theme is not yet a submodule** (first-time add or re-add after removal):

```sh
git submodule add https://github.com/CaiJimmy/hugo-theme-stack.git themes/hugo-theme-stack
git add .gitmodules themes/hugo-theme-stack
git commit -m "chore: add hugo-theme-stack as submodule"
```

**After cloning the repo**, others need to fetch the theme once:

```sh
git submodule update --init --recursive
```

## Testing

**Validate content sanity (same as CI)** — run before pushing to avoid CI failing on future/expired pages:

```sh
make content-sanity
```

If it fails, CI rejects future-dated or expired content. To see which pages to fix:

```sh
hugo list future

hugo list expired
```

Then either update the front matter (`date` or `expirydate`) in those files, or remove the content. Re-run `make content-sanity` until it passes.

To test prod build

Build

```sh
hugo
```

Run

```sh
python -m http.server -d ./public
```

## Getting Last modified date

For the `lastmod` date in meta

```sh
date -u +"%Y-%m-%dT%H:%M:%S%z"
```

## Working with the blog

Create new post, example

```sh
hugo new post/how-to-setup-deepseek-locally-on-ubuntu-22.04-server-with-ollama.md
```

Add these to the header metadata - frontmatter

```toml
---
title: "SEO friendly title, good enough"
description: "description for SEO friendly title, good enough"
keywords: ["ai", "ubuntu", "deepseek", "ollama", "open-webui"]
url: /how-to-site-url-friendly/
type: post
author: Eutychus Towett
date: 2025-02-18T10:40:23+03:00
categories:
  - Linux
  - AI
tags:
  - ai
  - ubuntu
  - deepseek
  - ollama
  - open-webui
---
```

If modified

```toml
lastmod: 2025-01-27T07:50:58+00:00
```

Gen with

```sh
date -u +"%Y-%m-%dT%H:%M:%S%z"
```

## SEO

The site-wide social-share (OpenGraph/Twitter) image is a branded **1200×630** PNG at `static/og-default.png`. It is referenced as:

- `config.yaml` → `params.defaultImage.opengraph.src` (the site-wide fallback for any page without its own `image`)
- `content/_index.md` front matter → `image` (the homepage share image)
- `layouts/partials/head/schema.html` → the Article JSON-LD `image` fallback

The square `android-chrome-512x512.png` is kept only as the Organization/publisher **logo** in the JSON-LD structured data.

### Regenerating the OG image

The image is generated from `scripts/generate_og_image.py`. Pillow is provided
by the uv project, so no manual venv is needed:

```sh
uv run scripts/generate_og_image.py
# or: make og-image
```

Edit the script to tweak the wordmark, slogan, colours, or layout, then re-run.

## Deploy

Cloudflare (Workers/Pages) builds and serves the site from this repo; every push to `main` deploys. Build command `./build.sh`, output directory `public`. Path redirects go in `static/_redirects` (Cloudflare syntax); the `www` -> apex redirect is configured in the Cloudflare dashboard. When bumping Hugo, update `.github/workflows/*.yml` and the `HUGO_VERSION` build variable on Cloudflare.

The theme stylesheet needs Dart Sass: `brew install sass/sass/sass`.

## AI Prompt

I would like to create a blog on how to To export Amazon EKS logs to CloudWatch using Fluent Bit. After successfully setting up @k8s/releases/aws-fluent-bit/ for exporting logs to cloudwatch, I would like to set
up a blog article for my blog at citizix.com based on hugo static site generator.
Please analyze the set up here @k8s/releases/aws-fluent-bit/ and from it create a detailed and comprehensive blog.
Make it comprehensive and detailed and explain everything from ground up from details about what it is, what we need, how we set up with code snippets well explained for everything.

Use this as an example for frontmatter for the header metadata and make it well optimized for SEO, but please update to fit our blog

```
---
title: "How to To export Amazon EKS logs to CloudWatch using Fluent Bit "
description: "Step-by-step guide on To export Amazon EKS logs to CloudWatch using Fluent Bit"
keywords: ["ai", "ubuntu", "deepseek", "ollama", "open-webui"]
url: /how-to-setup-deepseek-locally-on-ubuntu-22.04-server-with-ollama/
type: post
author: Eutychus Towett
date: 2025-02-18T10:40:23+03:00
categories:
  - EKS
  - AI
tags:
  - ai
  - ubuntu
  - deepseek
  - ollama
  - open-webui
---
```

## Simple for existing

Please help improve and seo optimize this blog article. Make it thorough.
