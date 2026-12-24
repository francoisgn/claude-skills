#!/usr/bin/env python3
"""Ce qui est en ligne dans App Store Connect face à fiche.json, avant tout envoi de textes. Lecture seule.

    fiche-diff.py <app> --fiche <fiche.json> [--base <dernière fiche envoyée>] [--save-live <fichier.json>]

L'opérateur peut avoir corrigé un texte à la main dans App Store Connect : un envoi l'effacerait sans bruit.
Avec --base, tout champ en ligne différent de la dernière fiche envoyée est une retouche manuelle : code 3, à
reprendre dans fiche.json ou à trancher avec l'opérateur. Sans --base, les différences sont seulement affichées.

Plusieurs locales : --fiche et --base prennent aussi un dossier ou un motif « fiche.<locale>.json », --locale n'en garde
qu'une. La garde est par locale ; un texte en ligne dont la locale manque à --base compte comme une retouche. Une locale
absente d'App Store Connect est signalée, jamais créée ici. --verify, après un envoi : code 1 si un texte n'est pas arrivé.
"""

from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc
import fiches

INFO = ("name", "subtitle", "privacyPolicyUrl")
VERSION = ("description", "keywords", "promotionalText", "whatsNew", "supportUrl", "marketingUrl")


def flat(fiche: dict) -> dict[str, str]:
    out = {k: (fiche.get("appInfoLocalization") or {}).get(k) or "" for k in INFO}
    out |= {k: (fiche.get("appStoreVersionLocalization") or {}).get(k) or "" for k in VERSION}
    return {k: v.strip() for k, v in out.items()}


def manual_edits(live: dict[str, str], base: dict[str, str]) -> list[str]:
    """Champs remplis en ligne et différents de la dernière fiche envoyée."""
    return [k for k, v in live.items() if v and v != base.get(k, "")]


def read_live(client: asc.Asc, app: str) -> dict:
    """Textes en ligne par locale ; `info` et `version` : locales présentes (version None : aucune modifiable) ;
    `first` : première version de l'app (Apple y refuse « Nouveautés »)."""
    infos = client.get_all(f"/v1/apps/{app}/appInfos")
    info = next((i for i in infos if i["attributes"].get("state") != "READY_FOR_DISTRIBUTION"), None) or infos[0]
    versions = client.get_all(f"/v1/apps/{app}/appStoreVersions", {"filter[platform]": "IOS", "limit": 50})
    version = next((v for v in versions if asc.version_state(v) in asc.EDITABLE), None)
    out: dict = {"texts": {}, "info": set(), "version": set() if version else None, "first": len(versions) == 1}
    paths = [("info", INFO, f"/v1/appInfos/{info['id']}/appInfoLocalizations")]
    if version:
        paths.append(("version", VERSION, f"/v1/appStoreVersions/{version['id']}/appStoreVersionLocalizations"))
    for part, keys, path in paths:
        for loc in client.get_all(path):
            a = loc["attributes"]
            out[part].add(a.get("locale"))
            texts = out["texts"].setdefault(a.get("locale"), dict.fromkeys(INFO + VERSION, ""))
            texts |= {k: (a.get(k) or "").strip() for k in keys}
    return out


def compare(want: dict[str, str], live: dict[str, str], prefix: str) -> None:
    changed = [k for k in live if want[k] and want[k] != live[k]]
    for k in changed:
        asc.info(f"{prefix}{k}: {'empty, would be filled' if not live[k] else 'would change'}")
        if live[k]:
            for line in difflib.unified_diff(
                live[k].splitlines(), want[k].splitlines(), "live", "fiche", lineterm="", n=0
            ):
                print("     " + line)
    if not changed:
        asc.ok(f"{prefix}the live listing already matches the fiche")


def verify(want: dict[str, str], live: dict[str, str], first: bool, prefix: str) -> bool:
    left = [k for k in live if want[k] and want[k] != live[k] and not (first and k == "whatsNew")]
    if left:
        asc.ko(
            f"{prefix}sent but not online: {left}; if the language is missing in App Information, "
            "the operator adds it there, then send again"
        )
    else:
        asc.ok(f"{prefix}every text sent is online")
    return not left


def main() -> int:
    p = argparse.ArgumentParser(description="Compare the live listing texts with the fiche (read-only).")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--fiche", type=Path, required=True, help="fiche.json, folder, or 'fiche.<locale>.json' (quoted)")
    p.add_argument("--base", type=Path, help="last fiche(s) sent, same forms (e.g. from git): detects manual edits")
    p.add_argument("--save-live", type=Path, help="keep a copy of the live texts before they are replaced")
    p.add_argument("--verify", action="store_true", help="after a send: fail when a text of the fiche is not online")
    fiches.add_locale_option(p)
    args = p.parse_args()
    several = fiches.is_set(args.fiche)
    found = fiches.load(args.fiche, args.locale)
    base = None
    if args.base:
        base = fiches.load(args.base)
        if not several and not fiches.is_set(args.base):
            base = dict.fromkeys(found, next(iter(base.values())))  # un fichier face à un fichier
    cfg, token = asc.load_app(args.app), asc.token_from_env()
    try:
        client = asc.Asc(token, dry_run=True)
        online = read_live(client, asc.app_id(client, cfg["bundle_id"]))
    finally:
        token.close()
    blank = dict.fromkeys(INFO + VERSION, "")
    live = {loc: online["texts"].get(loc, blank) for loc in found}
    if args.save_live:
        saved = live if several else next(iter(live.values()))
        args.save_live.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    edited, missing = False, False
    for loc, fiche in found.items():
        prefix, want = f"{loc}: " if several else "", flat(fiche)
        if args.verify:
            missing = not verify(want, live[loc], online["first"], prefix) or missing
            continue
        if loc not in online["texts"]:
            asc.info(f"{loc}: not in App Store Connect yet, created only by a send (apply:true)")
        compare(want, live[loc], prefix)
        if base is not None:
            edits = manual_edits(live[loc], flat(base.get(loc, {})))
            if edits:
                edited = True
                asc.ko(
                    f"{prefix}edited by hand in App Store Connect since the last send: {edits}; "
                    "ask the operator before sending"
                )
            else:
                asc.ok(f"{prefix}no manual edit since the last send")
    if several and not args.locale and not args.verify:
        for loc in sorted(set(online["texts"]) - set(found)):
            asc.warn(f"{loc}: in App Store Connect without a fiche, left untouched")
    return 3 if edited else 1 if missing else 0


if __name__ == "__main__":
    asc.run_main(main)
