#!/usr/bin/env bash
# Renders the README visuals with headless Chrome:
#   docs/assets/header.svg          -> docs/assets/header.png          (2560 x 720, transparent corners)
#   docs/assets/social-preview.html -> docs/assets/social-preview.png  (1280 x 640)
# No network needed: the font (JetBrains Mono) is embedded in both sources.
# Usage: docs/assets/src/render-visuals.sh        (CHROME=/path/to/chrome for another browser)
set -euo pipefail

CHROME=${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}
assets=$(cd "$(dirname "$0")/.." && pwd)

if [ ! -x "$CHROME" ] && ! command -v "$CHROME" >/dev/null 2>&1; then
  echo "ko: Chrome not found: $CHROME (set CHROME=...)" >&2
  exit 1
fi

# Throwaway profile: the user's Chrome profile is left alone.
profile=$(mktemp -d "${TMPDIR:-/tmp}/render-visuals.XXXXXX")
trap 'rm -rf "$profile"' EXIT

NOSANDBOX=""; [ "$(id -u)" = 0 ] && NOSANDBOX=--no-sandbox  # root in a container
shot() { # shot <source> <png> <width> <height> <scale> [extra flag]
  # The old image goes first: a Chrome that exits 0 without writing must not pass on the committed PNG.
  rm -f "$assets/$2"
  # file:// URL: a checkout path with `%`, `#`, `?` or a space would otherwise cut or change it
  url="file://$(printf '%s' "$assets/$1" | sed 's/%/%25/g; s/#/%23/g; s/?/%3F/g; s/ /%20/g')"
  rc=0
  "$CHROME" ${NOSANDBOX:+"$NOSANDBOX"} --headless --disable-gpu --hide-scrollbars --user-data-dir="$profile" \
    --force-device-scale-factor="$5" --window-size="$3,$4" --virtual-time-budget=5000 ${6:+"$6"} \
    --screenshot="$assets/$2" "$url" >"$profile/chrome.log" 2>&1 || rc=$?
  if [ ! -s "$assets/$2" ]; then
    echo "ko: $2 not rendered (Chrome exit $rc)" >&2
    tail -n 5 "$profile/chrome.log" >&2
    exit 1
  fi
  echo "ok: $2"
}

shot header.svg header.png 1280 360 2 --default-background-color=00000000
shot social-preview.html social-preview.png 1280 640 1
