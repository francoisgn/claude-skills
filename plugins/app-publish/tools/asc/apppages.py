"""Pages publiques d'une app sur le site de l'opérateur (francois-g.com), dérivées du bloc `site` de la config d'app.

    "site": {"slug": "hfr", "base": "https://www.francois-g.com"}      # base : facultative, celle-ci par défaut

Trois URL, la forme exacte que le site sert en 200 (l'apex redirige vers www, un chemin sans / final redirige aussi) :
marketing `<base>/<slug>/`, support `<base>/<slug>/assistance/`, confidentialité `<base>/<slug>/confidentialite/`.
Elles vont dans la fiche (attributs de l'API App Store Connect) : `marketingUrl`, `supportUrl`, `privacyPolicyUrl`.
Les pages se construisent avec le skill `app-site-pages`. Bibliothèque standard uniquement ; aucune écriture réseau.
(Nom `apppages`, pas `site` : `site` est un module de la bibliothèque standard.)
"""

from __future__ import annotations

import http.client
import re
import urllib.error
import urllib.request
from collections.abc import Callable

DEFAULT_BASE = "https://www.francois-g.com"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# Langue des pages (le site les écrit en français) : seules les locales fr-* de la fiche les reçoivent.
PAGES_LANGUAGE = "fr"

# Attribut de la fiche → (section de fiche.json, sous-chemin de la page).
PAGES = {
    "marketingUrl": ("appStoreVersionLocalization", ""),
    "supportUrl": ("appStoreVersionLocalization", "assistance/"),
    "privacyPolicyUrl": ("appInfoLocalization", "confidentialite/"),
}


class NoSite(Exception):
    """La config d'app n'a pas de bloc `site` exploitable."""


def urls(cfg: dict) -> dict[str, str]:
    """Les trois URL de l'app, par attribut de fiche."""
    site = cfg.get("site")
    if site is None:
        raise NoSite(f'{cfg.get("name", "app")}: no \'site\' block in the app config (e.g. "site": {{"slug": "hfr"}})')
    if not isinstance(site, dict):
        raise NoSite('\'site\' must be an object, e.g. {"slug": "hfr"}')
    slug = str(site.get("slug") or "")
    if not SLUG.fullmatch(slug):
        raise NoSite(f"site.slug must be lowercase letters, digits and dashes (the pages' path): '{slug}'")
    base = str(site.get("base") or DEFAULT_BASE).rstrip("/")
    if not base.startswith("https://"):
        raise NoSite(f"site.base must be an https URL: {base}")
    return {attr: f"{base}/{slug}/{sub}" for attr, (_, sub) in PAGES.items()}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # un 301/302 reste un 301/302 : la fiche doit pointer l'URL finale


def http_status(url: str, timeout: float = 10) -> int:
    """Code HTTP de l'URL, sans suivre les redirections ; 0 si injoignable."""
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "app-publish-site-check"})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        e.close()
        return e.code
    except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError, ValueError):  # InvalidURL…
        return 0


def check(cfg: dict, status: Callable[[str], int] = http_status) -> dict[str, dict]:
    """Pour chaque attribut : l'URL attendue et son code HTTP."""
    return {attr: {"url": u, "status": status(u)} for attr, u in urls(cfg).items()}


def fill(fiche: dict, checked: dict[str, dict], force: bool = False) -> tuple[dict, list[str], list[str]]:
    """Écrit dans la fiche les URL qui répondent 200 (une URL n'entre dans la fiche qu'en ligne).

    Un champ vide est rempli ; un champ qui pointe ailleurs est gardé et signalé, sauf `force`. Rend la fiche, les
    changements (« attr: ancien -> nouveau ») et les conflits laissés en place.
    """
    changed: list[str] = []
    kept: list[str] = []
    for attr, (section, _) in PAGES.items():
        c = checked.get(attr)
        if not c or c["status"] != 200:
            continue
        if not isinstance(fiche.get(section), dict):
            fiche[section] = {}
        values = fiche[section]
        have = (values.get(attr) or "").strip()
        if have == c["url"]:
            continue
        if have and not force:
            kept.append(f"{attr}: kept {have} (the page is {c['url']}; --force to replace)")
            continue
        values[attr] = c["url"]
        changed.append(f"{attr}: {have or '(empty)'} -> {c['url']}")
    return fiche, changed, kept


def same_language(locale: str | None) -> bool:
    """La locale (fiche ou App Store Connect) est-elle celle des pages ?"""
    return (locale or "").lower().split("-")[0] == PAGES_LANGUAGE


def mismatches(fiche: dict, checked: dict[str, dict]) -> list[str]:
    """Attributs de la fiche qui ne pointent pas la page attendue (vides compris)."""
    out = []
    for attr, (section, _) in PAGES.items():
        have = ((fiche.get(section) or {}).get(attr) or "").strip()
        if have != checked[attr]["url"]:
            out.append(f"{section}.{attr}: '{have or '(empty)'}', expected {checked[attr]['url']}")
    return out
