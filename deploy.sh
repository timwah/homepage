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

# Only what's on GitHub's main ships, so production can always be traced to a
# pushed commit.
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "Not deploying: there are uncommitted changes. Commit and push them first."
  exit 1
fi
git fetch -q origin main
if [ "$(git rev-parse HEAD)" != "$(git rev-parse origin/main)" ]; then
  echo "Not deploying: this commit isn't the latest on GitHub's main. Push (or pull) first."
  exit 1
fi

# Speed gate: a slower page doesn't ship. See check.py.
./check.py

# Build the minified copy; build.py lists the files that ship.
BUILD=$(mktemp -d)
trap 'rm -rf "$BUILD"' EXIT

VERSION=$(git rev-parse --short HEAD)

./build.py "$BUILD"

# macOS BSD sed needs the '' arg after -i.
sed -i '' "s/__VERSION__/$VERSION/g" "$BUILD/sw.js"

echo "Deploying version: $VERSION"

wrangler pages deploy "$BUILD" \
  --project-name="$PROJECT_NAME" \
  --branch="$BRANCH"

# Prove the live site is this build, not an older or mixed copy.
./verify.sh --wait
