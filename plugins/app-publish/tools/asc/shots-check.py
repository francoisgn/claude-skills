#!/usr/bin/env python3
"""Captures en ligne comparées au dossier local, en lecture seule : chaque image (empreinte MD5 qu'Apple garde du
fichier reçu), leur ordre, leur traitement par Apple, et aucun jeu en trop.

    shots-check.py <app> --dir <dossier>                  # le dossier donné à `fastlane screenshots`
    shots-check.py <app> --dir <dossier> --locale fr-FR   # une seule locale

Code de sortie 1 dès qu'un écart existe. Il faut une version modifiable (avant la soumission) ; une locale en ligne sans
dossier local est signalée, pas comparée. L'API ne donne pas d'empreinte pour les visuels d'en-tête et de résultats de
recherche : asc-state.py dit s'ils sont placés, l'image se regarde dans App Store Connect. Sortie en anglais.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc
import fiches

IMAGES = {".png", ".jpg", ".jpeg"}


def is_image(path: Path) -> bool:
    """Même règle que la lane `screenshots` : extension sans tenir compte de la casse, pas de fichier caché."""
    return path.suffix.lower() in IMAGES and not path.name.startswith(".") and path.is_file()


def local_sets(root: Path) -> dict[str, list[tuple[str, str]]]:
    """{dossier de taille: [(fichier, MD5)]}, triés par nom comme la lane les envoie."""
    out = {}
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")):
        images = sorted(p for p in folder.iterdir() if is_image(p))
        out[folder.name] = [(p.name, hashlib.md5(p.read_bytes(), usedforsecurity=False).hexdigest()) for p in images]
    return out


def online_sets(client: asc.Asc, localization: str) -> dict[str, list[tuple[str, str, str]]]:
    """{taille d'Apple: [(fichier, MD5, état)]}, dans l'ordre de la fiche."""
    out = {}
    for s in client.get_all(f"/v1/appStoreVersionLocalizations/{localization}/appScreenshotSets"):
        shots = [x["attributes"] for x in client.get_all(f"/v1/appScreenshotSets/{s['id']}/appScreenshots")]
        out[s["attributes"]["screenshotDisplayType"]] = [
            (
                a.get("fileName") or "?",
                a.get("sourceFileChecksum") or "",
                (a.get("assetDeliveryState") or {}).get("state") or "?",
            )
            for a in shots
        ]
    return out


def compare(local: dict, online: dict) -> list[tuple[str, str]]:
    """(niveau, message). Un dossier local est associé au jeu en ligne qui partage le plus d'images avec lui."""
    if not local:
        return [("ko", "no size folder in the local folder")]
    out, left = [], {size: shots for size, shots in online.items() if shots}
    for folder, files in local.items():
        want = [md5 for _, md5 in files]
        shared = {size: len(set(want) & {md5 for _, md5, _ in shots}) for size, shots in left.items()}
        size = max(shared, key=shared.get, default=None)
        if not want:
            out.append(("ko", f"{folder}: no image in the local folder"))
            continue
        if size is None or not shared[size]:
            out.append(("ko", f"{folder}: none of its {len(want)} images is online"))
            continue
        shots = left.pop(size)
        have = [md5 for _, md5, _ in shots]
        problems = [f"{name} is not online" for name, md5 in files if md5 not in have]
        problems += [f"{name} online is not in the folder" for name, md5, _ in shots if md5 not in want]
        if not problems and have != want:
            problems.append("same images, different order or repeated")
        problems += [f"{name} is {state} at Apple" for name, _, state in shots if state != "COMPLETE"]
        out += [("ko", f"{folder} ({size}): {p}") for p in problems]
        if not problems:
            out.append(("ok", f"{folder} ({size}): {len(want)} images identical, in order"))
    out += [("ko", f"{size}: {len(shots)} images online, no local folder matches") for size, shots in left.items()]
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="Read-only: online screenshots against the local folder.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--dir", required=True, type=Path, help="the folder given to `fastlane screenshots`")
    fiches.add_locale_option(p)
    args = p.parse_args()
    cfg = asc.load_app(args.app)
    roots = fiches.shots(args.dir.expanduser(), args.locale, cfg.get("primary_locale"))
    token = asc.token_from_env()
    try:
        client = asc.Asc(token, dry_run=True)
        app = asc.app_id(client, cfg["bundle_id"])
        versions = client.get_all(f"/v1/apps/{app}/appStoreVersions", {"filter[platform]": "IOS", "limit": 50})
        version = next((v for v in versions if asc.version_state(v) in asc.EDITABLE), None)
        if not version:
            raise asc.Fail("no editable version: screenshots are compared before the submission only")
        locs = client.get_all(f"/v1/appStoreVersions/{version['id']}/appStoreVersionLocalizations")
        ids = {x["attributes"]["locale"]: x["id"] for x in locs}
        failed = False
        for locale, root in roots.items():
            if locale not in ids:
                found = [("ko", "not in App Store Connect")]
            else:
                found = compare(local_sets(Path(root)), online_sets(client, ids[locale]))
            for level, msg in found:
                {"ok": asc.ok, "ko": asc.ko}[level](f"{locale} {msg}")
                failed |= level == "ko"
        for locale in sorted(set(ids) - set(roots)):
            asc.warn(f"{locale} is online and was not compared (no local folder, or --locale)")
    finally:
        token.close()
    return int(failed)


if __name__ == "__main__":
    asc.run_main(main)
