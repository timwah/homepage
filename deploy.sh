#!/usr/bin/env bash
# Deploy timrobles.xyz to Cloudflare Pages.
# Requires wrangler (npm install -g wrangler) and `wrangler login`
# to be done once. Edit PROJECT_NAME if your Pages project isn't named
# "timrobles-home".

set -euo pipefail

PROJECT_NAME="timrobles-home"
BRANCH="main"

cd "$(dirname "$0")"

if ! command -v wrangler >/dev/null 2>&1; then
  echo "wrangler is not installed."
  echo "  npm install -g wrangler"
  echo "  wrangler login"
  exit 1
fi

# Speed gate: a slower page doesn't ship. See check.py.
./check.py

# Build the minified copy; build.py lists the files that ship.
BUILD=$(mktemp -d)
trap 'rm -rf "$BUILD"' EXIT

VERSION=$(git rev-parse --short HEAD 2>/dev/null || date +%s)

./build.py "$BUILD"

# macOS BSD sed needs the '' arg after -i.
sed -i '' "s/__VERSION__/$VERSION/g" "$BUILD/sw.js"

echo "Deploying version: $VERSION"

wrangler pages deploy "$BUILD" \
  --project-name="$PROJECT_NAME" \
  --branch="$BRANCH"
