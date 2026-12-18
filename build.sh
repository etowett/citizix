#!/usr/bin/env bash
# Production build. Cloudflare runs this as the build command, CI runs it via
# `make hugo`, so all three build the site the same way. HUGO_VERSION is set in
# the Cloudflare dashboard and as hugo-version in .github/workflows/*.yml.
#
# The theme stylesheet is compiled with Dart Sass (layouts/_partials/head/style.html),
# which neither the Cloudflare build image nor ubuntu-latest ships, so fetch it
# on Linux when it is missing. Locally: brew install sass/sass/sass
set -euo pipefail

DART_SASS_VERSION=1.107.1

if ! command -v sass >/dev/null 2>&1; then
  if [ "$(uname -s)" != Linux ]; then
    echo "Dart Sass not found. Install it with: brew install sass/sass/sass" >&2
    exit 1
  fi
  curl -fsSL "https://github.com/sass/dart-sass/releases/download/${DART_SASS_VERSION}/dart-sass-${DART_SASS_VERSION}-linux-x64.tar.gz" | tar -xz -C "$HOME"
  export PATH="$HOME/dart-sass:$PATH"
fi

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
