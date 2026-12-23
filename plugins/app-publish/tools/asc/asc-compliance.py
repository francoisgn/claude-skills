#!/usr/bin/env python3
"""Champs de conformité d'une app, comparés à un fichier versionné, puis écrits avec --apply.

    asc-compliance.py <app> [--file compliance.json]                     # compare, n'écrit rien (défaut)
    asc-compliance.py <app> --file compliance.json --apply               # remplit les champs vides
    asc-compliance.py <app> --file compliance.json --apply --overwrite review.notes [--overwrite …]
                                                                          # remplace AUSSI ces champs déjà remplis

Couvre : classification d'âge, catégories, droits sur le contenu, copyright, type de mise en ligne, notes pour la
revue, compte de démo requis ou non. Modèle : ../../examples/compliance.example.json.

Protection : un champ déjà rempli avec une autre valeur (l'opérateur l'a peut-être saisi à la main) n'est jamais
remplacé sans --overwrite <champ>. L'ancienne valeur est affichée. Les coordonnées du contact et les identifiants du
compte de démo ne sont ni lus depuis le fichier, ni affichés : l'opérateur les saisit dans App Store Connect.
Non couvert par l'API : questionnaire App Privacy, statut DSA, accords. Sortie en anglais.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc

SECTIONS = {
    "app": {"contentRightsDeclaration"},
    "categories": {"primary", "secondary"},
    "version": {"copyright", "releaseType"},
    "review": {"notes", "demoAccountRequired"},
    "ageRating": None,  # attributs de l'API, contrôlés contre ceux que l'API renvoie
}
FORBIDDEN = ("contact", "demoaccountname", "demoaccountpassword", "password", "phone", "email")
NOTES_MAX_BYTES = 4000
# Champs dont la valeur en ligne est un défaut d'Apple, pas une saisie : modifiables sans --overwrite.
DEFAULTS = {("review.demoAccountRequired", None), ("version.releaseType", "AFTER_APPROVAL")}


def load(path: Path) -> dict:
    """Fichier → {« section.champ »: valeur}. `review.notes_file` : texte à côté du fichier."""
    data = json.loads(path.read_text(encoding="utf-8"))
    flat: dict = {}
    for section, values in data.items():
        if section.startswith("_"):
            continue
        if section not in SECTIONS:
            raise asc.Fail(f"{path.name}: unknown section '{section}'")
        for key, value in values.items():
            if key.lower().startswith(FORBIDDEN):
                raise asc.Fail(
                    f"{path.name}: '{section}.{key}' is personal data: the operator types it in App Store Connect"
                )
            if section == "review" and key == "notes_file":
                key, value = "notes", (path.parent / value).read_text(encoding="utf-8").strip()
            allowed = SECTIONS[section]
            if allowed is not None and key not in allowed:
                raise asc.Fail(f"{path.name}: unknown field '{section}.{key}'")
            flat[f"{section}.{key}"] = value
    notes = flat.get("review.notes")
    if notes and len(notes.encode()) > NOTES_MAX_BYTES:
        raise asc.Fail(f"review.notes: {len(notes.encode())} bytes, Apple's limit is {NOTES_MAX_BYTES}")
    return flat


def read_live(client: asc.Asc, app: str) -> tuple[dict, dict]:
    """(valeurs en ligne « section.champ », identifiants des ressources)."""
    a = client.request("GET", f"/v1/apps/{app}")["data"]["attributes"]
    live = {"app.contentRightsDeclaration": a.get("contentRightsDeclaration")}
    ids: dict = {"app": app}
    infos = client.get_all(f"/v1/apps/{app}/appInfos")
    info = next((i for i in infos if i["attributes"].get("state") != "READY_FOR_DISTRIBUTION"), None) or infos[0]
    ids["info"] = info["id"]
    for name in ("primary", "secondary"):
        cat = client.request("GET", f"/v1/appInfos/{info['id']}/{name}Category").get("data")
        live[f"categories.{name}"] = cat["id"] if cat else None
    age = client.request("GET", f"/v1/appInfos/{info['id']}/ageRatingDeclaration")["data"]
    ids["age"] = age["id"]
    live |= {f"ageRating.{k}": v for k, v in age["attributes"].items()}
    live["computed.ageRating"] = {k: v for k, v in info["attributes"].items() if k.endswith("AgeRating") and v}

    versions = client.get_all(f"/v1/apps/{app}/appStoreVersions", {"filter[platform]": "IOS", "limit": 50})
    version = next((v for v in versions if asc.version_state(v) in asc.EDITABLE), None)
    ids["version"] = version["id"] if version else None
    if version:
        va = version["attributes"]
        live |= {"version.copyright": va.get("copyright"), "version.releaseType": va.get("releaseType")}
        detail = client.request("GET", f"/v1/appStoreVersions/{version['id']}/appStoreReviewDetail").get("data")
        ids["review"] = detail["id"] if detail else None
        d = detail["attributes"] if detail else {}
        live |= {"review.notes": d.get("notes"), "review.demoAccountRequired": d.get("demoAccountRequired")}
        live["computed.reviewContact"] = all(
            d.get(k) for k in ("contactFirstName", "contactLastName", "contactPhone", "contactEmail")
        )
    return live, ids


def plan(want: dict, live: dict, overwrite: set[str]) -> tuple[dict, dict]:
    """(à écrire, bloqués car déjà remplis autrement)."""
    write, blocked = {}, {}
    for field, value in want.items():
        if field.startswith("ageRating.") and field not in live:
            raise asc.Fail(f"{field}: not an attribute of Apple's age rating declaration")
        have = live.get(field)
        same = have.strip() == value.strip() if isinstance(have, str) and isinstance(value, str) else have == value
        if same:
            continue
        untouched = have in (None, "") or (field, have) in DEFAULTS
        if untouched or field in overwrite or (field.startswith("ageRating.") and "ageRating" in overwrite):
            write[field] = value
        else:
            blocked[field] = have
    return write, blocked


def apply(client: asc.Asc, ids: dict, write: dict) -> None:
    def part(section: str) -> dict:
        return {k.split(".", 1)[1]: v for k, v in write.items() if k.startswith(section + ".")}

    def patch(kind: str, rid: str, body: dict) -> None:
        client.request("PATCH", f"/v1/{kind}/{rid}", {"data": {"type": kind, "id": rid, **body}})
        asc.ok(f"{kind}: written")

    if part("app"):
        patch("apps", ids["app"], {"attributes": part("app")})
    if part("categories"):
        rel = {f"{k}Category": {"data": {"type": "appCategories", "id": v}} for k, v in part("categories").items()}
        patch("appInfos", ids["info"], {"relationships": rel})
    if part("ageRating"):
        patch("ageRatingDeclarations", ids["age"], {"attributes": part("ageRating")})
    if (part("version") or part("review")) and not ids["version"]:
        raise asc.Fail("no editable version: version.* and review.* cannot be written")
    if part("version"):
        patch("appStoreVersions", ids["version"], {"attributes": part("version")})
    if part("review"):
        if ids["review"]:
            patch("appStoreReviewDetails", ids["review"], {"attributes": part("review")})
        else:
            rel = {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": ids["version"]}}}
            body = {"type": "appStoreReviewDetails", "attributes": part("review"), "relationships": rel}
            client.request("POST", "/v1/appStoreReviewDetails", {"data": body})
            asc.ok("appStoreReviewDetails: created")


def short(value) -> str:
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 160 else text[:157] + "…"


def main() -> int:
    p = argparse.ArgumentParser(description="Compare (and with --apply write) the compliance fields of an app.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--file", type=Path, help="compliance.json (default: `compliance` of the app config, in local_path)")
    p.add_argument("--apply", action="store_true", help="write (default: compare only)")
    p.add_argument("--overwrite", action="append", default=[], metavar="FIELD", help="replace this filled field too")
    args = p.parse_args()
    cfg = asc.load_app(args.app)
    path = args.file
    if path is None and cfg.get("compliance") and cfg.get("local_path"):
        path = Path(cfg["local_path"]).expanduser() / cfg["compliance"]
    want = load(path) if path and path.is_file() else {}
    if not want:
        asc.warn("no compliance file: showing what App Store Connect holds")

    token = asc.token_from_env()
    try:
        client = asc.Asc(token, dry_run=not args.apply)
        live, ids = read_live(client, asc.app_id(client, cfg["bundle_id"]))
        if not want:
            for field, value in live.items():
                (asc.warn if value in (None, "") else asc.info)(f"{field}: {short(value)}")
            return 0
        write, blocked = plan(want, live, set(args.overwrite))
        for field, value in write.items():
            asc.info(f"{field}: {short(live.get(field))} -> {short(value)}")
        for field, have in blocked.items():
            asc.warn(
                f"{field}: App Store Connect holds {short(have)}, the file {short(want[field])}; "
                f"ask the operator, then --overwrite {field}"
            )
        if not write and not blocked:
            asc.ok("App Store Connect matches the file")
        elif not args.apply:
            asc.info(f"compare only, nothing written ({len(write)} to write, {len(blocked)} to decide)")
        elif write:
            apply(client, ids, write)
            live, _ = read_live(client, ids["app"])
            left, _ = plan({k: want[k] for k in write}, live, set(write))
            if left:
                raise asc.Fail(f"written but read back different: {sorted(left)}")
            asc.ok(f"{len(write)} fields written and read back")
        asc.info(
            f"age rating computed by Apple (scale before iOS 26; the page shows both): {live['computed.ageRating']}"
        )
        if not live.get("computed.reviewContact"):
            asc.warn("App Review contact incomplete: the operator types it (phone as +33…)")
        return 3 if blocked else 0
    finally:
        token.close()


if __name__ == "__main__":
    asc.run_main(main)
