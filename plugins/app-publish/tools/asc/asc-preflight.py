#!/usr/bin/env python3
"""Bilan avant soumission : tout ce qui manque à une app pour partir en revue. Lecture seule.

    asc-preflight.py <app> [--json] [--locale es-ES]        # code 1 s'il reste un blocage vérifiable par l'API

Reprend asc-state.py (textes, pages, emplacements) et ajoute : captures par format et leur traitement, build rattaché
et sa version, chiffrement, catégorie, droits, copyright, âge, prix, disponibilité, contact et notes de revue,
testeurs internes, mots qui font refuser une fiche. Finit par la liste de ce que l'API ne montre pas : un « ok »
partout ici ne veut pas dire « prêt » tant que l'opérateur n'a pas confirmé cette liste. Sortie en anglais.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import asc
import fiches


def _tool(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


state_tool, compliance_tool = _tool("asc-state"), _tool("asc-compliance")

# Un de ces formats suffit par famille (Apple réduit les plus grands). Source : « Screenshot specifications ».
REQUIRED_SHOTS = {
    "iphone": ("APP_IPHONE_67", "APP_IPHONE_61"),
    "ipad": ("APP_IPAD_PRO_3GEN_129", "APP_IPAD_PRO_129"),
}
BY_HAND = (
    "App Privacy: answered, consistent with the privacy manifest and the policy page, and PUBLISHED",
    "Business: agreements active; EU Digital Services Act trader status declared",
    "App Review contact reachable; demo account if the app has a login (guideline 2.1)",
    "Screenshots looked at one by one at full size in App Store Connect",
    "Accessibility Nutrition Labels: voluntary for now, answer only what was tested",
    "The exact build to submit was tried on a real device",
)


def optional(client: asc.Asc, path: str, params: dict | None = None):
    """Réponse, ou None si la ressource n'existe pas (404) : pas encore réglée dans App Store Connect."""
    try:
        return client.request("GET", path, params=params)
    except asc.Fail as e:
        if "HTTP 404" in str(e):
            return None
        raise


def collect(client: asc.Asc, cfg: dict) -> dict:
    s = state_tool.collect(client, cfg)
    app = s["app"]["id"]
    live, ids = compliance_tool.read_live(client, app)
    s["compliance"] = live
    s["screenshots"], s["texts"], s["build"] = {}, {}, None
    if ids["version"]:
        for loc in client.get_all(f"/v1/appStoreVersions/{ids['version']}/appStoreVersionLocalizations"):
            a, sets = loc["attributes"], {}
            for st in client.get_all(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets"):
                shots = client.get_all(f"/v1/appScreenshotSets/{st['id']}/appScreenshots")
                states = [(x["attributes"].get("assetDeliveryState") or {}).get("state") for x in shots]
                sets[st["attributes"]["screenshotDisplayType"]] = states
            s["screenshots"][a["locale"]] = sets
            s["texts"][a["locale"]] = " \n".join(a.get(k) or "" for k in ("description", "promotionalText", "keywords"))
        build = client.request("GET", f"/v1/appStoreVersions/{ids['version']}/build").get("data")
        if build:
            pre = client.request("GET", f"/v1/builds/{build['id']}/preReleaseVersion").get("data")
            s["build"] = {
                "number": build["attributes"].get("version"),
                "state": build["attributes"].get("processingState"),
                "encryption": build["attributes"].get("usesNonExemptEncryption"),
                "version": pre["attributes"].get("version") if pre else None,
            }
    price = optional(client, f"/v1/apps/{app}/appPriceSchedule", {"include": "manualPrices"})
    s["price_set"] = bool(price and any(x["type"] == "appPrices" for x in price.get("included", [])))
    s["availability_set"] = optional(client, f"/v1/apps/{app}/appAvailabilityV2") is not None
    s["internal_testers"] = None
    for g in client.get_all(f"/v1/apps/{app}/betaGroups"):
        if g["attributes"].get("isInternalGroup"):
            n = len(client.get_all(f"/v1/betaGroups/{g['id']}/betaTesters"))
            s["internal_testers"] = (s["internal_testers"] or 0) + n
    return s


def findings(s: dict, cfg: dict) -> list[tuple[str, str]]:
    """(niveau, message) : « ko » bloque la soumission, « warn » se relit."""
    f: list[tuple[str, str]] = []
    add = lambda ok, msg, bad, level="ko": f.append(("ok", msg) if ok else (level, bad))
    ev = s["editable_version"]
    if not ev:
        return [("ko", "no editable App Store version")]
    for locale, fields in s["app_info"].items():
        empty = [k for k, req in state_tool.APP_INFO_FIELDS if req and not fields.get(k)]
        add(not empty, f"{locale}: app information filled", f"{locale}: empty, required: {empty}")
    for locale in state_tool.absent(s):
        f.append(("ko", f"{locale}: not in App Store Connect yet, created only by a send (metadata apply:true)"))
    for locale in state_tool.without_version(s):
        f.append(("ko", f"{locale}: no texts in version {ev['version']} in that language"))
    if s.get("fiche_problem"):
        f.append(("warn", f"locales not compared with the repository: {s['fiche_problem']}"))
    for locale, fields in ev["localizations"].items():
        if locale in (s.get("fiche_locales") or []) and locale not in s["app_info"]:
            f.append(("ko", f"{locale}: no app information in that language (name, privacy policy URL)"))
        empty = [k for k, req in state_tool.VERSION_FIELDS if req and not fields.get(k)]
        add(not empty, f"{locale}: listing texts filled", f"{locale}: empty, required: {empty}")
        sets = s["screenshots"].get(locale, {})
        for device in cfg.get("devices") or ["iphone"]:
            good = any(sets.get(k) for k in REQUIRED_SHOTS[device])
            add(good, f"{locale}: {device} screenshots", f"{locale}: no {device} screenshot in a required size")
        stuck = [k for k, states in sets.items() if any(x != "COMPLETE" for x in states)]
        add(not stuck, f"{locale}: screenshots processed", f"{locale}: screenshots not processed or refused: {stuck}")
        words = fiches.risky(s["texts"].get(locale, ""), cfg["name"])
        add(
            not words,
            f"{locale}: no risky word",
            f"{locale}: words App Review may refuse (2.2, 2.3.10): {words}",
            "warn",
        )
    if not cfg.get("devices"):
        f.append(("warn", "app config has no 'devices': iPad screenshots not checked"))

    b = s["build"]
    if not b:
        f.append(("ko", f"no build attached to version {ev['version']}"))
    else:
        add(b["state"] == "VALID", f"build {b['number']} processed", f"build {b['number']}: {b['state']}")
        same = b["version"] == ev["version"]
        add(same, "build and listing versions match", f"build is {b['version']}, the listing {ev['version']}")
        add(b["encryption"] is not None, "export compliance answered", "export compliance unanswered on the build")

    c = s["compliance"]
    add(c.get("categories.primary"), f"category {c.get('categories.primary')}", "no primary category")
    add(c.get("app.contentRightsDeclaration"), "content rights declared", "content rights not declared")
    add(c.get("version.copyright"), "copyright filled", "copyright empty")
    # Une réponse nulle est une question sans réponse, sauf les champs facultatifs d'Apple.
    facultative = ("Override", "Url", "kidsAgeBand", "gracRating")
    unanswered = [
        k.split(".", 1)[1]
        for k, v in c.items()
        if k.startswith("ageRating.") and v is None and not any(x in k for x in facultative)
    ]
    add(
        not unanswered,
        f"age rating answered: {c.get('computed.ageRating')}",
        f"age rating questions unanswered: {unanswered}",
    )
    add(s["price_set"], "price set", "no price set (free is a price too)")
    add(s["availability_set"], "availability set", "countries and regions not set")
    add(c.get("computed.reviewContact"), "App Review contact filled", "App Review contact incomplete")
    add(c.get("review.notes"), "App Review notes filled", "App Review notes empty", "warn")
    if cfg.get("login") and not c.get("review.demoAccountRequired"):
        f.append(("warn", "the app has a login and no demo account: Apple asks for one (2.1); the operator's decision"))
    if c.get("version.releaseType") == "AFTER_APPROVAL":
        f.append(("warn", "release type AFTER_APPROVAL: the app goes live by itself once approved"))
    add(
        s["internal_testers"],
        f"internal TestFlight testers: {s['internal_testers']}",
        "no internal TestFlight tester",
        "warn",
    )
    return f + state_tool.site_findings(s)


def main() -> int:
    p = argparse.ArgumentParser(description="Read-only go / no-go report before an App Store submission.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--json", action="store_true", help="print the findings as JSON")
    fiches.add_locale_option(p)
    args = p.parse_args()
    if args.locale:
        fiches.known(args.locale)
    cfg, token = asc.load_app(args.app), asc.token_from_env()
    try:
        state = collect(asc.Asc(token, dry_run=True), cfg)
        found = findings(state_tool.select(state, args.locale) if args.locale else state, cfg)
    finally:
        token.close()
    blockers = [m for level, m in found if level == "ko"]
    if args.json:
        print(json.dumps({"findings": found, "by_hand": BY_HAND}, ensure_ascii=False, indent=1))
        return 1 if blockers else 0
    for level, msg in found:
        {"ok": asc.ok, "warn": asc.warn, "ko": lambda m: asc.ko(m, file=sys.stdout)}[level](msg)
    asc.info("not visible through the API, for the operator to confirm:")
    for line in BY_HAND:
        print("      [ ] " + line)
    if blockers:
        asc.ko(f"{len(blockers)} blocking point(s) before a submission", file=sys.stdout)
        return 1
    asc.ok("no blocking point seen through the API; the list above still has to be confirmed")
    return 0


if __name__ == "__main__":
    asc.run_main(main)
