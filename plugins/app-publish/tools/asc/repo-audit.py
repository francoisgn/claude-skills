#!/usr/bin/env python3
"""Audit d'un dépôt d'app iOS avant de le brancher sur app-publish : lecture seule, sans réseau ni xcodebuild.

    repo-audit.py <dépôt> [--json]                 # constats : 🟢 ok, 🟠 warn, 🔴 ko
    repo-audit.py <dépôt> --draft-config           # brouillon de config d'app (JSON) sur la sortie standard

Lit seulement les fichiers suivis par git. Un constat est un indice à vérifier dans le code, pas une preuve : la
lecture est statique (expressions régulières), un réglage venu d'un .xcconfig ou d'un script peut lui échapper.
Aucune valeur de fichier de secrets n'est affichée. Sortie en anglais.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiches as listings
import ui

SETTINGS = (
    "PRODUCT_BUNDLE_IDENTIFIER",
    "MARKETING_VERSION",
    "IPHONEOS_DEPLOYMENT_TARGET",
    "DEVELOPMENT_TEAM",
    "TARGETED_DEVICE_FAMILY",
    "ASSETCATALOG_COMPILER_APPICON_NAME",
)
# API à motif obligatoire (NSPrivacyAccessedAPICategory…) : ce qui les trahit dans le code Swift.
REASON_APIS = {
    "UserDefaults": r"\bUserDefaults\b|@AppStorage",
    "FileTimestamp": r"\.creationDate\b|\.modificationDate\b|contentModificationDateKey|creationDateKey",
    "SystemBootTime": r"systemUptime|mach_absolute_time",
    "DiskSpace": r"volumeAvailableCapacity|systemFreeSize",
}
# Fonctions qui changent les réponses de conformité (âge, confidentialité, revue).
SIGNALS = {
    "in-app browser (unrestricted web access)": r"SFSafariViewController|WKWebView",
    "sign-in": r"(?i)\b(log[iI]n|sign[iI]n)(View|Screen|Model|Service|Flow)",
    "account creation": r"(?i)create[A-Z_]?account|sign[uU]p(View|Screen|Model)",
    "in-app purchase": r"\bStoreKit\b|Product\.products",
    "location": r"CLLocationManager|CLLocationUpdate",
    "tracking": r"ATTrackingManager",
    "push notifications": r"registerForRemoteNotifications",
    "Sign in with Apple": r"ASAuthorizationAppleIDProvider|SignInWithAppleButton",
    "health data": r"\bHKHealthStore\b",
}
# Algorithmes que le système ne fournit pas : embarqués dans l'app, ils changent la réponse d'export (déclaration
# française pour une distribution en France, page « Export compliance documentation for encryption » d'Apple).
OWN_CRYPTO = (
    r"\b(?:struct|enum|class|func)\s+\w*(Argon2|ChaCha20|Salsa20|Twofish|Serpent|BLAKE2|BLAKE3|[Ss]crypt|OpenSSL)"
)
SECRET_FILE = re.compile(r"(^|/)(Secrets?\.xcconfig|\.env|.*\.p8|.*\.p12|.*\.mobileprovision)$", re.IGNORECASE)


def clean_env() -> dict[str, str]:
    """Environnement sans les variables qui désignent un dépôt : dans un hook git, GIT_DIR et GIT_INDEX_FILE
    l'emportent sur `git -C <dépôt>` et feraient lire (ou écrire) le dépôt du hook. GIT_CONFIG_* est gardé."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_") or k.startswith(("GIT_CONFIG", "GIT_SSH"))}


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    cmd = ["git", "-C", str(repo), *args]
    return subprocess.run(cmd, capture_output=True, check=False, timeout=60, env=clean_env())


def tracked(repo: Path) -> list[str]:
    out = git(repo, "ls-files", "-z")
    if out.returncode != 0:
        raise SystemExit(f"{repo} is not a git repository")
    return [f for f in out.stdout.decode("utf-8", "replace").split("\0") if f]


def branches(repo: Path) -> list[str]:
    out = git(repo, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes/origin")
    names = {re.sub(r"^refs/(heads|remotes/origin)/", "", r) for r in out.stdout.decode().split()}
    return sorted(names - {"HEAD"})


def behind(repo: Path) -> int | None:
    """Commits de retard sur la branche suivie (références locales, sans réseau) ; None sans branche suivie."""
    out = git(repo, "rev-list", "--count", "HEAD..@{upstream}")
    return int(out.stdout) if out.returncode == 0 else None


def resolve(value: str, variables: dict[str, str]) -> str:
    """Remplace $(VAR) par sa valeur lue dans les .xcconfig suivis ; laisse $(VAR) si elle est inconnue."""
    return re.sub(r"\$\((\w+)\)", lambda m: variables.get(m.group(1), m.group(0)), value)


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def settings(pbxproj: str) -> dict[str, list[str]]:
    """Valeurs distinctes de chaque réglage, dans l'ordre d'apparition."""
    out = {}
    for key in SETTINGS:
        found = re.findall(rf'^\s*"?{key}(?:\[[^\]]*\])?"?\s*=\s*"?([^";]+)"?;', pbxproj, re.MULTILINE)
        out[key] = list(dict.fromkeys(v.strip() for v in found if v.strip()))
    return out


def app_ids(ids: list[str]) -> list[str]:
    """Identifiants d'app : sans les tests ni les extensions (préfixées par l'identifiant de l'app)."""
    kept = [b for b in ids if "test" not in b.lower()]
    return [b for b in kept if not any(b != o and b.startswith(o + ".") for o in kept)]


def audit(repo: Path) -> dict:
    files = tracked(repo)
    f: list[tuple[str, str, str]] = []  # (niveau, sujet, message)
    projects = sorted({m.group(1) for x in files if (m := re.match(r"(.*?\.xcodeproj)/project\.pbxproj$", x))})
    if not projects:
        f.append(("ko", "project", "no tracked .xcodeproj (generated project? commit it or generate it in ci_scripts)"))
    pbx = "\n".join(read(repo / p / "project.pbxproj") for p in projects)
    xcconfig = "\n".join(read(repo / x) for x in files if x.endswith(".xcconfig") and not SECRET_FILE.search(x))
    variables = dict(re.findall(r"^\s*(\w+)\s*=\s*(.*?)\s*(?://.*)?$", xcconfig, re.MULTILINE))
    st = {k: [resolve(v, variables) for v in vals] for k, vals in settings(pbx).items()}
    for key in SETTINGS:  # réglage posé seulement dans un .xcconfig
        if not st[key] and variables.get(key):
            st[key] = [resolve(variables[key], variables)]
    late = behind(repo)
    if late:
        f.append(("ko", "clone", f"{late} commit(s) behind its upstream: audit an up-to-date checkout, not this one"))
    elif late is None:
        f.append(("warn", "clone", "no upstream branch: check that this checkout is the current integration branch"))
    schemes = sorted({m.group(1) for x in files if (m := re.search(r"xcshareddata/xcschemes/(.+)\.xcscheme$", x))})
    swift = [x for x in files if x.endswith(".swift") and not re.search(r"(^|/)[^/]*Tests?/", x)]
    code = {x: read(repo / x) for x in swift}
    plists = "\n".join(
        read(repo / x) for x in files if x.endswith(("Info.plist", ".xcconfig")) and not SECRET_FILE.search(x)
    )
    config = pbx + "\n" + plists

    if projects:
        f.append(("ok", "project", ", ".join(projects)))
        ids = app_ids(st["PRODUCT_BUNDLE_IDENTIFIER"])
        f.append(("ok" if len(ids) == 1 else "warn", "bundle id", ", ".join(ids) or "not in the project file"))
        f.append(
            ("ok" if schemes else "ko", "shared schemes", ", ".join(schemes) or "none: Xcode Cloud needs a shared one")
        )
        versions = st["MARKETING_VERSION"]
        f.append(
            ("ok" if len(versions) == 1 else "warn", "version", ", ".join(versions) or "MARKETING_VERSION not found")
        )
        low = [t for t in st["IPHONEOS_DEPLOYMENT_TARGET"] if re.match(r"\d+", t) and int(t.split(".")[0]) < 13]
        f.append(("ko" if low else "ok", "minimum iOS", ", ".join(st["IPHONEOS_DEPLOYMENT_TARGET"]) or "not found"))
        family = ",".join(st["TARGETED_DEVICE_FAMILY"])
        f.append(
            ("ok", "devices", "iPhone and iPad (iPad 13-inch screenshots required)" if "2" in family else "iPhone only")
        )
        if "ITSAppUsesNonExemptEncryption" in config:
            f.append(("ok", "export compliance", "ITSAppUsesNonExemptEncryption is set"))
        else:
            f.append(
                ("ko", "export compliance", "ITSAppUsesNonExemptEncryption not set: every build waits for an answer")
            )
        icons = [i for i in st["ASSETCATALOG_COMPILER_APPICON_NAME"]]
        f.append(
            ("ok" if icons else "warn", "app icon", ", ".join(icons) or "no primary icon name in the project file")
        )

    # Confidentialité : manifeste, motifs d'API, textes d'autorisation.
    manifests = [x for x in files if x.endswith("PrivacyInfo.xcprivacy")]
    manifest = "\n".join(read(repo / x) for x in manifests)
    used = [name for name, rx in REASON_APIS.items() if any(re.search(rx, t) for t in code.values())]
    missing = [n for n in used if f"NSPrivacyAccessedAPICategory{n}" not in manifest]
    if not manifests:
        f.append(
            (
                "ko",
                "privacy manifest",
                "no PrivacyInfo.xcprivacy" + (f"; required-reason APIs used: {used}" if used else ""),
            )
        )
    elif missing:
        f.append(("ko", "privacy manifest", f"required-reason APIs used but not declared: {missing}"))
    else:
        f.append(("ok", "privacy manifest", ", ".join(manifests)))
    usages = re.findall(r'(NS\w+UsageDescription)"?\s*(?:=\s*"?([^";\n]+)|</key>\s*<string>([^<]*))', config)
    for key, a, b in dict.fromkeys(usages):
        text = (a or b).strip()
        level = "warn" if len(text) < 25 else "ok"
        f.append(
            (level, "purpose string", f"{key}: « {text} »" + (" (too vague for 5.1.1(ii)?)" if level == "warn" else ""))
        )
    if not any(
        re.search(r"privacy|confidentialit", t, re.IGNORECASE) and re.search(r"https://", t) for t in code.values()
    ):
        f.append(("ko", "privacy policy link", "no privacy policy link seen in the app code (guideline 5.1.1(i))"))

    signals = {}
    for name, rx in SIGNALS.items():
        hits = [x for x, t in code.items() if re.search(rx, t)]
        if hits:
            signals[name] = hits[:3]
            f.append(("warn", "to declare or check", f"{name}: {', '.join(hits[:3])}"))
    crypto = sorted({m for t in code.values() for m in re.findall(OWN_CRYPTO, t)})
    if crypto:
        f.append(
            (
                "warn",
                "encryption",
                f"algorithms shipped with the app: {', '.join(crypto)}; export documents may be needed",
            )
        )
    hosts = sorted({h for t in code.values() for h in re.findall(r'"https://([A-Za-z0-9.-]+\.[a-z]{2,})', t)})
    if hosts:
        f.append(("warn", "hosts in the code", ", ".join(hosts[:25]) + (" …" if len(hosts) > 25 else "")))

    # CI et branches.
    ci = [x for x in files if re.search(r"(^|/)ci_scripts/ci_(post_clone|pre_xcodebuild|post_xcodebuild)\.sh$", x)]
    for x in ci:
        ok = os.access(repo / x, os.X_OK) and read(repo / x).startswith("#!")
        f.append(("ok" if ok else "ko", "Xcode Cloud script", x + ("" if ok else ": needs a shebang and chmod +x")))
    ignore = "\n".join(read(repo / x) for x in files if x.endswith(".gitignore"))
    if "xcconfig" in ignore and not ci:
        f.append(
            (
                "warn",
                "Xcode Cloud script",
                "a git-ignored .xcconfig but no ci_scripts: the cloud build lacks those values",
            )
        )
    if projects and not any(x.endswith("Package.resolved") for x in files) and "XCRemoteSwiftPackageReference" in pbx:
        f.append(("ko", "dependencies", "remote Swift packages without a tracked Package.resolved: Xcode Cloud fails"))
    leaked = [x for x in files if SECRET_FILE.search(x)]
    if leaked:
        f.append(("ko", "secrets", f"tracked files that look like secrets (content not shown): {leaked}"))
    br = branches(repo)
    f.append(("ok" if len(br) > 1 else "warn", "branches", ", ".join(br[:12]) + (" …" if len(br) > 12 else "")))
    rules = [x for x in ("AGENTS.md", "CLAUDE.md", "docs/DELIVERY.md") if x in files]
    f.append(("ok" if rules else "warn", "repository rules", ", ".join(rules) or "no AGENTS.md / CLAUDE.md"))
    names = {"fiche.json"} | {f"fiche.{loc}.json" for loc in listings.LOCALES}
    fiches = [x for x in files if Path(x).name in names]
    f.append(("ok" if fiches else "warn", "listing file", ", ".join(fiches) or "no fiche.json yet"))
    # Un fichier par locale : la config prend le motif, pas un des fichiers.
    listing = next((x for x in fiches if Path(x).name == "fiche.json"), None)
    if fiches and not listing:
        listing = str(Path(fiches[0]).with_name(f"fiche.{listings.MARK}.json"))
    return {
        "findings": [{"level": a, "topic": b, "message": c} for a, b, c in f],
        "projects": projects,
        "schemes": schemes,
        "settings": st,
        "branches": br,
        "signals": signals,
        "fiche": listing,
    }


def draft_config(repo: Path, a: dict) -> dict:
    """Brouillon : ce qui est ambigu ou inconnu reste null, à remplir après lecture ou réponse de l'opérateur."""

    def only(values: list[str]):
        return values[0] if len(values) == 1 else None

    st = a["settings"]
    return {
        "name": None,
        "bundle_id": only(app_ids(st["PRODUCT_BUNDLE_IDENTIFIER"])),
        "team_id": only(st["DEVELOPMENT_TEAM"]),
        "asc_app_id": None,
        "repo": None,
        "local_path": str(repo),
        "project": only(a["projects"]),
        "scheme": only(a["schemes"]),
        "configuration": None,
        "primary_locale": None,
        "devices": ["iphone", "ipad"] if "2" in ",".join(st["TARGETED_DEVICE_FAMILY"]) else ["iphone"],
        "login": "sign-in" in a["signals"],
        "fiche": a["fiche"] or "docs/app-store/fiche.json",
        "compliance": "docs/app-store/compliance.json",
        "site": {"slug": None},
        "branches": {"integration": None, "testflight": None, "app_store": None},
        "xcode_cloud": {"testflight_workflow": None, "app_store_workflow": None},
        "allow_provisioning_updates": False,
    }


def main() -> int:
    p = argparse.ArgumentParser(description="Read-only audit of an iOS app repository before publishing it.")
    p.add_argument("repo", type=Path)
    p.add_argument("--json", action="store_true", help="print JSON instead of the report")
    p.add_argument("--draft-config", action="store_true", help="print a draft app config (unknown values are null)")
    args = p.parse_args()
    repo = args.repo.expanduser().resolve()
    result = audit(repo)
    if args.draft_config:
        print(json.dumps(draft_config(repo, result), indent=2, ensure_ascii=False))
        return 0
    if args.json:
        print(json.dumps(result, indent=1, ensure_ascii=False))
        return 0
    for x in result["findings"]:
        {"ok": ui.ok, "warn": ui.warn, "ko": ui.ko}[x["level"]](f"{x['topic']}: {x['message']}")
    ui.info("static reading of the tracked files: check each finding in the code before acting on it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
