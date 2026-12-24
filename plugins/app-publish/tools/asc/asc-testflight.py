#!/usr/bin/env python3
"""Suivi TestFlight après la promotion vers la branche TestFlight (Xcode Cloud archive, signe et envoie).

    asc-testflight.py <app> --commit <sha>                         # attend le build, lecture seule
    asc-testflight.py <app> --commit <sha> --what-to-test notes.txt --apply
                                                                    # + « What to Test » (fr-FR par défaut)

Étapes : build Xcode Cloud du commit (workflow `xcode_cloud.testflight_workflow` de la config) → traitement Apple
VALID → groupes qui l'ont reçu → « What to Test ». Sans --apply, rien n'est écrit (dry-run).
L'ajout à un groupe externe (revue bêta d'Apple) n'est pas fait ici : décision de l'opérateur, dans l'interface.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc


def set_what_to_test(client: asc.Asc, build_id: str, locale: str, text: str) -> None:
    locs = client.get_all(f"/v1/builds/{build_id}/betaBuildLocalizations")
    loc = next((x for x in locs if x["attributes"].get("locale") == locale), None)
    attrs = {"whatsNew": text[:4000]}
    if loc:
        client.request(
            "PATCH",
            f"/v1/betaBuildLocalizations/{loc['id']}",
            {"data": {"type": "betaBuildLocalizations", "id": loc["id"], "attributes": attrs}},
        )
    else:
        client.request(
            "POST",
            "/v1/betaBuildLocalizations",
            {
                "data": {
                    "type": "betaBuildLocalizations",
                    "attributes": {"locale": locale, **attrs},
                    "relationships": {"build": {"data": {"type": "builds", "id": build_id}}},
                }
            },
        )
    asc.ok(f"« What to Test » set ({locale})")


def add_to_internal_groups(client: asc.Asc, app: str, build_id: str) -> None:
    """Ajoute le build aux groupes internes seulement : un groupe externe déclenche la revue bêta d'Apple."""
    for g in client.get_all(f"/v1/apps/{app}/betaGroups"):
        if not g["attributes"].get("isInternalGroup"):
            continue
        if build_id in {b["id"] for b in client.get_all(f"/v1/betaGroups/{g['id']}/builds")}:
            continue
        body = {"data": [{"type": "builds", "id": build_id}]}
        client.request("POST", f"/v1/betaGroups/{g['id']}/relationships/builds", body)
        if not client.dry_run:
            asc.ok(f"added to internal group '{g['attributes'].get('name', '?')}'")


def report_groups(client: asc.Asc, app: str, build_id: str) -> None:
    """Groupes qui ont le build, et leurs testeurs (l'API refuse GET /v1/builds/{id}/betaGroups : on part du groupe)."""
    reached = False
    for g in client.get_all(f"/v1/apps/{app}/betaGroups"):
        name = g["attributes"].get("name", "?")
        if build_id not in {b["id"] for b in client.get_all(f"/v1/betaGroups/{g['id']}/builds")}:
            continue
        reached = True
        testers = len(client.get_all(f"/v1/betaGroups/{g['id']}/betaTesters"))
        if testers:
            asc.ok(f"in group '{name}': {testers} tester(s)")
        else:
            asc.warn(f"in group '{name}', which has no tester: nobody can install it until the operator adds one")
    if not reached:
        asc.warn("not listed in any TestFlight group yet: Xcode Cloud builds are added with --add-to-internal --apply")


def main() -> int:
    p = argparse.ArgumentParser(description="Follow a TestFlight build made by Xcode Cloud after a promotion.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--commit", required=True, help="full SHA of the promotion commit on the TestFlight branch")
    p.add_argument("--what-to-test", type=Path, help="text file for « What to Test »")
    p.add_argument("--locale", help="locale of « What to Test » (default: the app's primary_locale)")
    p.add_argument("--add-to-internal", action="store_true", help="with --apply: add the build to the internal groups")
    p.add_argument("--apply", action="store_true", help="write (default: dry-run)")
    p.add_argument("--timeout", type=float, default=100 * 60, help="max wait in seconds (default 100 min)")
    p.add_argument("--interval", type=float, default=60, help="polling interval in seconds")
    args = p.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit):
        raise asc.Fail("--commit must be a full commit SHA")
    cfg = asc.load_app(args.app)
    workflow = (cfg.get("xcode_cloud") or {}).get("testflight_workflow")
    text = args.what_to_test.read_text(encoding="utf-8").strip() if args.what_to_test else None

    token = asc.token_from_env()
    try:
        client = asc.Asc(token, dry_run=not args.apply)
        app = asc.app_id(client, cfg["bundle_id"])
        build = asc.wait_xcode_cloud_build(
            client, app, args.commit, workflow, args.timeout, args.interval, dry_run=False
        )
        if build is None:
            return 0
        if args.add_to_internal:
            add_to_internal_groups(client, app, build["id"])
        report_groups(client, app, build["id"])
        if text:
            set_what_to_test(client, build["id"], args.locale or cfg.get("primary_locale", "fr-FR"), text)
        if not args.apply:
            asc.info("dry-run: nothing written (pass --apply)")
    finally:
        token.close()
    return 0


if __name__ == "__main__":
    asc.run_main(main)
