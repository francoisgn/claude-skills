#!/usr/bin/env python3
"""État d'une app dans App Store Connect, en lecture seule : versions, champs de la fiche vides ou remplis, builds
récents, groupes TestFlight, emplacements « header » et « search results » ; et ses pages sur le site (bloc `site` de
la config) : un GET par page (10 s au plus chacune), puis les URL saisies dans App Store Connect pour les locales
françaises comparées aux pages attendues.

    asc-state.py <app>            # <app> = clé de ~/.config/app-publish/apps/<app>.json
    asc-state.py <app> --json     # même contenu en JSON (pour un autre outil)

Aucune écriture : seules des requêtes GET partent. Sortie en anglais.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import apppages
import asc

# Champs de la fiche : (ressource, attribut, obligatoire pour soumettre).
APP_INFO_FIELDS = [("name", True), ("subtitle", False), ("privacyPolicyUrl", True)]
VERSION_FIELDS = [
    ("description", True),
    ("keywords", True),
    ("supportUrl", True),
    ("promotionalText", False),
    ("marketingUrl", False),
    ("whatsNew", False),
]


def collect(client: asc.Asc, cfg: dict) -> dict:
    app = asc.app_id(client, cfg["bundle_id"])
    out: dict = {"app": {"id": app, "bundle_id": cfg["bundle_id"], "name": cfg["name"]}}

    versions = client.get_all(f"/v1/apps/{app}/appStoreVersions", {"filter[platform]": "IOS", "limit": 50})
    out["versions"] = [
        {"id": v["id"], "version": v["attributes"].get("versionString"), "state": asc.version_state(v)}
        for v in versions
    ]
    editable = next((v for v in versions if asc.version_state(v) in asc.EDITABLE), None)

    # Infos de l'app (nom, sous-titre, URL de confidentialité) : la fiche « en préparation » si elle existe.
    infos = client.get_all(f"/v1/apps/{app}/appInfos")
    info = next((i for i in infos if i["attributes"].get("state") not in ("READY_FOR_DISTRIBUTION",)), None) or (
        infos[0] if infos else None
    )
    out["app_info"] = {}
    if info:
        for loc in client.get_all(f"/v1/appInfos/{info['id']}/appInfoLocalizations"):
            a = loc["attributes"]
            out["app_info"][a.get("locale")] = {f: bool(a.get(f)) for f, _ in APP_INFO_FIELDS}
            _keep_urls(out, a, "privacyPolicyUrl")

    out["editable_version"] = None
    if editable:
        ev = {"version": editable["attributes"].get("versionString"), "state": asc.version_state(editable)}
        ev["localizations"] = {}
        for loc in client.get_all(f"/v1/appStoreVersions/{editable['id']}/appStoreVersionLocalizations"):
            a = loc["attributes"]
            fields = {f: bool(a.get(f)) for f, _ in VERSION_FIELDS}
            _keep_urls(out, a, "supportUrl", "marketingUrl")
            sets = client.get_all(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets")
            fields["screenshot_sets"] = len(sets)
            try:
                placements = client.get_all(f"/v1/appStoreVersionLocalizations/{loc['id']}/placements")
                fields["creative_placements"] = sorted(p["attributes"].get("placementType", "?") for p in placements)
            except asc.Fail:
                fields["creative_placements"] = None  # ressource absente pour ce compte ou cette version
            ev["localizations"][a.get("locale")] = fields
        build = client.request("GET", f"/v1/appStoreVersions/{editable['id']}/build").get("data")
        ev["build"] = build["attributes"].get("version") if build else None
        out["editable_version"] = ev

    builds = client.get_all("/v1/builds", {"filter[app]": app, "sort": "-uploadedDate", "limit": 5}, max_pages=1)
    out["recent_builds"] = [
        {
            "build": b["attributes"].get("version"),
            "processing": b["attributes"].get("processingState"),
            "uploaded": (b["attributes"].get("uploadedDate") or "")[:16],
            "expired": b["attributes"].get("expired"),
        }
        for b in builds
    ]
    groups = client.get_all(f"/v1/apps/{app}/betaGroups")
    out["beta_groups"] = [
        {"name": g["attributes"].get("name"), "internal": g["attributes"].get("isInternalGroup")} for g in groups
    ]
    out["site_pages"] = site_pages(cfg)
    return out


def _keep_urls(out: dict, attrs: dict, *names: str) -> None:
    """URL saisies dans App Store Connect, par locale (pour les comparer aux pages du site)."""
    urls = out.setdefault("urls", {}).setdefault(attrs.get("locale"), {})
    for n in names:
        urls[n] = attrs.get(n) or ""


def site_pages(cfg: dict, status=apppages.http_status) -> dict | None:
    """Pages de l'app sur le site : None si la config n'a pas de bloc `site`."""
    try:
        return apppages.check(cfg, status)
    except apppages.NoSite:
        return None


def site_findings(s: dict) -> list[tuple[str, str]]:
    """(niveau, message) sur les pages du site et les URL saisies dans App Store Connect."""
    pages = s.get("site_pages")
    if pages is None:
        return [("warn", "no 'site' block in the app config: no public pages known; /app-publish:app-site-pages")]
    out = []
    for attr, c in pages.items():
        if c["status"] == 200:
            out.append(("ok", f"site page {attr}: {c['url']}"))
        else:
            out.append(
                ("ko", f"site page {attr}: {c['url']} answers {c['status'] or 'nothing'}; /app-publish:app-site-pages")
            )
    for locale, urls in (s.get("urls") or {}).items():
        if not apppages.same_language(locale):
            continue  # les pages sont en français ; une autre locale peut avoir ses propres URL
        for attr, have in urls.items():
            page = pages.get(attr)
            if not page or page["status"] != 200:
                continue  # page absente : déjà signalée ci-dessus
            if have and have != page["url"]:
                out.append(("warn", f"{locale} {attr} in App Store Connect is {have}, the site page is {page['url']}"))
            elif not have:
                out.append(
                    ("warn", f"{locale} {attr} empty in App Store Connect; site-pages.py <app> --fiche … --fill")
                )
    return out


def report(s: dict) -> None:
    asc.ok(f"{s['app']['name']} ({s['app']['bundle_id']}), App Store Connect id {s['app']['id']}")
    for v in s["versions"]:
        asc.info(f"version {v['version']}: {v['state']}")
    for locale, fields in s["app_info"].items():
        _fields(f"app info {locale}", fields, dict(APP_INFO_FIELDS))
    ev = s["editable_version"]
    if not ev:
        asc.warn("no editable version")
    else:
        asc.ok(f"editable version {ev['version']} ({ev['state']}), build attached: {ev['build'] or 'none'}")
        for locale, fields in ev["localizations"].items():
            _fields(f"version {ev['version']} {locale}", fields, dict(VERSION_FIELDS))
            shots = fields["screenshot_sets"]
            (asc.ok if shots else asc.warn)(f"  screenshot sets: {shots}")
            asc.info(f"  creative placements: {fields['creative_placements']}")
    for b in s["recent_builds"]:
        asc.info(f"build {b['build']}: {b['processing']}, uploaded {b['uploaded']}, expired {b['expired']}")
    if not s["recent_builds"]:
        asc.warn("no build uploaded yet")
    for g in s["beta_groups"]:
        asc.info(f"TestFlight group '{g['name']}' ({'internal' if g['internal'] else 'external'})")
    for level, msg in site_findings(s):
        {"ok": asc.ok, "warn": asc.warn, "ko": asc.ko}[level](msg)


def _fields(title: str, fields: dict, required: dict) -> None:
    empty_req = [f for f, r in required.items() if r and not fields.get(f)]
    empty_opt = [f for f, r in required.items() if not r and not fields.get(f)]
    filled = [f for f in required if fields.get(f)]
    (asc.ko if empty_req else asc.ok)(f"{title}: filled {filled or '-'}")
    if empty_req:
        asc.ko(f"  empty, required to submit: {empty_req}")
    if empty_opt:
        asc.warn(f"  empty, optional: {empty_opt}")


def main() -> int:
    p = argparse.ArgumentParser(description="Read-only App Store Connect state of an app.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--json", action="store_true", help="print JSON instead of the report")
    args = p.parse_args()
    cfg = asc.load_app(args.app)
    token = asc.token_from_env()
    try:
        state = collect(asc.Asc(token, dry_run=True), cfg)
    finally:
        token.close()
    if args.json:
        print(json.dumps(state, indent=1, ensure_ascii=False))
    else:
        report(state)
    return 0


if __name__ == "__main__":
    asc.run_main(main)
