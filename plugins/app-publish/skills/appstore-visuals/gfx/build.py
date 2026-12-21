#!/usr/bin/env python3
"""Visuels App Store : une description JSON (légendes, captures, gros plans) devient des pages HTML à la taille exacte.

    build.py <serie.json> [--project <racine du projet>] [--out <dossier>]

Écrit `<out>/pages/*.html` et `<out>/manifest.json`, que `render.js <out>` photographie en PNG.
Les captures et l'icône sont lues dans le projet (chemins relatifs à --project) : l'écran montré reste une
capture réelle, ce script ne fait que la placer, la rogner ou l'agrandir.
"""

from __future__ import annotations

import argparse
import json
import random
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

BASE_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{position:relative;overflow:hidden}
img{display:block}
.f,.asset{position:absolute;top:0;overflow:hidden}
.shot,.loupe,.box{position:absolute;overflow:hidden}
.box{overflow:visible;display:flex;align-items:center;justify-content:center}
.shot img{width:100%}
.safe{position:absolute;outline:6px dashed rgba(255,255,255,.6);z-index:9;pointer-events:none}
"""


def png_width(path: Path) -> int:
    """Largeur d'un PNG, lue dans son en-tête IHDR (pas de dépendance à Pillow)."""
    with path.open("rb") as handle:
        head = handle.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        sys.exit(f"not a PNG: {path}")
    return struct.unpack(">I", head[16:20])[0]


class Builder:
    def __init__(self, spec: dict, project: Path) -> None:
        self.spec = spec
        self.project = project
        self.missing: list[str] = []
        self.icon = self._uri(spec.get("icon", ""))
        self.images = {key: self._uri(rel) for key, rel in spec.get("images", {}).items()}

    def _uri(self, rel: str) -> str:
        path = (self.project / rel).resolve()
        if not rel or not path.is_file():
            self.missing.append(rel or "(icon)")
            return ""
        return path.as_uri()

    def _capture(self, key: str) -> tuple[str, int]:
        rel = self.spec["captures"].get(key)
        if rel is None:
            sys.exit(f"unknown capture key: {key}")
        path = (self.project / self.spec.get("captures_dir", "") / rel).resolve()
        if not path.is_file():
            self.missing.append(str(path))
            return "", 1
        return path.as_uri(), png_width(path)

    def item(self, it: dict) -> str:
        kind = it["type"]
        if kind == "html":
            html = it["html"].replace("{icon}", self.icon)
            for key, uri in self.images.items():
                html = html.replace("{img:" + key + "}", uri)
            if "x" not in it:
                return html
            cls = "box must-safe" if it.get("safe") else "box"
            size = f"width:{it['w']}px;height:{it['h']}px;" if "w" in it else ""
            return (
                f'<div class="{cls}" style="left:{it["x"]}px;top:{it["y"]}px;{size}{it.get("style", "")}">{html}</div>'
            )
        if kind == "wall":
            # Mur de chaînes pseudo-aléatoires (décor) : même graine, même image.
            rng = random.Random(it.get("seed", 1))
            chars = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789#$%&*+-=?@^_~"
            rows = "\n".join(
                "  ".join(
                    "".join(rng.choice(chars) for _ in range(rng.randint(12, 22))) for _ in range(it.get("cols", 12))
                )
                for _ in range(it.get("rows", 24))
            )
            rows = rows.replace("&", "&amp;")
            return f'<div class="wall" style="{it.get("style", "")}">{rows}</div>'
        uri, src_w = self._capture(it["src"])
        if kind == "shot":
            k = it["w"] / src_w
            cls = "shot device" if it.get("device", True) else "shot"
            opacity = f"opacity:{it['opacity']};" if "opacity" in it else ""
            return (
                f'<div class="{cls}" style="left:{it["x"]}px;top:{it["y"]}px;width:{it["w"]}px;{opacity}">'
                f'<img src="{uri}" style="margin-top:{-it.get("crop_top", 0) * k:.0f}px"></div>'
            )
        if kind == "loupe":
            # La zone (cx, cy, largeur cw) de la capture, en pixels de la capture, remplit la largeur w.
            k = it["w"] / it["cw"]
            return (
                f'<div class="loupe" style="left:{it["x"]}px;top:{it["y"]}px;width:{it["w"]}px;height:{it["h"]}px">'
                f'<img src="{uri}" style="width:{src_w * k:.0f}px;margin-left:{-it["cx"] * k:.0f}px;'
                f'margin-top:{-it["cy"] * k:.0f}px"></div>'
            )
        sys.exit(f"unknown item type: {kind}")

    def frame(self, fr: dict) -> str:
        head = f'<div class="k">{fr["kicker"]}</div>' if fr.get("kicker") else ""
        style = f' style="{fr["caption_style"]}"' if fr.get("caption_style") else ""
        head += f"<h1{style}>{fr['caption']}</h1>" if fr.get("caption") else ""
        head += f"<h2>{fr['sub']}</h2>" if fr.get("sub") else ""
        return head + "".join(self.item(it) for it in fr.get("items", []))


def check_sizes(spec: dict) -> list[str]:
    """Écarts entre la série décrite et les tailles publiées par Apple (`sizes.json`, daté) ; vide si tout est conforme."""
    sizes = json.loads((HERE / "sizes.json").read_text(encoding="utf-8"))
    errors = []
    series = spec.get("series")
    if series and series.get("size_check", True):
        wanted = [series["w"], series["h"]]
        accepted = [size for sizes_of in sizes["screenshots"].values() for size in sizes_of]
        if wanted not in accepted and wanted[::-1] not in accepted:
            errors.append(f"screenshots {wanted[0]} x {wanted[1]}: not a size Apple accepts (gfx/sizes.json)")
    for asset in spec.get("assets", []):
        kind = asset.get("kind")
        if kind is None:
            continue
        rule = sizes["assets"].get(kind)
        if rule is None:
            errors.append(f"{asset['id']}: unknown kind {kind!r} (gfx/sizes.json: {', '.join(sizes['assets'])})")
            continue
        low, high = rule["min"], rule["max"]
        if not (low[0] <= asset["w"] <= high[0] and asset["w"] * low[1] == asset["h"] * low[0]):
            errors.append(f"{asset['id']}: {asset['w']} x {asset['h']} is not a {kind} size ({low} to {high})")
            continue
        # La zone sûre est publiée pour la taille maximale ; elle suit l'échelle de l'image.
        scale = asset["w"] / high[0]
        safe = [round(value * scale) for value in rule["safe"]]
        if asset.get("safe") != safe:
            errors.append(f"{asset['id']}: safe area {asset.get('safe')} differs from Apple's {safe}")
    return errors


def shows_app(frame: dict) -> bool:
    """Une image compte comme « app en usage » si elle porte une capture ou un gros plan (`in_use` force la valeur)."""
    if "in_use" in frame:
        return bool(frame["in_use"])
    return any(it["type"] in ("shot", "loupe") for it in frame.get("items", []))


def font_css(fonts: list[dict]) -> str:
    root = HERE / "node_modules" / "@fontsource"
    out = []
    for font in fonts:
        for weight in font.get("weights", [400]):
            for style in font.get("styles", ["normal"]):
                path = root / font["pkg"] / "files" / f"{font['pkg']}-latin-{weight}-{style}.woff2"
                if not path.is_file():
                    sys.exit(f"font file missing: {path} (run `npm install` in {HERE})")
                out.append(
                    f"@font-face{{font-family:{font['family']};font-weight:{weight};font-style:{style};"
                    f"src:url({path.as_uri()})}}"
                )
    return "".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("spec", type=Path)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    spec = json.loads(args.spec.read_text(encoding="utf-8"))
    problems = check_sizes(spec)
    if problems:
        sys.exit("sizes:\n  " + "\n  ".join(problems))
    # Absolu : render.js ouvre les pages du manifeste en « file:// ».
    out = (args.out or args.project / "build" / "appstore-gfx" / args.spec.stem).resolve()
    pages = out / "pages"
    pages.mkdir(parents=True, exist_ok=True)

    theme = (HERE / "themes" / f"{spec['theme']}.css").read_text(encoding="utf-8")
    css = font_css(spec.get("fonts", [])) + BASE_CSS + theme
    builder = Builder(spec, args.project.resolve())
    manifest = []

    def write(name: str, width: int, height: int, body: str) -> str:
        path = pages / f"{name}.html"
        path.write_text(
            f"<!doctype html><meta charset=utf-8><style>{css}body{{width:{width}px;height:{height}px}}</style>"
            f"<body>{body}</body>",
            encoding="utf-8",
        )
        return str(path)

    series = spec.get("series")
    if series:
        w, h, frames = series["w"], series["h"], series["frames"]
        in_use = sum(shows_app(fr) for fr in frames)
        if in_use * 2 <= len(frames):
            # Guideline 2.3.3 : plus de la moitié des captures montre l'app en usage, par appareil et par langue.
            sys.exit(f"majority rule (guideline 2.3.3): {in_use} of {len(frames)} screenshots show the app in use")
        body = "".join(
            f'<section class="f" style="left:{i * w}px;width:{w}px;height:{h}px">{builder.frame(fr)}</section>'
            for i, fr in enumerate(frames)
        )
        # Les éléments « à cheval » sur plusieurs images sont posés au niveau de la page, au-dessus des images.
        body += "".join(builder.item(it) for it in series.get("spanning", []))
        manifest.append(
            {
                "id": series.get("id", "capture"),
                "html": write("serie", w * len(frames), h, body),
                "w": w * len(frames),
                "h": h,
                "in_use": in_use,
                "clips": [
                    {
                        "name": f"{series.get('id', 'capture')}-{i + 1:02d}",
                        "x": i * w,
                        "y": 0,
                        "w": w,
                        "h": h,
                    }
                    for i in range(len(frames))
                ],
            }
        )
    for asset in spec.get("assets", []):
        w, h = asset["w"], asset["h"]
        body = f'<section class="asset {asset.get("class", "")}" style="left:0;width:{w}px;height:{h}px">{builder.frame(asset)}</section>'
        entry = {
            "id": asset["id"],
            "html": write(asset["id"], w, h, body),
            "w": w,
            "h": h,
            "clips": [{"name": asset["id"], "x": 0, "y": 0, "w": w, "h": h}],
        }
        if "safe" in asset:
            entry["safe"] = asset["safe"]
        manifest.append(entry)

    if builder.missing:
        sys.exit("missing files:\n  " + "\n  ".join(builder.missing))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    summary = f"{in_use} of {len(frames)} screenshots show the app in use, " if series else ""
    print(f"ok: {summary}{len(manifest)} page(s) in {out}")


if __name__ == "__main__":
    main()
