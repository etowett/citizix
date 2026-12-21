> Historical record only. Follow [current instructions](../../AGENTS.md).

# Citizix Blog - AI Agent Guide

> **No worktrees.** Make all changes in the current working tree; use a worktree only when the
> user explicitly asks. See `AGENTS.md` §8 (canonical).

## Project Overview

**Citizix** is a technical blog focused on DevOps, Cloud, Infrastructure, Open Source, and Linux topics. The site is live at [citizix.com](https://citizix.com).

**Slogan:** Automate. Innovate. Optimize.

**Content Statistics:**

- ~489 blog posts covering various technical topics
- Primary focus: Linux, Database, Containers, Kubernetes, Monitoring, Automation
- Maintained since 2020

## Technology Stack

### Core Technologies

- **Static Site Generator:** Hugo (v0.169.0 with extended features) + Dart Sass
- **Theme:** [hugo-theme-stack](https://github.com/CaiJimmy/hugo-theme-stack) (managed as Git submodule)
- **Language:** English (en-us)
- **Configuration:** YAML (`config.yaml`)
- **Hosting:** Cloudflare (Workers/Pages free plan), git-connected build

### Infrastructure

- **Hosting/CDN:** Cloudflare builds `public/` from the repo and serves it as static assets
- **CI:** GitHub Actions (`ci.yml`) runs `make check`-equivalent checks on PRs; it does not deploy
- **Analytics:** Google Analytics (G-3N524KGTGT)
- **Comments:** Disqus (shortname: citizix)

## Content Structure

### Main Content Types

- **Blog Posts:** Located in `content/post/`
- **Pages:** Located in `content/page/` (about-us, contact-us, privacy-policy, search)

### Content Categories (Top 10)

1. **Linux** (209 posts) - Largest category
2. **Database** (109 posts) - PostgreSQL, MySQL, MariaDB, Redis, MongoDB
3. **Containers** (67 posts) - Docker, Docker Compose, container orchestration
4. **Open Source** (62 posts)
5. **Monitoring** (54 posts) - Prometheus, Grafana, Zabbix
6. **Kubernetes** (54 posts) - K8s deployments, configurations
7. **How-To** (45 posts)
8. **Automation** (28 posts) - Ansible, Terraform, SaltStack
9. **Programming** (26 posts)
10. **CI/CD** (24 posts) - Jenkins, GitHub Actions

### Popular Tags

- Linux distributions: `ubuntu`, `rocky-linux`, `centos`, `debian`, `fedora`, `alma-linux`, `opensuse`
- Technologies: `kubernetes`, `docker`, `postgres`, `mysql`, `redis`, `nginx`, `ansible`, `terraform`
- Topics: `docker-compose`, `grafana`, `jenkins`, `monitoring`, `devops`

### Content Topics Covered

- **Linux Administration:** Installation, configuration, management of various distros
- **Database Systems:** PostgreSQL (all versions), MySQL, MariaDB, MongoDB, Cassandra, Redis
- **Container Technologies:** Docker, Docker Compose, LXC, Podman
- **Kubernetes:** Cluster setup, Helm, deployments, monitoring, logging
- **Infrastructure as Code:** Terraform, Packer, Ansible, Puppet, SaltStack
- **Monitoring & Observability:** Prometheus, Grafana, InfluxDB, Telegraf, Loki, Jaeger
- **Cloud Platforms:** AWS (EC2, EKS, S3, ECR, RDS, AMI), GCP, Cloudflare Workers
- **Web Servers:** Nginx, Apache
- **CI/CD:** Jenkins, GitHub Actions
- **Programming Languages:** Python, Go, PHP, Java, Erlang
- **Messaging & Queuing:** RabbitMQ, Kafka
- **Security:** SFTP, SSL/TLS, Vault, FreeIPA
- **Virtualization:** KVM, Vagrant, Multipass

## Blog Post Front Matter Structure

### Required Fields

```yaml
---
title: "Your Post Title Here"
description: "SEO-friendly description"
url: /your-post-slug/
type: post
author: Eutychus Towett
date: 2026-01-29T10:40:23+00:00
categories:
  - Linux
  - Database
tags:
  - ubuntu
  - postgresql
  - ansible
keywords:
  - keyword 1
  - keyword 2
draft: false
---
```

Do **not** add `toc: true`. The hugo-theme-stack sidebar Table of Contents is
enabled site-wide in `config.yaml` (`params.widgets.page: - type: toc`) and renders
automatically on any post with enough headings, so a per-post `toc: true` is a
redundant no-op. `toc: false` is a no-op too: the theme's `default` treats `false`
as empty, so the site-wide setting wins and there is no per-page opt-out.

### Optional Fields

```yaml
lastmod: 2026-01-29T07:50:58+00:00 # Use when content is updated
image: /path/to/featured-image.jpg # Featured image
```

### Naming Conventions

- **File naming:** `YYYY-MM-DD-kebab-case-title.md` or `kebab-case-title.md`
- **URL structure:** `/p/slug/` for posts, `/slug/` for pages
- **Images:** Stored in `static/` directory

## Development Workflow

### Creating New Content

1. **Generate new post:**

   ```bash
   hugo new post/how-to-setup-postgresql-15-on-ubuntu-24-04.md
   ```

2. **Add proper front matter** (see structure above)

3. **Get current timestamp for lastmod:**

   ```bash
   date -u +"%Y-%m-%dT%H:%M:%S%z"
   ```

4. **Write content** using Markdown with:
   - Clear headings hierarchy (H2, H3, H4)
   - Code blocks with language specification
   - Step-by-step instructions
   - Practical examples
   - Screenshots/diagrams when helpful

### Local Development

```bash
# Start Hugo development server with drafts
hugo server -D

# Or use Makefile
make serve
```

Access at: `http://localhost:1313`

### Content Validation

**IMPORTANT:** Always run content sanity check before committing:

```bash
# Check for future-dated or expired content
make content-sanity

# Or directly (from the repo root)
uv run --project scripts scripts/content_sanity.py
```

This validates:

- ✅ No future-dated posts (would be hidden)
- ✅ No expired posts (would be hidden)
- ℹ️ Drafts are reported but don't fail

**If validation fails:**

```bash
# List problematic posts
hugo list future
hugo list expired

# Fix by updating front matter date/expirydate or removing content
```

### Building the Site

```bash
# Production build (same as CI)
make hugo

# Or manual build
hugo \
  --environment production \
  --minify \
  --enableGitInfo \
  -b https://citizix.com \
  --gc \
  --cleanDestinationDir \
  --printPathWarnings \
  --printI18nWarnings \
  --panicOnWarning

# Local test build
hugo

# Serve locally
python -m http.server -d ./public
```

## Theme Management

The blog uses `hugo-theme-stack` as a Git submodule.

### Updating Theme

```bash
# Update to latest commit
git submodule update --remote themes/hugo-theme-stack

# Commit the update
git add themes/hugo-theme-stack
git commit -m "chore: upgrade hugo-theme-stack to latest"
```

### Pinning Specific Version

```bash
cd themes/hugo-theme-stack
git fetch --tags
git checkout v3.21.0   # or specific commit
cd ../..
git add themes/hugo-theme-stack
git commit -m "chore: pin hugo-theme-stack to v3.21.0"
```

### Initial Setup (Clone)

```bash
# After cloning the repo
git submodule update --init --recursive
```

## Deployment

Cloudflare (Workers/Pages free plan) is connected to the GitHub repo and runs the
Hugo build itself; there is no deploy workflow in `.github/workflows/`.

- **Trigger:** every push to `main` deploys to production. Merging a PR is a deploy.
- **Build command:** `./build.sh`, output directory `public`. `make hugo` and CI run
  the same script.
- **Hugo version:** the `HUGO_VERSION` build variable on Cloudflare (v0.169.0). Keep it
  equal to `hugo-version` in `.github/workflows/ci.yml` and `external-links.yml`.
- **Dart Sass:** the theme stylesheet compiles with Dart Sass
  (`layouts/_partials/head/style.html`). `build.sh` downloads it on Linux when
  missing; its version is `DART_SASS_VERSION` in `build.sh`. Locally:
  `brew install sass/sass/sass`.
- **Redirects:** path redirects go in `static/_redirects` (none today). Host-level redirects (`www.citizix.com` -> apex)
  live in the Cloudflare dashboard, not in the repo.

## Directory Structure

```
citizix/
├── .claude/              # Claude Code configuration
│   └── settings.local.json
├── .github/
│   └── workflows/        # CI/CD workflows
├── archetypes/           # Content templates
│   └── default.md
├── assets/               # Theme assets, styles
├── content/
│   ├── post/            # Blog posts (~489 files)
│   ├── page/            # Static pages
│   └── _index.md        # Homepage content
├── layouts/              # Custom Hugo layouts
├── public/               # Generated site (gitignored)
├── resources/            # Hugo resources cache
├── scripts/
│   └── content_sanity.py  # Content validation script
├── static/               # Static assets (images, favicon, etc.)
├── themes/
│   └── hugo-theme-stack/ # Theme submodule
├── config.yaml           # Main Hugo configuration
├── build.sh              # Production build (Cloudflare build command)
├── Makefile              # Common tasks
└── readme.md             # Project documentation
```

## Configuration Details

### Key Config Settings (`config.yaml`)

- **Base URL:** `https://citizix.com`
- **Pagination:** 10 posts per page
- **Permalinks:** `/p/:slug/` for posts
- **Featured Image Field:** `image`
- **RSS:** Full content enabled
- **Table of Contents:** Enabled, levels 2-4, ordered
- **Syntax Highlighting:** Enabled with line numbers
- **Image Processing:** Enabled for covers and content

### Social Links

- **GitHub:** <https://github.com/citizix>
- **Twitter:** <https://twitter.com/citizixdotcom> (@citizixdotcom)

### Widgets

- Search (homepage)
- Categories (limit: 10)
- Tag cloud (limit: 10)
- Table of Contents (on posts)

## Writing Guidelines

### Content Style

- **Practical and hands-on** - Focus on real-world implementations
- **Step-by-step instructions** - Clear, numbered steps
- **Code examples** - Always include working code snippets
- **Production-ready** - Include security, performance, monitoring considerations
- **Complete guides** - Cover installation, configuration, testing, troubleshooting
- **Multi-distribution** - Often cover multiple Linux distros

### Common Post Patterns

1. **Installation Guides**
   - Prerequisites
   - Installation steps
   - Configuration
   - Verification
   - Post-install tasks

2. **How-To Guides**
   - Problem statement
   - Solution overview
   - Implementation steps
   - Testing
   - Troubleshooting

3. **Complete/Production Guides**
   - Introduction & context
   - Architecture overview
   - Prerequisites
   - Detailed setup
   - Security hardening
   - Monitoring setup
   - Best practices
   - Troubleshooting

### SEO Optimization

- **Title:** Clear, keyword-rich, 50-60 characters
- **Description:** Compelling, includes main keywords, 150-160 characters
- **URL:** Clean, keyword-based slugs
- **Keywords:** 3-7 relevant keywords
- **Headings:** Proper H2-H4 hierarchy with keywords
- **Internal linking:** Link to related blog posts

## Common Tasks & Commands

### Content Management

```bash
# Create new post
hugo new post/title-of-post.md

# List drafts
hugo list drafts

# List future posts
hugo list future

# List expired posts
hugo list expired

# Validate content
make content-sanity
```

### Development

```bash
# Start dev server
make serve
# or
hugo server -D

# Build for testing
make compile

# Clean build artifacts
make clean
```

### Theme Updates

```bash
# Update theme to latest
git submodule update --remote themes/hugo-theme-stack
git add themes/hugo-theme-stack
git commit -m "chore: upgrade hugo-theme-stack"

# Check theme version
cd themes/hugo-theme-stack && git log -1 --oneline
```

## AI Agent Best Practices

### When Creating New Content

1. **Always check existing content** for similar topics and patterns
2. **Follow the established front matter structure** exactly
3. **Use proper categorization** - check existing categories before creating new ones
4. **Add relevant tags** - use existing tags when possible
5. **Run content sanity checks** before committing
6. **Include practical, tested examples** - code should be production-ready
7. **Add proper SEO metadata** - title, description, keywords, url

### When Editing Content

1. **Read the full post** before making changes
2. **Update `lastmod` field** when making substantive changes
3. **Maintain the original style** and structure
4. **Test code changes** if modifying examples
5. **Run content sanity** after editing

### Content Research

1. **Search existing posts** for similar topics to maintain consistency
2. **Check category/tag usage** to follow conventions
3. **Review recent posts** for current writing style and patterns
4. **Verify technical accuracy** - these are production guides used by real users

### Common Patterns to Follow

- **File naming:** Use kebab-case with optional date prefix
- **Code blocks:** Always specify language for syntax highlighting
- **Commands:** Show both individual commands and Makefile shortcuts
- **Multi-distro coverage:** When covering Linux tools, often include multiple distros
- **Production focus:** Include security, monitoring, and best practices
- **Complete examples:** Provide full, working configurations

## Troubleshooting

### Build Issues

**Hugo build fails:**

- Check Hugo version (must be v0.169.0 extended)
- Check Dart Sass is on PATH (`sass --version`); install with `brew install sass/sass/sass`
- Verify theme submodule is initialized
- Run `hugo --debug` for detailed error messages

**Content sanity check fails:**

- Run `hugo list future` and `hugo list expired`
- Fix date/expirydate in problematic posts
- Ensure date format is: `YYYY-MM-DDTHH:MM:SS+00:00`

**Theme issues:**

- Update submodule: `git submodule update --remote themes/hugo-theme-stack`
- Reinitialize: `git submodule update --init --recursive`

## Important Notes

☁️ **Cloudflare builds and serves the site** - no Docker, nginx, or rsync

✅ **Always run content-sanity** - CI will fail if you don't

🔒 **Never commit drafts** with `draft: false` unless ready for publication

📅 **Date formats matter** - Use ISO 8601 format with timezone

🏷️ **Tag/category consistency** - Use existing ones when possible

🔗 **URL slugs** - Should be SEO-friendly and keyword-rich

📝 **Code quality** - All examples should be tested and production-ready

## Quick Reference

### Essential Commands

```bash
hugo new post/title.md          # Create new post
hugo server -D                   # Dev server
make content-sanity              # Validate content
make hugo                        # Production build
date -u +"%Y-%m-%dT%H:%M:%S%z"  # Get timestamp
```

### File Locations

- **Posts:** `content/post/`
- **Config:** `config.yaml`
- **Theme:** `themes/hugo-theme-stack/`
- **Static assets:** `static/`
- **Validation:** `scripts/content_sanity.py`

### Important Links

- **Live Site:** <https://citizix.com>
- **Theme Docs:** <https://docs.stack.jimmycai.com>
- **Hugo Docs:** <https://gohugo.io/documentation/>

---

**Last Updated:** 2026-01-29
**Maintained by:** Eutychus Towett (Citizix Ltd)
