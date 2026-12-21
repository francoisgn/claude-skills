#!/usr/bin/env python3
"""Planches de référence : les captures App Store d'apps existantes, dans leur ordre d'affichage.

    benchmark.py "Flighty" "Things 3" [--country fr] [--out <dossier>] [--ipad]

Pour chaque app : recherche dans l'API iTunes, téléchargement des captures (vignettes servies par Apple) et une
page `<app>.html` qui les montre côte à côte. `index.json` garde ce qui a été trouvé. Bibliothèque standard seule.

Réseau : `itunes.apple.com` et `is1-ssl.mzstatic.com` à `is5-ssl.mzstatic.com`. Apple répond 403 quand les appels
se suivent de trop près : une pause entre deux apps, et une app refusée se relance seule plus tard.
Images de tiers : référence privée, jamais publiées ni réutilisées.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SEARCH = "https://itunes.apple.com/search"


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "app"


def search_url(term: str, country: str) -> str:
    return SEARCH + "?" + urllib.parse.urlencode({"term": term, "entity": "software", "country": country, "limit": 1})


def sheet(app: dict, files: list[str]) -> str:
    """Page de la planche : titre, éditeur, puis les captures dans l'ordre de la fiche."""
    images = "".join(f'<img src="{html.escape(name)}" alt="">' for name in files)
    title = html.escape(f"{app['trackName']} · {app.get('sellerName', '')} · {len(files)} captures")
    return (
        "<!doctype html><meta charset=utf-8>"
        "<style>body{margin:16px;font:14px system-ui}div{display:flex;gap:8px;overflow-x:auto}"
        "img{height:480px;border-radius:10px}</style>"
        f"<p>{title}</p><div>{images}</div>"
    )


def collect(term: str, country: str, out: Path, ipad: bool, get=fetch) -> dict | None:
    """Télécharge les captures d'une app ; rend sa fiche d'index, ou None si l'app n'est pas trouvée."""
    results = json.loads(get(search_url(term, country)))["results"]
    if not results:
        return None
    app = results[0]
    name = slug(app["trackName"])
    urls = app.get("ipadScreenshotUrls" if ipad else "screenshotUrls") or []
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    for number, url in enumerate(urls, start=1):
        extension = Path(urllib.parse.urlparse(url).path).suffix or ".jpg"
        target = folder / f"{number:02d}{extension}"
        target.write_bytes(get(url))
        files.append(f"{name}/{target.name}")
    (out / f"{name}.html").write_text(sheet(app, files), encoding="utf-8")
    return {
        "term": term,
        "name": app["trackName"],
        "id": app["trackId"],
        "seller": app.get("sellerName"),
        "genre": app.get("primaryGenreName"),
        "country": country,
        "device": "ipad" if ipad else "iphone",
        "screenshots": len(files),
        "sheet": f"{name}.html",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("apps", nargs="+", help="app names as typed in the App Store search")
    parser.add_argument("--country", default="fr")
    parser.add_argument("--out", type=Path, default=Path("build/appstore-benchmark"))
    parser.add_argument("--ipad", action="store_true", help="iPad screenshots instead of iPhone")
    parser.add_argument("--pause", type=float, default=2.0, help="seconds between two apps")
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    index, failed = [], []
    for position, term in enumerate(args.apps):
        if position:
            time.sleep(args.pause)
        try:
            entry = collect(term, args.country, args.out, args.ipad)
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as error:
            print(f"ko   {term}: {error}", file=sys.stderr)
            failed.append(term)
            continue
        if entry is None:
            print(f"ko   {term}: not found on the {args.country} store", file=sys.stderr)
            failed.append(term)
            continue
        index.append(entry)
        print(f"ok   {entry['name']}: {entry['screenshots']} screenshots → {args.out / entry['sheet']}")
    (args.out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    if failed:
        sys.exit(f"{len(failed)} app(s) not fetched: {', '.join(failed)}")


if __name__ == "__main__":
    main()
