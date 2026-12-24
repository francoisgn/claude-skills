#!/usr/bin/env python3
"""Soumission App Store après la promotion vers la branche App Store (Xcode Cloud archive, signe et envoie).
Version générique du scripts/release/asc-release.py de l'app de référence (Crédit Immo).

    asc-release.py <app> --commit <sha> --version 1.2.0 [--whats-new notes.txt]          # dry-run (défaut)
    asc-release.py <app> --commit <sha> --version 1.2.0 --whats-new notes.txt --submit   # soumet (opérateur)

Étapes : version App Store créée ou reprise (brouillon), type de mise en ligne → build Xcode Cloud du commit
(workflow `xcode_cloud.app_store_workflow`) attendu jusqu'à VALID → build rattaché → « Nouveautés » (sauf première
version) → soumission à la vérification d'Apple. Tout est vérifié avant la première écriture.

--submit demande une confirmation tapée (« submit <bundle id> <version> ») sauf --yes, réservé à un workflow CI
déclenché par la promotion (décision déjà prise par le merge).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import asc
import fiches


def prepare_version(
    client: asc.Asc, app: str, version: str, release_type: str, notes: str | None
) -> tuple[dict | None, bool]:
    """Version à soumettre (None = rien à faire) et « première publication »."""
    versions = client.get_all(f"/v1/apps/{app}/appStoreVersions", {"filter[platform]": "IOS", "limit": 200})
    first_release = not any(asc.version_state(v) in asc.LIVE for v in versions)
    for v in versions:
        if v["attributes"].get("versionString") != version:
            continue
        state = asc.version_state(v)
        if state in asc.LIVE:
            asc.warn(f"version {version} is already live: nothing to publish")
            return None, first_release
        if state not in asc.EDITABLE:
            asc.warn(f"version {version} is already submitted (state {state}): nothing to do")
            return None, first_release
    if notes is None and not first_release:
        raise asc.Fail(f"« Nouveautés » is required for an update: pass --whats-new for {version}")
    editable = [v for v in versions if asc.version_state(v) in asc.EDITABLE]
    attrs = {"versionString": version, "releaseType": release_type}
    if editable:
        v = editable[0]
        client.request(
            "PATCH",
            f"/v1/appStoreVersions/{v['id']}",
            {"data": {"type": "appStoreVersions", "id": v["id"], "attributes": attrs}},
        )
        asc.ok(f"App Store version {version} ready (reused draft, state {asc.version_state(v)})")
        return v, first_release
    created = client.request(
        "POST",
        "/v1/appStoreVersions",
        {
            "data": {
                "type": "appStoreVersions",
                "attributes": {"platform": "IOS", **attrs},
                "relationships": {"app": {"data": {"type": "apps", "id": app}}},
            }
        },
    )["data"]
    asc.ok(f"App Store version {version} created")
    return created, first_release


def notes_locales(client: asc.Asc, version_id: str, primary: str | None) -> list[dict]:
    """Locales où écrire les notes. App à une fiche (`primary` None) : toutes. Fiche en plusieurs langues : la locale
    principale seulement ; les autres viennent de leur fiche (lane `metadata`) et doivent déjà être remplies."""
    locs = client.get_all(f"/v1/appStoreVersions/{version_id}/appStoreVersionLocalizations")
    if primary is None:
        return locs
    mine = [x for x in locs if x["attributes"].get("locale") == primary]
    if not mine:
        raise asc.Fail(f"primary_locale {primary!r} is not a language of this version: « Nouveautés » not written")
    empty = sorted(
        x["attributes"].get("locale") or "?"
        for x in locs
        if x not in mine and not (x["attributes"].get("whatsNew") or "").strip()
    )
    if empty:
        raise asc.Fail(f"« Nouveautés » empty for {empty}: send their fiche (fastlane metadata), then run this again")
    return mine


def set_whats_new(client: asc.Asc, version_id: str, notes: str, primary: str | None = None) -> None:
    locs = notes_locales(client, version_id, primary)
    for loc in locs:
        client.request(
            "PATCH",
            f"/v1/appStoreVersionLocalizations/{loc['id']}",
            {"data": {"type": "appStoreVersionLocalizations", "id": loc["id"], "attributes": {"whatsNew": notes}}},
        )
        asc.ok(f"« Nouveautés » filled ({loc['attributes'].get('locale')})")


def submit(client: asc.Asc, app: str, version_id: str) -> None:
    subs = client.get_all(
        "/v1/reviewSubmissions",
        {"filter[app]": app, "filter[platform]": "IOS", "filter[state]": ",".join(sorted(asc.OPEN_SUBMISSION))},
    )
    if subs:
        sub_id = subs[0]["id"]
        asc.info(f"reusing open review submission {sub_id}")
    else:
        sub_id = client.request(
            "POST",
            "/v1/reviewSubmissions",
            {
                "data": {
                    "type": "reviewSubmissions",
                    "attributes": {"platform": "IOS"},
                    "relationships": {"app": {"data": {"type": "apps", "id": app}}},
                }
            },
        )["data"]["id"]
    try:
        client.request(
            "POST",
            "/v1/reviewSubmissionItems",
            {
                "data": {
                    "type": "reviewSubmissionItems",
                    "relationships": {
                        "reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub_id}},
                        "appStoreVersion": {"data": {"type": "appStoreVersions", "id": version_id}},
                    },
                }
            },
        )
    except asc.Fail as e:
        if "HTTP 409" not in str(e) or "already" not in str(e).lower():
            raise asc.Fail("App Store Connect refused the submission; fix the items below, then re-run:\n" + str(e))
        asc.info("version already in the submission")
    client.request(
        "PATCH",
        f"/v1/reviewSubmissions/{sub_id}",
        {"data": {"type": "reviewSubmissions", "id": sub_id, "attributes": {"submitted": True}}},
    )
    asc.ok("submitted for App Review")


def confirm(bundle: str, version: str) -> None:
    expected = f"submit {bundle} {version}"
    try:
        with open("/dev/tty", encoding="utf-8") as tty:
            print(f"Type « {expected} » to submit for App Review: ", end="", flush=True)
            answer = tty.readline().strip()
    except OSError:
        raise asc.Fail("no terminal for the confirmation: run it yourself, or pass --yes from CI") from None
    if answer != expected:
        raise asc.Fail("confirmation did not match: nothing submitted")


def main() -> int:
    p = argparse.ArgumentParser(description="Submit the Xcode Cloud build of a promotion commit to the App Store.")
    p.add_argument("app", help="app config key (~/.config/app-publish/apps/<key>.json)")
    p.add_argument("--commit", default=os.environ.get("GITHUB_SHA", ""), help="full SHA built by Xcode Cloud")
    p.add_argument("--version", required=True, help="marketing version (MARKETING_VERSION)")
    p.add_argument("--whats-new", type=Path, help="text file for « Nouveautés » (required for an update)")
    p.add_argument(
        "--release-type",
        default="MANUAL",
        choices=["AFTER_APPROVAL", "MANUAL"],
        help="MANUAL (default): the operator clicks « Publier »; AFTER_APPROVAL: live once approved",
    )
    p.add_argument("--submit", action="store_true", help="really submit (default: dry-run)")
    p.add_argument("--yes", action="store_true", help="skip the typed confirmation (CI on the promotion only)")
    p.add_argument("--timeout", type=float, default=100 * 60, help="max wait in seconds (default 100 min)")
    p.add_argument("--interval", type=float, default=60, help="polling interval in seconds")
    args = p.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit or ""):
        raise asc.Fail("--commit (or GITHUB_SHA) must be a full commit SHA")
    if not re.fullmatch(r"[0-9]+(\.[0-9]+){0,2}", args.version):
        raise asc.Fail("--version must look like 1.2.0")
    cfg = asc.load_app(args.app)
    notes = args.whats_new.read_text(encoding="utf-8").strip()[:4000] if args.whats_new else None
    workflow = (cfg.get("xcode_cloud") or {}).get("app_store_workflow")
    dry_run = not args.submit
    if args.submit and not args.yes:
        confirm(cfg["bundle_id"], args.version)

    token = asc.token_from_env()
    try:
        client = asc.Asc(token, dry_run)
        app = asc.app_id(client, cfg["bundle_id"])
        asc.ok(f"API key OK, {cfg['name']} ({cfg['bundle_id']})")
        version_obj, first_release = prepare_version(client, app, args.version, args.release_type, notes)
        if version_obj is None:
            return 0
        primary = (cfg.get("primary_locale") or "") if fiches.several(cfg) else None
        if primary is not None and notes and not first_release:  # avant l'attente du build, même à blanc
            if version_obj["id"] == "dry-run":
                asc.warn("version not created yet: « Nouveautés » of the other languages not checked")
            else:
                notes_locales(client, version_obj["id"], primary)
        build = asc.wait_xcode_cloud_build(client, app, args.commit, workflow, args.timeout, args.interval, dry_run)
        if build is None or dry_run:
            asc.ok("dry run finished: credentials, app, version and Xcode Cloud lookup are fine")
            return 0
        client.request(
            "PATCH",
            f"/v1/appStoreVersions/{version_obj['id']}/relationships/build",
            {"data": {"type": "builds", "id": build["id"]}},
        )
        asc.ok(f"build {build['attributes'].get('version')} attached to version {args.version}")
        if first_release:
            asc.info("first release: « Nouveautés » does not apply, skipped")
        elif notes:
            set_whats_new(client, version_obj["id"], notes, primary)
        submit(client, app, version_obj["id"])
    finally:
        token.close()
    when = "once Apple approves" if args.release_type == "AFTER_APPROVAL" else "when you click « Publier »"
    asc.ok(f"version {args.version} submitted; it goes live {when}")
    return 0


if __name__ == "__main__":
    asc.run_main(main)
