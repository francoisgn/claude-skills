#!/usr/bin/env bash
# Renders an Icon Composer document (.icon) to the site's app icon: 256 px, 8-bit RGBA PNG, Default and Dark
# renditions (platform iOS, full-bleed square, as Crédit Immo and HFR β). The Dark file is kept only when it differs
# from the Default one (an icon with the same fill for both appearances renders twice the same image).
# Usage: render-icon.sh <document.icon> <public/apps/<slug>>   →  <slug>.png [+ <slug>-dark.png]
# Needs: macOS with Xcode (Icon Composer's ictool), node with the site's node_modules (sharp), run from the site's root (francoisgn/francois-g.com).
set -euo pipefail

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then G=$'\033[32m'; Y=$'\033[33m'; R=$'\033[31m'; N=$'\033[0m'; else G=; Y=; R=; N=; fi
ok()   { printf '%sok%s   %s\n' "$G" "$N" "$1"; }
warn() { printf '%swarn%s %s\n' "$Y" "$N" "$1"; }
ko()   { printf '%sko%s   %s\n' "$R" "$N" "$1" >&2; exit 1; }
# Spinner on a TTY while a background command runs; plain wait otherwise.
spin() {
  local pid=$1 msg=$2 i=0 frames="|/-\\"
  if [ -t 1 ]; then
    while kill -0 "$pid" 2>/dev/null; do printf '\r%s %s' "${frames:i++%4:1}" "$msg"; sleep 0.1; done
    printf '\r\033[K'
  fi
  wait "$pid"
}

[ $# -eq 2 ] || ko "usage: render-icon.sh <document.icon> <public/apps/<slug>>"
doc=$1 out=$2
[ -d "$doc" ] || ko "$doc is not an Icon Composer document (a .icon folder)"
[ -d node_modules/sharp ] || ko "run from the site's root after npm ci (needs node_modules/sharp)"

ictool=${ICTOOL:-}
if [ -z "$ictool" ]; then
  for app in /Applications/Xcode*.app; do
    candidate="$app/Contents/Applications/Icon Composer.app/Contents/Executables/ictool"
    if [ -x "$candidate" ]; then ictool=$candidate; break; fi
  done
fi
[ -n "$ictool" ] && [ -x "$ictool" ] || ko "ictool not found: install Xcode, or set ICTOOL=/path/to/ictool"

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

for rendition in Default Dark; do
  "$ictool" "$doc" --export-image --output-file "$tmp/$rendition.png" --platform iOS --rendition "$rendition" \
    --width 128 --height 128 --scale 2 >"$tmp/ictool.log" 2>&1 &
  spin $! "ictool: $rendition rendition" || ko "ictool failed on the $rendition rendition: $(tail -n 3 "$tmp/ictool.log")"
  [ -s "$tmp/$rendition.png" ] || ko "ictool wrote no $rendition rendition"
done

# ictool writes 16-bit PNGs (3× the size): sharp re-encodes them as 8-bit RGBA.
to8bit() { node -e "require('sharp')(process.argv[1]).png({ compressionLevel: 9 }).toFile(process.argv[2]).then(() => {}, (e) => { console.error(e.message); process.exit(1); })" "$1" "$2"; }
mkdir -p "$(dirname "$out")"
to8bit "$tmp/Default.png" "$out.png"
ok "$out.png (256 px, Default)"

if cmp -s "$tmp/Default.png" "$tmp/Dark.png"; then
  if [ -e "$out-dark.png" ]; then rm -f "$out-dark.png"; warn "removed the previous $out-dark.png"; fi
  warn "Dark rendition identical to Default: no $out-dark.png, leave icon.srcDark unset"
else
  to8bit "$tmp/Dark.png" "$out-dark.png"
  ok "$out-dark.png (256 px, Dark): set icon.srcDark"
fi
