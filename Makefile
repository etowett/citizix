clean:
	@echo "Cleaning public"
	@rm -rf public
	@echo "Done cleaning!"

# Point git at the tracked hooks in .githooks/ (git never tracks .git/hooks).
# Run once per clone. Currently: pre-push (runs `make check`) and commit-msg
# (strips AI attribution trailers).
hooks:
	@git config core.hooksPath .githooks
	@chmod +x .githooks/* .claude/hooks/*
	@echo "git hooks enabled from .githooks/"

# Same check as CI: fail if there are future or expired pages (drafts are ok).
content-sanity:
	@uv run --project scripts scripts/content_sanity.py

# Same check as CI: fail on dangling internal links in the built site. External
# URLs are excluded so this stays offline and fast. Reads public/, so it needs a
# build first — use `make check`, which sequences them.
#
# --include-fragments=anchor-only also resolves the #fragment on a link, not just
# the page it points at. Without it lychee reports a link to a heading that does
# not exist as OK, which is how the hand-written table of contents in the
# SaltStack GitOps post pointed at #security-hardening for months. anchor-only
# rather than full: text fragments (#:~:text=) are a browser feature, not
# something the archive uses.
#
# --index-files index.html resolves a link to a directory (/some-post/#section) to
# its index.html, so fragments on links between posts are checked too. Without it
# lychee reports every such fragment as missing, even when the heading exists.
link-check:
	@command -v lychee >/dev/null 2>&1 || { \
		echo "lychee not installed. Install it with: brew install lychee"; \
		exit 1; \
	}
	@test -d public || { echo "public/ not found — run 'make hugo' first (or use 'make check')"; exit 1; }
	@echo "Checking internal links in public/"
	@uv run --locked --project scripts scripts/check_archive_redirects.py
	@lychee --no-progress --include-fragments=anchor-only --index-files index.html --remap '^https?://(www\.)?citizix\.com/(.*) file://$(CURDIR)/public/$$2' --exclude "(?i)^https?://" --root-dir public 'public/**/*.html'

# Outbound links. Deliberately NOT part of `make check`: it takes ~80s, hits the
# network, and fails for reasons that have nothing to do with the change under
# review (a vendor's docs site going down, rate limiting). A weekly workflow runs
# this and opens an issue; run it by hand before a big content push.
# Exclusions and tuning live in .lychee.external.toml.
link-check-external:
	@command -v lychee >/dev/null 2>&1 || { \
		echo "lychee not installed. Install it with: brew install lychee"; \
		exit 1; \
	}
	@test -d public || { echo "public/ not found — run 'make hugo' first"; exit 1; }
	@echo "Checking external links in public/ (slow, hits the network)"
	@lychee --no-progress --config .lychee.external.toml --root-dir public 'public/**/*.html'

# Everything CI enforces, in CI's order. Run this before pushing content.
check: test content-lint-changed hugo content-sanity
	@$(MAKE) link-check
	@echo "All checks passed."

# Monthly GA4 + Search Console KPI table (markdown) for the roadmap issue. MONTH=YYYY-MM, INDEX=1 adds index coverage.
ga-report:
	@MONTH="$(MONTH)" INDEX="$(INDEX)" uv run --project scripts scripts/ga_report.py

# Ping IndexNow (Bing etc.) with URLs changed recently. Run after a deploy. DAYS=N, ALL=1.
indexnow: hugo
	@DAYS="$(DAYS)" ALL="$(ALL)" DRY_RUN="$(DRY_RUN)" uv run --project scripts scripts/indexnow.py

# Cloudflare Pages: recent deployments + build log (docs/cloudflare.md). DEPLOY=<short id>, LINES=N.
LINES ?= 60
CF_DEPLOYMENTS := https://api.cloudflare.com/client/v4/accounts/0481154e58ae5e95e603b05b0e60c8d1/pages/projects/citizix/deployments
cf-logs:
	@tok="$${CLOUDFLARE_API_TOKEN:-$$(security find-generic-password -s cloudflare-api-token -w)}" || { echo "No token: see docs/cloudflare.md" >&2; exit 1; }; \
	list=$$(printf "Authorization: Bearer %s\n" "$$tok" | curl -fsS -H @- "$(CF_DEPLOYMENTS)?per_page=5") || exit 1; \
	printf "%s" "$$list" | jq -r '.result[] | [.short_id, .created_on[0:16], (.deployment_trigger.metadata.commit_hash // "-")[0:7], .environment, "\(.latest_stage.name)/\(.latest_stage.status)"] | @tsv'; \
	id=$$(printf "%s" "$$list" | jq -r --arg d "$(DEPLOY)" '[.result[] | select(.id | startswith($$d))][0].id'); \
	[ -n "$$id" ] && [ "$$id" != null ] || { echo "Deployment $(DEPLOY) not in the last 5" >&2; exit 1; }; \
	echo "--- build log $$id"; \
	log=$$(printf "Authorization: Bearer %s\n" "$$tok" | curl -fsS -H @- "$(CF_DEPLOYMENTS)/$$id/history/logs") || exit 1; \
	printf "%s" "$$log" | jq -r '.result.data[].line' | tail -n $(LINES)

# Rank existing posts by how badly they need a refresh (pairs with refresh-post skill).
refresh-triage:
	@uv run --project scripts scripts/refresh_triage.py $(if $(filter 1,$(ANALYTICS)),--analytics)

# Regenerate the branded Open Graph share image (requires Pillow, provided by uv).
og-image:
	@uv run --project scripts scripts/generate_og_image.py

serve:
	@hugo server -D

# Production build, same script Cloudflare runs as its build command.
hugo:
	@./build.sh


.PHONY: clean hooks content-sanity link-check link-check-external check ga-report indexnow cf-logs refresh-triage og-image serve hugo test doctor content-lint content-lint-changed

BASE ?= $(shell git merge-base HEAD origin/main 2>/dev/null || echo HEAD)

test:
	@uv run --locked --project scripts python -m unittest discover -s scripts/tests

content-lint:
	@uv run --locked --project scripts scripts/content_lint.py

content-lint-changed:
	@uv run --locked --project scripts scripts/content_lint.py --base "$(BASE)"

doctor:
	@hugo version
	@for tool in git uv sass lychee; do "$$tool" --version || exit 1; done
	@test -f themes/hugo-theme-stack/theme.toml || { echo 'Initialize the theme submodule'; exit 1; }
	@git config --get core.hooksPath || echo 'Run make hooks to enable local checks'
