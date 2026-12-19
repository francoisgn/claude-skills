#!/usr/bin/env python3
"""Pages de l'app sur francois-g.com : vérifie qu'elles répondent 200 et, au besoin, les reporte dans la fiche.

    site-pages.py <app>                         # les 3 URL (bloc `site` de la config) et leur code HTTP
    site-pages.py <app> --fiche <fiche.json>    # + compare les URL de la fiche aux pages attendues
    site-pages.py <app> --fiche <f> --fill      # + remplit les champs vides avec les URL en ligne (200)
    site-pages.py <app> --fiche <f> --fill --force   # + remplace aussi une URL qui pointe ailleurs

Les pages sont en français : une fiche d'une autre locale n'est remplie qu'avec --force. Code 1 si une page ne répond
pas 200 ou si une URL de la fiche (marketingUrl compris, facultatif pour Apple) ne pointe pas sa page. Lit seulement le
site public ; aucune requête à App Store Connect, aucun secret. Pages absentes : skill `app-site-pages`. Sortie en anglais.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apppages
import asc


def main() -> int:
    p = argparse.ArgumentParser(description="Check the app's pages on the site, optionally fill fiche.json.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--fiche", type=Path, help="fiche.json to compare (and fill with --fill)")
    p.add_argument("--fill", action="store_true", help="fill empty fiche URLs with the pages that answer 200")
    p.add_argument("--force", action="store_true", help="with --fill: also replace URLs that point elsewhere")
    args = p.parse_args()
    if args.fill and not args.fiche:
        raise asc.Fail("--fill needs --fiche")
    cfg = asc.load_app(args.app)
    try:
        checked = apppages.check(cfg)
    except apppages.NoSite as e:
        raise asc.Fail(f"{e}; build the pages with /app-publish:app-site-pages") from e

    offline = []
    for attr, c in checked.items():
        if c["status"] == 200:
            asc.ok(f"{attr}: {c['url']}")
        else:
            offline.append(attr)
            asc.warn(f"{attr}: {c['url']} answers {c['status'] or 'nothing'}")
    if offline:
        asc.warn("pages missing or not deployed: build them with /app-publish:app-site-pages")

    bad = []
    if args.fiche:
        try:
            fiche = json.loads(args.fiche.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            raise asc.Fail(f"{args.fiche}: cannot read the fiche ({e})") from e
        if not isinstance(fiche, dict):
            raise asc.Fail(f"{args.fiche}: not a fiche object")
        if args.fill and not apppages.same_language(fiche.get("locale")) and not args.force:
            raise asc.Fail(f"{args.fiche.name}: locale {fiche.get('locale')!r}, the pages are in French (--force)")
        if args.fill:
            fiche, changed, kept = apppages.fill(fiche, checked, force=args.force)
            for k in kept:
                asc.warn(k)
            if changed:
                tmp = args.fiche.with_suffix(args.fiche.suffix + ".tmp")
                tmp.write_text(json.dumps(fiche, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                tmp.replace(args.fiche)  # atomique : la fiche n'est jamais à moitié écrite
                for c in changed:
                    asc.ok(f"{args.fiche.name}: {c}")
            else:
                asc.info(f"{args.fiche.name}: nothing to write")
        bad = apppages.mismatches(fiche, checked)
        for b in bad:
            asc.warn(b)
    return 1 if offline or bad else 0


if __name__ == "__main__":
    asc.run_main(main)
