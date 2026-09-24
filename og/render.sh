#!/usr/bin/env bash
# Renders og.png (1200×630) and apple-touch-icon.png (180×180) from
# the HTML sources in this dir via headless Chrome. The OG card reuses
# script.js with reduced motion forced, so the torus is the exact
# static base frame the live site draws.
set -euo pipefail
cd "$(dirname "$0")/.."

CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
PORT=8799

python3 -m http.server "$PORT" >/dev/null 2>&1 &
SERVER=$!
trap 'kill $SERVER' EXIT
sleep 1

shoot() { # url out w h
  "$CHROME" --headless=new --disable-gpu=false --use-angle=swiftshader \
    --force-prefers-reduced-motion --hide-scrollbars --force-device-scale-factor=1 \
    --virtual-time-budget=3000 --window-size="$3,$4" \
    --screenshot="$PWD/$2" "http://localhost:$PORT/$1" 2>/dev/null
}

shoot og/og-image.html og.png 1200 630
shoot og/apple-touch-icon.html apple-touch-icon.png 180 180
ls -l og.png apple-touch-icon.png
