#!/usr/bin/env python3
"""Vérifie un fichier de fiche App Store (format `fiche.json` de Crédit Immo, étendu) avant tout envoi.

    fiche-check.py <fiche.json> [--partial]    # --partial : un champ obligatoire vide est un avertissement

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

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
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
RISKY_WORDS = r"(?i)\b(b[êe]ta|test ?flight|d[ée]mo|version de test|trial|android|google play)\b"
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
        short = [w for w in lowered if len(w) <= 2]
        if short:
            ui.warn(f"keywords must be longer than two characters, Apple's help says: {short}")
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
    risky = sorted({m.lower() for m in re.findall(RISKY_WORDS, texts.replace(name, "") if name else texts)})
    if risky:
        ui.warn(f"words App Review may refuse (2.2 beta, 2.3.10 other platforms): {risky}")
    return errors


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--partial"]
    if len(args) != 1:
        ui.ko("usage: fiche-check.py <fiche.json> [--partial]")
        return 2
    path = Path(args[0])
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = check(data, partial="--partial" in sys.argv[1:])
    for section, fields in LIMITS.items():
        for key, limit in fields.items():
            value = ((data.get(section) or {}).get(key) or "").strip()
            if value:
                size = len(value.encode()) if key == "keywords" else len(value)
                ui.info(f"{section}.{key}: {size}" + (f"/{limit}" if limit else ""))
    for e in errors:
        ui.ko(e)
    if errors:
        return 1
    ui.ok(f"{path.name}: {data.get('locale')} ready to send")
    return 0


if __name__ == "__main__":
    sys.exit(main())
