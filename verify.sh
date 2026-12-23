#!/usr/bin/env bash
# Is https://timrobles.xyz serving the latest pushed main?
#
#   ./verify.sh          compare once
#   ./verify.sh --wait   keep trying for a minute; deploy.sh uses this
#
# Builds origin/main and compares every published file with the live one, byte
# for byte, so a stale cached file is caught as well as a missing deploy.
# Exits non-zero and names the files that differ.

set -euo pipefail
cd "$(dirname "$0")"

SITE="https://timrobles.xyz"
WAIT=0
case "${1:-}" in
  "") ;;
  --wait) WAIT=60 ;;
  *) sed -n '2,9s/^# \{0,1\}//p' "$0"; exit 2 ;;
esac

TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/src" "$TMP/want" "$TMP/live"

git fetch -q origin main
LATEST=$(git rev-parse --short origin/main)
git archive origin/main | tar -x -C "$TMP/src"
"$TMP/src/build.py" "$TMP/want"
rm "$TMP/want/_headers" # settings for Cloudflare, not a page it serves
cp "$TMP/want/sw.js" "$TMP/sw.template"

compare() {
  WRONG=()
  curl -fsS --compressed --max-time 15 "$SITE/sw.js" -o "$TMP/live/sw.js" || { WRONG=("sw.js (no answer)"); return; }
  # The commit the live copy was deployed from. A later commit that changes
  # nothing that ships still counts as current.
  LIVE=$(grep -oE '"[0-9a-f]{7,40}"' "$TMP/live/sw.js" | head -1 | tr -d '"' || true)
  sed "s/__VERSION__/$LIVE/g" "$TMP/sw.template" > "$TMP/want/sw.js"
  if [ "$WAIT" -gt 0 ] && [ "$LIVE" != "$LATEST" ]; then WRONG+=("commit ${LIVE:-unknown}"); fi
  local file url
  while read -r file; do
    url="$SITE/${file#index.html}"
    curl -fsS --compressed --max-time 15 "$url" -o "$TMP/live/file" 2>/dev/null &&
      cmp -s "$TMP/live/file" "$TMP/want/$file" || WRONG+=("$file")
  done < <(cd "$TMP/want" && find . -type f | sed 's|^\./||' | sort)
}

SECONDS=0
while compare; [ ${#WRONG[@]} -gt 0 ] && [ "$SECONDS" -lt "$WAIT" ]; do sleep 5; done

if [ ${#WRONG[@]} -gt 0 ]; then
  echo "NOT CURRENT: $SITE doesn't match main ($LATEST). Different:"
  printf '  %s\n' "${WRONG[@]}"
  exit 1
fi
echo "Current: $SITE matches main ($LATEST), deployed from $LIVE. $(find "$TMP/want" -type f | wc -l | tr -d ' ') files checked."
