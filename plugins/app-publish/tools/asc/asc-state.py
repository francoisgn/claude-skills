#!/usr/bin/env python3
"""État d'une app dans App Store Connect, en lecture seule : versions, champs de la fiche vides ou remplis, builds
récents, groupes TestFlight, emplacements « header » et « search results » ; et ses pages sur le site (bloc `site` de
la config) : un GET par page (10 s au plus chacune), puis les URL saisies dans App Store Connect comparées aux pages
de la langue de chaque locale. Config avec une fiche par locale : les locales absentes d'App Store Connect sont dites.

    asc-state.py <app>            # <app> = clé de ~/.config/app-publish/apps/<app>.json
    asc-state.py <app> --locale es-ES    # une seule locale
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
import fiches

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
    out |= pages(cfg)
    expected = fiches.expected(cfg)
    if expected is not None:
        out["fiche_locales"], out["fiche_problem"] = expected
    return out


def _keep_urls(out: dict, attrs: dict, *names: str) -> None:
    """URL saisies dans App Store Connect, par locale (pour les comparer aux pages du site)."""
    urls = out.setdefault("urls", {}).setdefault(attrs.get("locale"), {})
    for n in names:
        urls[n] = attrs.get(n) or ""


def site_pages(cfg: dict, status=None) -> dict | None:
    """Pages de l'app sur le site : None si la config n'a pas de bloc `site`."""
    try:
        return apppages.check(cfg, status)
    except apppages.NoSite:
        return None


def pages(cfg: dict, status=None) -> dict:
    """`site_pages` (langue par défaut) et, si la config déclare des langues, `site_pages_by_language`."""
    if not isinstance(cfg.get("site"), dict) or "languages" not in cfg["site"]:
        return {"site_pages": site_pages(cfg, status)}
    try:
        by_language = {lang: apppages.check(cfg, status, lang) for lang in apppages.languages(cfg)}
    except apppages.NoSite as e:
        raise asc.Fail(str(e)) from e  # une erreur de saisie dans `languages` n'est pas « pas de pages »
    return {"site_pages": by_language[apppages.default_language(cfg)], "site_pages_by_language": by_language}


def select(s: dict, locale: str) -> dict:
    """Le même état, réduit à une locale."""
    keep = lambda d: {k: v for k, v in (d or {}).items() if k == locale}
    out = {**s, "app_info": keep(s["app_info"]), "urls": keep(s.get("urls")), "fiche_locales": [locale]}
    if s["editable_version"]:
        ev = s["editable_version"]
        out["editable_version"] = {**ev, "localizations": keep(ev["localizations"])}
    if "site_pages_by_language" in s:
        lang = apppages.match(locale, s["site_pages_by_language"])
        out["site_pages_by_language"] = {k: v for k, v in s["site_pages_by_language"].items() if k == lang}
    return out


def absent(s: dict) -> list[str]:
    """Locales attendues (fiches du dépôt, ou --locale) qu'App Store Connect n'a pas."""
    online = set(s["app_info"]) | set((s["editable_version"] or {}).get("localizations", {}))
    return [loc for loc in s.get("fiche_locales") or [] if loc not in online]


def without_version(s: dict) -> list[str]:
    """Locales attendues, présentes dans les informations de l'app mais pas dans la version modifiable."""
    ev = s["editable_version"]
    return [x for x in s.get("fiche_locales") or [] if ev and x in s["app_info"] and x not in ev["localizations"]]


def site_findings(s: dict) -> list[tuple[str, str]]:
    """(niveau, message) sur les pages du site et les URL saisies dans App Store Connect."""
    by_language = s.get("site_pages_by_language")
    several = by_language is not None
    if not several:
        by_language = {next(iter(apppages.DEFAULT_LANGUAGES)): s.get("site_pages")}
    if None in by_language.values():
        return [("warn", "no 'site' block in the app config: no public pages known; /app-publish:app-site-pages")]
    out = []
    for lang, pages in by_language.items():
        for attr, c in pages.items():
            title = f"site page {attr}{f' ({lang})' if several else ''}: {c['url']}"
            if c["status"] == 200:
                out.append(("ok", title))
            else:
                out.append(("ko", f"{title} answers {c['status'] or 'nothing'}; /app-publish:app-site-pages"))
    for locale, urls in (s.get("urls") or {}).items():
        lang = apppages.match(locale, by_language)
        if lang is None:  # le site n'a pas cette langue ; la locale peut avoir ses propres URL
            if several:
                out.append(("warn", f"{locale}: no page in that language on the site (site.languages)"))
            continue
        pages = by_language[lang]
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
            asc.info(f"  creative placements: {creative(fields['creative_placements'])}")
    for locale in absent(s):
        asc.warn(f"{locale}: not in App Store Connect yet, created only by a send (metadata apply:true)")
    for locale in without_version(s):
        asc.warn(f"{locale}: no texts in version {ev['version']} in that language")
    if s.get("fiche_problem"):
        asc.warn(f"locales not compared with the repository: {s['fiche_problem']}")
    for b in s["recent_builds"]:
        asc.info(f"build {b['build']}: {b['processing']}, uploaded {b['uploaded']}, expired {b['expired']}")
    if not s["recent_builds"]:
        asc.warn("no build uploaded yet")
    for g in s["beta_groups"]:
        asc.info(f"TestFlight group '{g['name']}' ({'internal' if g['internal'] else 'external'})")
    for level, msg in site_findings(s):
        {"ok": asc.ok, "warn": asc.warn, "ko": asc.ko}[level](msg)


def creative(placements: list[str] | None) -> str:
    """Visuels d'en-tête et de résultats de recherche ; l'API liste aussi chaque capture, déjà comptée par jeu."""
    if placements is None:
        return "not available"
    return ", ".join(p for p in placements if p != "APP_SCREENSHOT") or "none"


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
    fiches.add_locale_option(p)
    args = p.parse_args()
    if args.locale:
        fiches.known(args.locale)
    cfg = asc.load_app(args.app)
    token = asc.token_from_env()
    try:
        state = collect(asc.Asc(token, dry_run=True), cfg)
    finally:
        token.close()
    if args.locale:
        state = select(state, args.locale)
    if args.json:
        print(json.dumps(state, indent=1, ensure_ascii=False))
    else:
        report(state)
    return 0


if __name__ == "__main__":
    asc.run_main(main)
