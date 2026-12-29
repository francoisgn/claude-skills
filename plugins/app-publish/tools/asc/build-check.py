#!/usr/bin/env python3
"""Contrôle d'une app déjà compilée, avant de l'installer ou de la soumettre : lecture seule, sans réseau.

    build-check.py <app> <App.app | App.xcarchive | App.ipa> [--channel testflight|app_store]
                   [--version 1.2.0] [--build 42]            # code 1 si un point bloque

Une archive compile et se signe très bien avec une clé vide ou le réglage d'un autre canal : seul l'Info.plist du
produit le dit. Compare ce fichier à la config d'app : identifiant, version, build, SDK, chiffrement, manifeste de
confidentialité, signature (sur Mac), et le bloc facultatif `build_check` de la config (un champ absent donne un
avertissement : le contrôle n'a pas eu lieu) :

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
import zlib
from pathlib import Path
from xml.parsers.expat import ExpatError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc

CHANNELS = ("testflight", "app_store")
FIELDS = {"min_sdk", "info_plist_not_empty", "info_plist"}
MANIFEST = "PrivacyInfo.xcprivacy"
# plistlib laisse sortir ValueError et AttributeError sur un <integer> ou un <date> invalide ; RuntimeError : zip chiffré.
PARSING = (KeyError, ValueError, TypeError, AttributeError, RuntimeError, ExpatError)
UNREADABLE = (OSError, zipfile.BadZipFile, zlib.error, *PARSING)
NUMBERS = r"[0-9]+(\.[0-9]+){0,2}"


def rules(cfg: dict) -> dict:
    """Bloc `build_check` de la config, champs absents compris (None ou vides).

    Une faute de frappe ou un mauvais type ferait passer un contrôle sous silence, donc refusés.
    """

    def typed(value, kind: type, field: str, wanted: str):
        if value is None:
            return kind()
        if not isinstance(value, kind):
            raise asc.Fail(f"app config, {field} must be {wanted}")
        return value

    block = typed(cfg.get("build_check"), dict, "build_check", "an object")
    expected = typed(block.get("info_plist"), dict, "build_check.info_plist", "an object, one entry per channel")
    unknown = sorted(set(block) - FIELDS) + sorted(f"info_plist.{c}" for c in set(expected) - set(CHANNELS))
    if unknown:
        raise asc.Fail(f"app config, build_check: unknown field(s) {unknown}")
    expected = {
        channel: typed(values, dict, f"build_check.info_plist.{channel}", "an object, Info.plist key to value")
        for channel, values in expected.items()
    }
    field = "build_check.info_plist_not_empty"
    filled = typed(block.get("info_plist_not_empty"), list, field, "a list of Info.plist keys")
    if not all(isinstance(key, str) and key.strip() for key in filled):
        raise asc.Fail(f"app config, {field} must be a list of Info.plist keys")
    shown = sorted(set(filled) & {key for values in expected.values() for key in values})
    if shown:
        raise asc.Fail(
            f"app config, build_check: {shown} in both info_plist_not_empty (hidden) and info_plist (printed)"
        )
    floor = block.get("min_sdk")
    if floor is not None and not (isinstance(floor, str) and re.fullmatch(NUMBERS, floor)):
        raise asc.Fail('app config, build_check.min_sdk must be a string like "26.0"')
    return {"min_sdk": floor, "info_plist_not_empty": filled, "info_plist": expected}


def _plist(data: bytes) -> dict:
    info = plistlib.loads(data)
    if not isinstance(info, dict):
        raise TypeError("not a dictionary")
    return info


def read_product(path: Path) -> tuple[dict, bool, Path | None]:
    """(Info.plist, manifeste de confidentialité présent, dossier .app ou None pour un .ipa)."""
    try:
        if path.is_file() and zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
                roots = sorted({m.group(0) for n in names if (m := re.match(r"Payload/[^/]+\.app/", n))})
                if not any(n.startswith("Payload/") for n in names):
                    raise asc.Fail(f"{path.name}: not an .ipa (no Payload folder): unzip it and pass what it holds")
                if len(roots) != 1:
                    raise asc.Fail(f"{path.name}: {len(roots)} app(s) in Payload, expected one")
                return _plist(z.read(roots[0] + "Info.plist")), roots[0] + MANIFEST in names, None
        app = path
        if path.suffix == ".xcarchive":
            apps = sorted((path / "Products/Applications").glob("*.app"))
            if len(apps) != 1:
                raise asc.Fail(f"{path.name}: {len(apps)} app(s) in Products/Applications, expected one")
            app = apps[0]
        return _plist((app / "Info.plist").read_bytes()), (app / MANIFEST).is_file(), app
    except UNREADABLE as e:
        raise asc.Fail(f"cannot read the Info.plist of {path.name}: {type(e).__name__}") from None


def signature(app: Path | None) -> tuple[str, str]:
    if app is None:
        return "warn", "signature not checked in an .ipa: unzip it and pass the .app"
    if not (app / "_CodeSignature").is_dir():
        return "warn", "not signed: neither installable nor submittable as it is"
    if not shutil.which("codesign"):
        return "warn", "signature not checked: codesign exists on macOS only"
    cmd = ["codesign", "--verify", "--strict", str(app)]
    try:
        done = subprocess.run(cmd, capture_output=True, check=False, timeout=300)
    except subprocess.TimeoutExpired:
        return "ko", "codesign gave no answer in 5 minutes: signature not checked"
    return ("ok", "signature verifies") if done.returncode == 0 else ("ko", "codesign cannot verify the app")


def _numbers(value: str) -> tuple[int, ...]:
    return tuple(int(x) for x in (value.split(".") + ["0", "0"])[:3])


def findings(
    info: dict, manifest: bool, cfg: dict, channel: str | None, version: str | None, build: str | None
) -> list[tuple[str, str]]:
    """(niveau, message) : « ko » bloque, « warn » se relit. Un contrôle sans réglage le dit, jamais de silence."""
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
            read = f"{label}: {got} (only read, not compared: pass --{label})"
            f.append(("ok", read) if numeric else ("ko", f"{label}: {got!r}, not 1 to 3 integers"))
    f.append(("ok", f"name shown: {info.get('CFBundleDisplayName') or info.get('CFBundleName')}"))

    sdk, floor = str(info.get("DTPlatformVersion") or ""), block["min_sdk"]
    if not re.fullmatch(NUMBERS, sdk):
        f.append(("ko" if floor else "warn", "SDK of the build unknown (no DTPlatformVersion)"))
    elif floor and _numbers(sdk) < _numbers(floor):
        f.append(("ko", f"built with the iOS {sdk} SDK, expected {floor} or later"))
    else:
        f.append(("ok", f"built with the iOS {sdk} SDK"))
    if not floor:
        f.append(("warn", "SDK not compared to a minimum: no build_check.min_sdk in the app config"))

    encryption = info.get("ITSAppUsesNonExemptEncryption")
    if encryption is False:
        f.append(("ok", "export compliance answered (no non-exempt encryption)"))
    elif encryption is None:
        f.append(("warn", "ITSAppUsesNonExemptEncryption missing: the build waits for an answer in App Store Connect"))
    else:
        f.append(("warn", "ITSAppUsesNonExemptEncryption is not NO: Apple asks for the export documents"))
    f.append(("ok", MANIFEST) if manifest else ("ko", f"{MANIFEST} missing from the app"))

    for key in block["info_plist_not_empty"]:
        value = info.get(key)
        if value is None or (isinstance(value, str) and not value.strip()):
            f.append(("ko", f"Info.plist {key} is empty: the build did not get its settings or secrets"))
        elif not isinstance(value, str):
            f.append(
                ("ko", f"Info.plist {key} is not a string ({type(value).__name__}): cannot tell that it is filled")
            )
        elif "$(" in value:
            f.append(("ko", f"Info.plist {key} holds an unresolved build setting"))
        else:
            f.append(("ok", f"Info.plist {key} filled ({len(value)} characters, value not shown)"))
    if not block["info_plist_not_empty"]:
        f.append(("warn", "no key checked for emptiness: no build_check.info_plist_not_empty in the app config"))

    expected = block["info_plist"]
    if not any(expected.values()):
        where = f"build_check.info_plist.{channel}" if channel else "build_check.info_plist"
        f.append(("warn", f"no value checked per channel: no {where} in the app config"))
    elif not channel:
        f.append(("warn", f"values that depend on the channel not checked: pass --channel ({', '.join(CHANNELS)})"))
    elif not expected.get(channel):
        f.append(("warn", f"nothing expected for {channel}: no build_check.info_plist.{channel} in the app config"))
    else:
        for key, wanted in expected[channel].items():
            same(f"Info.plist {key} ({channel})", info.get(key), wanted)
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
    warnings = sum(level == "warn" for level, _ in found)
    asc.ok("no blocking point in this build" + (f", {warnings} warning(s) to read above" if warnings else ""))
    return 0


if __name__ == "__main__":
    asc.run_main(main)
