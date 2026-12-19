#!/usr/bin/env bash
# Builds the Excalidraw export tools that render.py needs (house style D4): excalidraw.bundle.js and fonts/.
# Not committed anywhere: build once per machine, e.g. into ~/.cache/excalidraw-tools.
# Usage: diagram-tools.sh DIR    (needs node and npm; network for the npm packages)
set -euo pipefail

dir=${1:?usage: diagram-tools.sh DIR}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

cd "$work"
npm init -y >/dev/null
# Same pinned recipe as repo-bootstrap's docs/assets/src/README.md
npm install --silent --no-fund --no-audit --save-exact \
  @excalidraw/excalidraw@0.18.0 react@18.3.1 react-dom@18.3.1 esbuild@0.25.12 >/dev/null
printf '%s\n' 'export { exportToSvg } from "@excalidraw/excalidraw";' >entry.js
mkdir -p "$dir/fonts"
npx --no-install esbuild entry.js --bundle --minify --format=iife --global-name=ExcalidrawLib \
  --define:process.env.NODE_ENV='"production"' --define:import.meta.env='{}' \
  --define:import.meta.url='"http://localhost/"' --loader:.css=empty --log-level=warning \
  --outfile="$dir/excalidraw.bundle.js"
cp -R node_modules/@excalidraw/excalidraw/dist/prod/fonts/Excalifont "$dir/fonts/"
echo "ok: $dir (excalidraw.bundle.js, fonts/). Render: EXCALIDRAW_TOOLS=$dir python3 docs/diagrams/render.py docs/diagrams NAME NAME-dark"
