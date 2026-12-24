#!/usr/bin/env python3
"""Fiches App Store d'une app, une ou plusieurs locales : lecture commune aux outils et au Fastfile.

Une « spec » de fiche (option des outils, champ `fiche` de la config d'app) est :
  - un fichier : docs/app-store/fiche.json (une locale) ;
  - un motif : docs/app-store/fiche.<locale>.json, « <locale> » écrit tel quel, un fichier par locale ;
  - un dossier : ses fichiers fiche.<locale>.json, ou son seul fiche.json.

    fiches.py texts <spec> [--locale L]                 # JSON {locale: fiche}, pour la lane `metadata`
    fiches.py shots <dossier> [--locale L] [--primary P]  # JSON {locale: dossier de tailles}, pour `screenshots`

Lecture seule, sans réseau, bibliothèque standard. Sortie en anglais.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc

MARK = "<locale>"
# Codes d'Apple (API App Store Connect, « Managing metadata in your app by using locale shortcodes »), lus le 2026-12-24.
LOCALES = frozenset(
    (
        "ar-SA",
        "bn-BD",
        "ca",
        "zh-Hans",
        "zh-Hant",
        "hr",
        "cs",
        "da",
        "nl-NL",
        "en-AU",
        "en-CA",
        "en-GB",
        "en-US",
        "fi",
        "fr-FR",
        "fr-CA",
        "de-DE",
        "el",
        "gu-IN",
        "he",
        "hi",
        "hu",
        "id",
        "it",
        "ja",
        "kn-IN",
        "ko",
        "ms",
        "ml-IN",
        "mr-IN",
        "no",
        "or-IN",
        "pl",
        "pt-BR",
        "pt-PT",
        "pa-IN",
        "ro",
        "ru",
        "sk",
        "sl-SI",
        "es-MX",
        "es-ES",
        "sv",
        "ta-IN",
        "te-IN",
        "th",
        "tr",
        "uk",
        "ur-PK",
        "vi",
    )
)
# Guideline 2.2 (bêta) et 2.3.10 (autres plateformes) ; un indice à relire. Le chinois n'a pas d'espace entre les mots :
# ses termes, et les mots latins collés à des sinogrammes (« beta版 », \b ASCII), sont cherchés à part.
RISKY_WORDS = re.compile(
    r"(?i)\b(?:b[êe]ta|test ?flight|d[ée]mo|version de test|versi[óo]n de prueba|trial|android|google play)\b"
    r"|(?a:\b(?:beta|test ?flight|demo|trial|android|google play)\b)"
    r"|测试版|測試版|试用|試用|安卓|نسخة تجريبية|أندرويد"
)


def risky(text: str, name: str = "") -> list[str]:
    """Mots qui font refuser une fiche, le nom de l'app mis à part."""
    return sorted({m.group(0).lower() for m in RISKY_WORDS.finditer(text.replace(name, "") if name else text)})


def known(locale: str) -> str:
    """La locale si Apple la connaît, sinon une erreur (avec le code le plus proche)."""
    if locale in LOCALES:
        return locale
    language = str(locale).lower().split("-")[0]
    near = sorted(x for x in LOCALES if x.lower().split("-")[0] == language)
    raise asc.Fail(
        f"'{locale}' is not an App Store locale code" + (f" (did you mean {', '.join(near)}?)" if near else "")
    )


def add_locale_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--locale", help="work on this locale only, e.g. es-ES (default: all)")


def is_set(spec: Path) -> bool:
    """La spec désigne-t-elle un fichier par locale (motif ou dossier, même absent) ?"""
    return MARK in spec.name or spec.is_dir() or (spec.suffix != ".json" and not spec.exists())


def several(cfg: dict) -> bool:
    """La config d'app déclare-t-elle un fichier par locale ? (sans lire le disque)"""
    fiche = str(cfg.get("fiche") or "")
    return bool(fiche) and (MARK in fiche or not fiche.endswith(".json"))


def _files(spec: Path) -> list[Path]:
    """Fichiers d'un motif ou d'un dossier, triés."""
    if MARK in spec.name:
        before, after = spec.name.split(MARK, 1)
        if not spec.parent.is_dir():
            return []
        return sorted(
            p
            for p in spec.parent.iterdir()
            if p.name.startswith(before) and p.name.endswith(after) and len(p.name) > len(before) + len(after)
        )
    each, single = _files(spec / f"fiche.{MARK}.json"), spec / "fiche.json"
    if each and single.is_file():
        raise asc.Fail(f"{spec}: both fiche.json and fiche.{MARK}.json files, keep one form")
    return each or ([single] if single.is_file() else [])


def _name_locale(spec: Path, path: Path) -> str | None:
    """Locale écrite dans le nom du fichier (None pour fiche.json)."""
    if MARK not in spec.name and path.name == "fiche.json":
        return None
    before, after = (spec.name if MARK in spec.name else f"fiche.{MARK}.json").split(MARK, 1)
    return path.name[len(before) : len(path.name) - len(after)]


def read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise asc.Fail(f"{path}: cannot read the fiche ({e})") from e
    if not isinstance(data, dict):
        raise asc.Fail(f"{path}: not a fiche object")
    return data


def files(spec: Path, locale: str | None = None) -> dict[str, tuple[Path, dict]]:
    """{locale: (fichier, fiche)}. Pour un ensemble, le nom du fichier et son champ `locale` doivent s'accorder."""
    if locale:
        known(locale)
    out: dict[str, tuple[Path, dict]] = {}
    if is_set(spec):
        for path in _files(spec):
            data, named = read(path), _name_locale(spec, path)
            try:
                have = known(named if named is not None else data.get("locale"))
            except asc.Fail as e:
                raise asc.Fail(f"{path.name}: {e}") from None
            if data.get("locale") != have:
                raise asc.Fail(f"{path.name}: its 'locale' is {data.get('locale')!r}, the file name says {have}")
            out[have] = (path, data)
        if not out:
            raise asc.Fail(f"no fiche file at {spec}")
    else:
        data = read(spec)
        out[data.get("locale") or ""] = (spec, data)
    if locale:
        if locale not in out:
            raise asc.Fail(f"no fiche for {locale} at {spec} (found: {', '.join(sorted(out))})")
        out = {locale: out[locale]}
    return out


def load(spec: Path, locale: str | None = None) -> dict[str, dict]:
    """{locale: fiche}."""
    return {loc: data for loc, (_, data) in files(spec, locale).items()}


def expected(cfg: dict) -> tuple[list[str], str | None] | None:
    """(locales des fiches du dépôt, problème de lecture), ou None si la config n'a qu'une fiche."""
    if not several(cfg):
        return None
    if not cfg.get("local_path"):
        return [], "the app config has no 'local_path': its fiche files cannot be read"
    try:
        return sorted(files(Path(cfg["local_path"]).expanduser() / cfg["fiche"])), None
    except asc.Fail as e:
        return [], str(e)


def shots(folder: Path, locale: str | None, primary: str | None) -> dict[str, str]:
    """{locale: dossier de tailles}. `folder` contient des dossiers de tailles, ou un dossier par locale."""
    if locale:
        known(locale)
    if not folder.is_dir():
        raise asc.Fail(f"no folder {folder}")
    subs = sorted(d.name for d in folder.iterdir() if d.is_dir() and not d.name.startswith("."))
    found = [d for d in subs if d in LOCALES]
    if not found:
        # « en-us », « fr » : une locale mal écrite, pas une taille ; sinon tout partirait dans la locale principale.
        languages = {x.split("-")[0] for x in LOCALES}
        wrong = [d for d in subs if re.fullmatch(r"[A-Za-z]{2}([-_][A-Za-z]{2,4})?", d) and d[:2].lower() in languages]
        if wrong:
            raise asc.Fail(f"{folder}: not App Store locale codes: {wrong}")
        target = locale or primary
        if not target:
            raise asc.Fail("no locale: pass locale:<code> or set primary_locale in the app config")
        return {known(target): str(folder)}
    if len(found) != len(subs):
        raise asc.Fail(f"{folder}: locale folders mixed with others: {sorted(set(subs) - set(found))}")
    if locale and locale not in found:
        raise asc.Fail(f"{folder}: no folder for {locale} (found: {', '.join(found)})")
    return {loc: str(folder / loc) for loc in ([locale] if locale else found)}


def main() -> int:
    p = argparse.ArgumentParser(description="Resolve the listing files or screenshot folders, one entry per locale.")
    p.add_argument("what", choices=["texts", "shots"])
    p.add_argument("path", type=Path)
    add_locale_option(p)
    p.add_argument("--primary", help="shots: locale of a folder that holds the sizes directly")
    args = p.parse_args()
    if args.what == "texts":
        print(json.dumps(load(args.path, args.locale)))  # ASCII : lisible par Ruby quelle que soit la locale du shell
    else:
        print(json.dumps(shots(args.path, args.locale, args.primary)))
    return 0


if __name__ == "__main__":
    asc.run_main(main)
