# Citizix

Content for personal blog at [citizix.com](https://citizix.com)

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

## Local development

Install Hugo extended 0.172.4, Dart Sass, uv and lychee. From the repository root run

```sh
git submodule update --init --recursive
make doctor
make hooks
make serve
```

Preview drafts at http://localhost:1313. Run `make check` before pushing.
See [AGENTS.md](AGENTS.md) for current front matter, [the handbook](docs/README.md)
for operations and [shared skills](.agents/skills/) for article workflows.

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
uv run --project scripts scripts/generate_og_image.py
# or: make og-image
```

Edit the script to tweak the wordmark, slogan, colours, or layout, then re-run.

## Deploy

Cloudflare (Workers/Pages) builds and serves the site from this repo; every push to `main` deploys. Build command `./build.sh`, output directory `public`. Path redirects go in `static/_redirects` (Cloudflare syntax); the `www` -> apex redirect is configured in the Cloudflare dashboard. When bumping Hugo, update `.github/workflows/*.yml` and the `HUGO_VERSION` build variable on Cloudflare.

The theme stylesheet needs Dart Sass: `brew install sass/sass/sass`.
