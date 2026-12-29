#!/usr/bin/env python3
"""Contrôle d'une app déjà compilée, avant de l'installer ou de la soumettre : lecture seule, sans réseau.

    build-check.py <app> <App.app | App.xcarchive | App.ipa> [--channel testflight|app_store]
                   [--version 1.2.0] [--build 42]            # code 1 si un point bloque

Une archive compile et se signe très bien avec une clé vide ou le réglage d'un autre canal : seul l'Info.plist du
produit le dit. Compare ce fichier à la config d'app : identifiant, version, build, SDK, chiffrement, manifeste de
confidentialité, signature (sur Mac), et le bloc facultatif `build_check` de la config :

    "min_sdk": "26.0"                                         # SDK iOS minimum (un plus ancien compile parfois sans erreur)
    "info_plist_not_empty": ["ExampleAPIKey"]                 # clés à remplir ; longueur affichée, jamais la valeur
    "info_plist": {"testflight": {"AppChannel": "beta"}}      # valeurs attendues par canal, rien de secret ici

Sortie en anglais.
"""

from __future__ import annotations

import argparse
import plistlib
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.parsers.expat import ExpatError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc

CHANNELS = ("testflight", "app_store")
FIELDS = {"min_sdk", "info_plist_not_empty", "info_plist"}
MANIFEST = "PrivacyInfo.xcprivacy"
NUMBERS = r"[0-9]+(\.[0-9]+){0,2}"


def rules(cfg: dict) -> dict:
    """Bloc `build_check` de la config ; une faute de frappe ferait passer un contrôle sous silence, donc refusée."""
    block = cfg.get("build_check") or {}
    expected = block.get("info_plist") or {}
    unknown = sorted(set(block) - FIELDS) + sorted(f"info_plist.{c}" for c in set(expected) - set(CHANNELS))
    if unknown:
        raise asc.Fail(f"app config, build_check: unknown field(s) {unknown}")
    if not isinstance(block.get("info_plist_not_empty") or [], list):
        raise asc.Fail("app config, build_check: info_plist_not_empty must be a list of Info.plist keys")
    if block.get("min_sdk") and not re.fullmatch(NUMBERS, str(block["min_sdk"])):
        raise asc.Fail('app config, build_check: min_sdk must look like "26.0"')
    return block


def read_product(path: Path) -> tuple[dict, bool, Path | None]:
    """(Info.plist, manifeste de confidentialité présent, dossier .app ou None pour un .ipa)."""
    try:
        if path.is_file() and zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
                roots = sorted({m.group(0) for n in names if (m := re.match(r"Payload/[^/]+\.app/", n))})
                if len(roots) != 1:
                    raise asc.Fail(f"{path.name}: {len(roots)} app(s) in Payload, expected one")
                return plistlib.loads(z.read(roots[0] + "Info.plist")), roots[0] + MANIFEST in names, None
        app = path
        if path.suffix == ".xcarchive":
            apps = sorted((path / "Products/Applications").glob("*.app"))
            if len(apps) != 1:
                raise asc.Fail(f"{path.name}: {len(apps)} app(s) in Products/Applications, expected one")
            app = apps[0]
        return plistlib.loads((app / "Info.plist").read_bytes()), (app / MANIFEST).is_file(), app
    except (OSError, KeyError, zipfile.BadZipFile, plistlib.InvalidFileException, ExpatError) as e:
        raise asc.Fail(f"cannot read the Info.plist of {path.name}: {type(e).__name__}") from None


def signature(app: Path | None) -> tuple[str, str]:
    if app is None:
        return "warn", "signature not checked in an .ipa: unzip it and pass the .app"
    if not (app / "_CodeSignature").is_dir():
        return "warn", "not signed: neither installable nor submittable as it is"
    if not shutil.which("codesign"):
        return "warn", "signature not checked: codesign exists on macOS only"
    done = subprocess.run(["codesign", "--verify", "--strict", str(app)], capture_output=True, check=False, timeout=300)
    return ("ok", "signature verifies") if done.returncode == 0 else ("ko", "codesign cannot verify the app")


def _numbers(value: str) -> tuple[int, ...]:
    return tuple(int(x) for x in (value.split(".") + ["0", "0"])[:3])


def _filled(value) -> bool:
    return value is not None and str(value).strip() != ""


def findings(
    info: dict, manifest: bool, cfg: dict, channel: str | None, version: str | None, build: str | None
) -> list[tuple[str, str]]:
    """(niveau, message) : « ko » bloque, « warn » se relit."""
    block, f = rules(cfg), []

    def same(label: str, got, wanted) -> None:
        good = got == wanted and type(got) is type(wanted)
        f.append(("ok", f"{label}: {got}") if good else ("ko", f"{label}: {got!r}, expected {wanted!r}"))

    same("bundle id", info.get("CFBundleIdentifier"), cfg["bundle_id"])
    for label, key, wanted in (
        ("version", "CFBundleShortVersionString", version),
        ("build", "CFBundleVersion", build),
    ):
        got = info.get(key)
        if wanted:
            same(label, got, wanted)
        else:
            numeric = isinstance(got, str) and re.fullmatch(NUMBERS, got)
            f.append(("ok", f"{label}: {got}") if numeric else ("ko", f"{label}: {got!r}, not 1 to 3 integers"))
    f.append(("ok", f"name shown: {info.get('CFBundleDisplayName') or info.get('CFBundleName')}"))

    sdk, floor = str(info.get("DTPlatformVersion") or ""), block.get("min_sdk")
    if not re.fullmatch(NUMBERS, sdk):
        f.append(("ko" if floor else "warn", "SDK of the build unknown (no DTPlatformVersion)"))
    elif floor and _numbers(sdk) < _numbers(str(floor)):
        f.append(("ko", f"built with the iOS {sdk} SDK, expected {floor} or later"))
    else:
        f.append(("ok", f"built with the iOS {sdk} SDK"))

    encryption = info.get("ITSAppUsesNonExemptEncryption")
    if encryption is False:
        f.append(("ok", "export compliance answered (no non-exempt encryption)"))
    elif encryption is None:
        f.append(("warn", "ITSAppUsesNonExemptEncryption missing: the build waits for an answer in App Store Connect"))
    else:
        f.append(("warn", "ITSAppUsesNonExemptEncryption is not NO: Apple asks for the export documents"))
    f.append(("ok", MANIFEST) if manifest else ("ko", f"{MANIFEST} missing from the app"))

    for key in block.get("info_plist_not_empty") or []:
        value = info.get(key)
        if not _filled(value):
            f.append(("ko", f"Info.plist {key} is empty: the build did not get its settings or secrets"))
        elif "$(" in str(value):
            f.append(("ko", f"Info.plist {key} holds an unresolved build setting"))
        else:
            f.append(("ok", f"Info.plist {key} filled ({len(str(value))} characters, value not shown)"))

    expected = block.get("info_plist") or {}
    if channel:
        for key, wanted in (expected.get(channel) or {}).items():
            same(f"Info.plist {key} ({channel})", info.get(key), wanted)
    elif expected:
        f.append(("warn", f"values that depend on the channel not checked: pass --channel ({', '.join(CHANNELS)})"))
    return f


def main() -> int:
    p = argparse.ArgumentParser(description="Read-only check of a built app against its app config.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("product", type=Path, help="an .app, an .xcarchive or an .ipa")
    p.add_argument("--channel", choices=CHANNELS, help="check the Info.plist values expected for this channel")
    p.add_argument("--version", help="expected CFBundleShortVersionString")
    p.add_argument("--build", help="expected CFBundleVersion")
    args = p.parse_args()
    cfg = asc.load_app(args.app)
    info, manifest, app = read_product(args.product.expanduser())
    found = findings(info, manifest, cfg, args.channel, args.version, args.build) + [signature(app)]
    for level, msg in found:
        {"ok": asc.ok, "warn": asc.warn, "ko": lambda m: asc.ko(m, file=sys.stdout)}[level](msg)
    blockers = sum(level == "ko" for level, _ in found)
    if blockers:
        asc.ko(f"{blockers} blocking point(s): do not install or submit this build", file=sys.stdout)
        return 1
    asc.ok("no blocking point in this build")
    return 0


if __name__ == "__main__":
    asc.run_main(main)
