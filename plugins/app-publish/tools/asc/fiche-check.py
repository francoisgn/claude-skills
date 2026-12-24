#!/usr/bin/env python3
"""Vérifie un fichier de fiche App Store (format `fiche.json` de Crédit Immo, étendu) avant tout envoi.

    fiche-check.py <fiche.json> [--partial]    # --partial : un champ obligatoire vide est un avertissement
    fiche-check.py <dossier | 'fiche.<locale>.json'> [--locale L] [--app <clé>] [--partial]    # plusieurs locales

Plusieurs locales : chacune est contrôlée, puis comparée aux autres (même version, aucun champ rempli ici et vide là,
aucun texte identique dans deux langues). --app lit la config : la locale principale doit avoir sa fiche, et une URL
du site de l'app doit être celle de la langue de la fiche.

Contrôles : clés connues, limites d'Apple (caractères ; octets pour les mots-clés), URL en https, mots-clés sans espace après la virgule
ni doublon, pas de champ obligatoire vide. Sortie en anglais, code 1 au premier problème bloquant.

Format (une locale par fichier ; clés = attributs de l'API App Store Connect) :
{
  "version": "1.0", "locale": "fr-FR",
  "appInfoLocalization": {"name": "", "subtitle": "", "privacyPolicyUrl": ""},
  "appStoreVersionLocalization": {"description": "", "keywords": "", "promotionalText": "",
                                  "whatsNew": "", "supportUrl": "", "marketingUrl": ""}
}
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apppages
import asc
import fiches
import ui

# Limites d'Apple (App Store Connect Help, « App information » et « Platform version information »).
LIMITS = {
    "appInfoLocalization": {"name": 30, "subtitle": 30, "privacyPolicyUrl": None},
    "appStoreVersionLocalization": {
        "description": 4000,
        "keywords": 100,
        "promotionalText": 170,
        "whatsNew": 4000,
        "supportUrl": None,
        "marketingUrl": None,
    },
}
# Un mot chinois, japonais ou coréen s'écrit couramment en deux caractères : la règle d'Apple (« greater than two
# characters ») n'est pas signalée pour eux, App Store Connect tranche à l'envoi. Un seul caractère reste signalé.
CJK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")
# Textes qui doivent changer d'une langue à l'autre (le nom est une marque, les URL ont leur propre contrôle).
TRANSLATED = (
    ("appInfoLocalization", "subtitle"),
    ("appStoreVersionLocalization", "description"),
    ("appStoreVersionLocalization", "keywords"),
    ("appStoreVersionLocalization", "promotionalText"),
    ("appStoreVersionLocalization", "whatsNew"),
)
REQUIRED = {
    ("appInfoLocalization", "name"),
    ("appInfoLocalization", "privacyPolicyUrl"),
    ("appStoreVersionLocalization", "description"),
    ("appStoreVersionLocalization", "keywords"),
    ("appStoreVersionLocalization", "supportUrl"),
}


def check(data: dict, partial: bool = False) -> list[str]:
    errors: list[str] = []
    if not data.get("locale"):
        errors.append("missing 'locale'")
    else:
        try:
            fiches.known(data["locale"])
        except asc.Fail as e:
            errors.append(f"locale: {e}")
    for section, fields in LIMITS.items():
        values = data.get(section) or {}
        for key in values:
            if key not in fields:
                errors.append(f"{section}.{key}: unknown key")
        for key, limit in fields.items():
            value = (values.get(key) or "").strip()
            if not value:
                if (section, key) in REQUIRED:
                    msg = f"{section}.{key}: empty, required to submit"
                    if partial:
                        ui.warn(msg)
                    else:
                        errors.append(msg)
                continue
            if key == "keywords":
                size = len(value.encode())  # Apple compte des octets : « é » en vaut deux
                if size > limit:
                    errors.append(f"{section}.{key}: {size} bytes, Apple's limit is {limit}")
            elif limit and len(value) > limit:
                errors.append(f"{section}.{key}: {len(value)} characters, Apple's limit is {limit}")
            if key.endswith("Url") and not value.startswith("https://"):
                errors.append(f"{section}.{key}: must be an https URL")
    keywords = ((data.get("appStoreVersionLocalization") or {}).get("keywords") or "").strip()
    if keywords:
        words = keywords.split(",")
        if any(w != w.strip() for w in words):
            errors.append("keywords: no space around commas (spaces count against the 100 characters)")
        lowered = [w.strip().lower() for w in words]
        short = [w for w in lowered if len(w) <= (1 if CJK.search(w) else 2)]
        if short:
            ui.warn(f"keywords must be longer than two characters, Apple's help says: {short}")
        if re.search("[，、،]", keywords):
            ui.warn("keywords: a full-width or Arabic comma may not separate keywords, use ','")
        if len(set(lowered)) != len(lowered):
            errors.append("keywords: duplicate entry")
        name = ((data.get("appInfoLocalization") or {}).get("name") or "").lower()
        repeated = [w for w in lowered if w and w in name.split()]
        if repeated:
            ui.warn(f"keywords repeat words of the name (already indexed): {repeated}")
    name = (data.get("appInfoLocalization") or {}).get("name") or ""
    texts = " ".join(
        (data.get("appStoreVersionLocalization") or {}).get(k) or "" for k in ("description", "promotionalText")
    )
    risky = fiches.risky(texts, name)
    if risky:
        ui.warn(f"words App Review may refuse (2.2 beta, 2.3.10 other platforms): {risky}")
    return errors


def value(data: dict, section: str, key: str) -> str:
    return ((data.get(section) or {}).get(key) or "").strip()


def language(locale: str) -> str:
    """Langue d'une locale ; les deux écritures du chinois comptent pour deux langues."""
    return locale if locale.startswith("zh-") else locale.split("-")[0]


def declared_same(data: dict, key: str) -> bool:
    """`"same_text_ok": ["keywords"]` dans la fiche : texte volontairement identique à une autre langue."""
    return key in (data.get("same_text_ok") or [])


def consistency(
    found: dict[str, dict], primary: str | None = None, partial: bool = False
) -> list[tuple[str, str, str]]:
    """(niveau, locale, message) entre les locales d'une même fiche."""
    out: list[tuple[str, str, str]] = []
    order = sorted(found, key=lambda loc: (loc != primary, loc))
    if primary and primary not in found:
        out.append(("ko", primary, "primary locale of the app, no fiche file"))
    ref = order[0]
    for loc in order[1:]:
        have, want = found[loc].get("version"), found[ref].get("version")
        if have != want:
            out.append(("ko", loc, f"version {have!r}, {ref} has {want!r}"))
    for section, fields in LIMITS.items():
        for key in fields:
            filled = [loc for loc in order if value(found[loc], section, key)]
            if filled and (section, key) not in REQUIRED:  # obligatoire : déjà signalé par check()
                for loc in order:
                    if loc not in filled:
                        level = "warn" if partial else "ko"
                        out.append((level, loc, f"{section}.{key}: empty, filled in {filled[0]}"))
    for section, key in TRANSLATED:
        for loc in order:
            text = value(found[loc], section, key)
            same = [
                o
                for o in order
                if language(o) != language(loc)
                and value(found[o], section, key) == text
                and not declared_same(found[o], key)
            ]
            if not text or not same or declared_same(found[loc], key):
                continue
            # Un texte court s'écrit parfois pareil dans les deux écritures du chinois.
            chinese = key in ("subtitle", "keywords") and all(x.startswith("zh-") for x in (loc, *same))
            # La locale principale est la référence : l'erreur bloque l'autre, elle n'est que signalée ici.
            level = "warn" if chinese or loc == primary else "ko"
            out.append((level, loc, f"{section}.{key}: same text as {same[0]}, one of them is not translated"))
    return out


def same_page(url: str) -> str:
    """Forme comparable d'une URL : sans www, requête ni ancre, avec le « / » final."""
    return re.sub(r"^https://www\.", "https://", re.split(r"[?#]", url)[0]).rstrip("/") + "/"


def page_findings(cfg: dict, locale: str, data: dict) -> list[tuple[str, str]]:
    """URL du site de l'app dans une autre langue que la fiche (la forme exacte est contrôlée par site-pages.py ; une
    URL d'un autre site est libre)."""
    lang = apppages.language_of(cfg, locale)
    home, folder = apppages.urls(cfg)["marketingUrl"], apppages.languages(cfg)[apppages.default_language(cfg)]
    root = same_page(home[: len(home) - len(folder)])
    out = []
    for attr, want in apppages.urls(cfg, lang).items():
        section = apppages.PAGES[attr][0]
        have = value(data, section, attr)
        if not have or not same_page(have).startswith(root):
            continue
        if lang is None:
            out.append(("warn", f"{section}.{attr}: the site has no page in the language of {locale}"))
        elif same_page(have) != same_page(want):
            out.append(("ko", f"{section}.{attr}: {have} is not the {lang} page, expected {want}"))
    return out


def sizes(data: dict) -> None:
    for section, fields in LIMITS.items():
        for key, limit in fields.items():
            text = value(data, section, key)
            if text:
                size = len(text.encode()) if key == "keywords" else len(text)
                ui.info(f"{section}.{key}: {size}" + (f"/{limit}" if limit else ""))


def main() -> int:
    p = argparse.ArgumentParser(description="Check listing files against Apple's limits, and locales with each other.")
    p.add_argument("fiche", type=Path, help="a fiche.json, a folder, or a pattern 'fiche.<locale>.json' (quoted)")
    p.add_argument("--partial", action="store_true", help="an empty field is a warning")
    p.add_argument("--app", help="app config key: checks the primary locale and the language of the site's URLs")
    fiches.add_locale_option(p)
    args = p.parse_args()
    cfg = asc.load_app(args.app) if args.app else {}
    several = fiches.is_set(args.fiche)
    # Les autres locales sont lues même avec --locale : une locale se compare aux autres.
    found = fiches.files(args.fiche, None if several else args.locale)
    if args.locale and args.locale not in found:
        fiches.files(args.fiche, args.locale)  # lève l'erreur « no fiche for … »
    failed = False
    across = consistency({k: d for k, (_, d) in found.items()}, cfg.get("primary_locale"), args.partial)
    for locale, (path, data) in found.items():
        if args.locale and locale != args.locale:
            continue
        prefix = f"{locale}: " if several else ""
        if several:
            ui.info(f"{locale} ({path.name})")
        errors = check(data, partial=args.partial)
        try:
            pages = page_findings(cfg, locale, data) if cfg.get("site") else []
        except apppages.NoSite as e:
            raise asc.Fail(str(e)) from e
        sizes(data)
        mine = [(level, msg) for level, loc, msg in across if loc == locale] if several else []
        for level, msg in pages + mine:
            if level == "warn":
                ui.warn(prefix + msg)
            else:
                errors.append(msg)
        for e in errors:
            ui.ko(prefix + e)
        failed = failed or bool(errors)
        if not errors:
            ui.ok(f"{path.name}: {data.get('locale')} ready to send")
    if several:
        for _, loc, msg in across:
            if loc not in found:  # la locale principale sans fiche
                ui.ko(f"{loc}: {msg}")
                failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    asc.run_main(main)
