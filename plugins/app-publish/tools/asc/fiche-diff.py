#!/usr/bin/env python3
"""Ce qui est en ligne dans App Store Connect face à fiche.json, avant tout envoi de textes. Lecture seule.

    fiche-diff.py <app> --fiche <fiche.json> [--base <dernière fiche envoyée>] [--save-live <fichier.json>]

L'opérateur peut avoir corrigé un texte à la main dans App Store Connect : un envoi l'effacerait sans bruit.
Avec --base, tout champ en ligne différent de la dernière fiche envoyée est une retouche manuelle : code 3, à
reprendre dans fiche.json ou à trancher avec l'opérateur. Sans --base, les différences sont seulement affichées.
"""

from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc

INFO = ("name", "subtitle", "privacyPolicyUrl")
VERSION = ("description", "keywords", "promotionalText", "whatsNew", "supportUrl", "marketingUrl")


def flat(fiche: dict) -> dict[str, str]:
    out = {k: (fiche.get("appInfoLocalization") or {}).get(k) or "" for k in INFO}
    out |= {k: (fiche.get("appStoreVersionLocalization") or {}).get(k) or "" for k in VERSION}
    return {k: v.strip() for k, v in out.items()}


def manual_edits(live: dict[str, str], base: dict[str, str]) -> list[str]:
    """Champs remplis en ligne et différents de la dernière fiche envoyée."""
    return [k for k, v in live.items() if v and v != base.get(k, "")]


def read_live(client: asc.Asc, app: str, locale: str) -> dict[str, str]:
    live = dict.fromkeys(INFO + VERSION, "")
    infos = client.get_all(f"/v1/apps/{app}/appInfos")
    info = next((i for i in infos if i["attributes"].get("state") != "READY_FOR_DISTRIBUTION"), None) or infos[0]
    versions = client.get_all(f"/v1/apps/{app}/appStoreVersions", {"filter[platform]": "IOS", "limit": 50})
    version = next((v for v in versions if asc.version_state(v) in asc.EDITABLE), None)
    paths = [(INFO, f"/v1/appInfos/{info['id']}/appInfoLocalizations")]
    if version:
        paths.append((VERSION, f"/v1/appStoreVersions/{version['id']}/appStoreVersionLocalizations"))
    for keys, path in paths:
        for loc in client.get_all(path):
            if loc["attributes"].get("locale") == locale:
                live |= {k: (loc["attributes"].get(k) or "").strip() for k in keys}
    return live


def main() -> int:
    p = argparse.ArgumentParser(description="Compare the live listing texts with fiche.json (read-only).")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--fiche", type=Path, required=True)
    p.add_argument("--base", type=Path, help="last fiche.json that was sent (e.g. from git): detects manual edits")
    p.add_argument("--save-live", type=Path, help="keep a copy of the live texts before they are replaced")
    args = p.parse_args()
    fiche = json.loads(args.fiche.read_text(encoding="utf-8"))
    cfg, token = asc.load_app(args.app), asc.token_from_env()
    try:
        client = asc.Asc(token, dry_run=True)
        live = read_live(client, asc.app_id(client, cfg["bundle_id"]), fiche["locale"])
    finally:
        token.close()
    if args.save_live:
        args.save_live.write_text(json.dumps(live, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    want = flat(fiche)
    changed = [k for k in live if want[k] and want[k] != live[k]]
    for k in changed:
        asc.info(f"{k}: {'empty, would be filled' if not live[k] else 'would change'}")
        if live[k]:
            for line in difflib.unified_diff(
                live[k].splitlines(), want[k].splitlines(), "live", "fiche", lineterm="", n=0
            ):
                print("     " + line)
    if not changed:
        asc.ok("the live listing already matches the fiche")
    if args.base:
        edits = manual_edits(live, flat(json.loads(args.base.read_text(encoding="utf-8"))))
        if edits:
            asc.ko(f"edited by hand in App Store Connect since the last send: {edits}; ask the operator before sending")
            return 3
        asc.ok("no manual edit since the last send")
    return 0


if __name__ == "__main__":
    asc.run_main(main)
