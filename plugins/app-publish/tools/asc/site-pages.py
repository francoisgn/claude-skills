#!/usr/bin/env python3
"""Pages de l'app sur francois-g.com : vérifie qu'elles répondent 200 et, au besoin, les reporte dans la fiche.

    site-pages.py <app>                         # les 3 URL (bloc `site` de la config) et leur code HTTP
    site-pages.py <app> --fiche <fiche.json>    # + compare les URL de la fiche aux pages attendues
    site-pages.py <app> --fiche <f> --fill      # + remplit les champs vides avec les URL en ligne (200)
    site-pages.py <app> --fiche <f> --fill --force   # + remplace aussi une URL qui pointe ailleurs

Site en plusieurs langues (`site.languages`) : toutes les langues sont vérifiées, ou celle de --locale ; --fiche prend
aussi un dossier ou un motif « fiche.<locale>.json », chaque fiche reçoit les pages de sa langue. Une fiche dont le site
n'a pas la langue est comparée aux pages par défaut et n'est remplie qu'avec --force. Code 1 si une page ne répond pas
200 ou si une URL de la fiche (marketingUrl compris, facultatif pour Apple) ne pointe pas sa page. Lit seulement le site
public ; aucune requête à App Store Connect, aucun secret. Pages absentes : skill `app-site-pages`. Sortie en anglais.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apppages
import asc
import fiches


def main() -> int:
    p = argparse.ArgumentParser(description="Check the app's pages on the site, optionally fill the fiche.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--fiche", type=Path, help="fiche.json, folder, or 'fiche.<locale>.json' to compare (and fill)")
    p.add_argument("--fill", action="store_true", help="fill empty fiche URLs with the pages that answer 200")
    p.add_argument("--force", action="store_true", help="with --fill: also replace URLs that point elsewhere")
    fiches.add_locale_option(p)
    args = p.parse_args()
    if args.fill and not args.fiche:
        raise asc.Fail("--fill needs --fiche")
    if args.locale:
        fiches.known(args.locale)
    cfg = asc.load_app(args.app)
    try:
        langs, default = apppages.languages(cfg), apppages.default_language(cfg)
        wanted = [apppages.language_of(cfg, args.locale) or default] if args.locale else list(langs)
        checked = {lang: apppages.check(cfg, language=lang) for lang in wanted}
    except apppages.NoSite as e:
        raise asc.Fail(f"{e}; build the pages with /app-publish:app-site-pages") from e

    offline = False
    for lang, pages in checked.items():
        prefix = f"{lang} " if len(langs) > 1 else ""
        for attr, c in pages.items():
            if c["status"] == 200:
                asc.ok(f"{prefix}{attr}: {c['url']}")
            else:
                offline = True
                asc.warn(f"{prefix}{attr}: {c['url']} answers {c['status'] or 'nothing'}")
    if offline:
        asc.warn("pages missing or not deployed: build them with /app-publish:app-site-pages")

    bad = False
    found = fiches.files(args.fiche, args.locale) if args.fiche else {}
    several = bool(args.fiche) and fiches.is_set(args.fiche)
    alien = [loc for loc in found if apppages.language_of(cfg, loc) is None]
    if args.fill and alien and not args.force:  # avant la première écriture
        raise asc.Fail(f"no page in the language of {', '.join(alien)}, the site has: {', '.join(langs)} (--force)")
    for loc, (path, fiche) in found.items():
        pages = checked[apppages.language_of(cfg, loc) or default]
        if args.fill:
            fiche, changed, kept = apppages.fill(fiche, pages, force=args.force)
            for k in kept:
                asc.warn(f"{path.name}: {k}" if several else k)
            if changed:
                tmp = path.with_suffix(path.suffix + ".tmp")
                tmp.write_text(json.dumps(fiche, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                tmp.replace(path)  # atomique : la fiche n'est jamais à moitié écrite
                for c in changed:
                    asc.ok(f"{path.name}: {c}")
            else:
                asc.info(f"{path.name}: nothing to write")
        for b in apppages.mismatches(fiche, pages):
            bad = True
            asc.warn(f"{path.name}: {b}" if several else b)
    return 1 if offline or bad else 0


if __name__ == "__main__":
    asc.run_main(main)
