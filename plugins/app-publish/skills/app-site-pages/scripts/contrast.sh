#!/usr/bin/env bash
# WCAG 2 contrast of the text shades of an app's gradient against the page backgrounds of the site (light #f2f2f7 and
# white cards, dark #000 and #1c1c1e). Every pair must reach 5:1 (small text, with margin over AA's 4.5:1).
# Usage: contrast.sh <text.light[0]> <text.light[1]> <text.dark[0]> <text.dark[1]>   (the `gradient.text` shades of
# src/data/<slug>.ts, hex, e.g. '#8F5A00'). Translucent cards are approximated by their opaque backgrounds.
# Needs: python3. Exit 1 when a pair is under 5:1.
set -euo pipefail

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then G=$'\033[32m'; R=$'\033[31m'; N=$'\033[0m'; else G=; R=; N=; fi

[ $# -eq 4 ] || { printf '%sko%s   usage: contrast.sh <text.light[0]> <text.light[1]> <text.dark[0]> <text.dark[1]>\n' "$R" "$N" >&2; exit 1; }

python3 - "$G" "$R" "$N" "$@" <<'PY'
import re, sys
g, r, n, lf, lt, df, dt = sys.argv[1:]

def lum(h):
    if not re.fullmatch(r"#?[0-9a-fA-F]{6}", h):
        sys.exit(f"{r}ko{n}   not a #rrggbb colour: {h}")
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

def ratio(a, b):
    a, b = lum(a), lum(b)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)

failed = False
for mode, fgs, bgs in (("light", (lf, lt), ("#f2f2f7", "#ffffff")), ("dark", (df, dt), ("#000000", "#1c1c1e"))):
    for fg in fgs:
        for bg in bgs:
            v = ratio(fg, bg)
            good = v >= 5
            failed |= not good
            tag = f"{g}ok{n}  " if good else f"{r}ko{n}  "
            print(f"{tag} {mode:5} {fg} on {bg}: {v:.2f}:1")
sys.exit(1 if failed else 0)
PY
