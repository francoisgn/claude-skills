"""Pages publiques d'une app sur le site de l'opérateur (francois-g.com), dérivées du bloc `site` de la config d'app.

    "site": {"slug": "hfr", "base": "https://www.francois-g.com"}      # base : facultative, celle-ci par défaut

Site dans une seule langue, le français (défaut) : trois URL, la forme exacte que le site sert en 200 (l'apex redirige vers www, un chemin sans / final redirige aussi) :
marketing `<base>/<slug>/`, support `<base>/<slug>/assistance/`, confidentialité `<base>/<slug>/confidentialite/`.
Elles vont dans la fiche (attributs de l'API App Store Connect) : `marketingUrl`, `supportUrl`, `privacyPolicyUrl`.

Site en plusieurs langues, avec ses propres sous-chemins :

    "site": {"slug": "kadbix", "paths": {"support": "support/", "privacy": "privacy/"},
             "languages": {"en": "", "fr": "fr/", "zh-Hans": "zh-hans/"}}

`languages` : langue de la locale → dossier sous /<slug>/ (« » = la racine, la langue par défaut). Une locale prend sa
clé exacte (pt-BR), sinon celle de sa langue (es-MX → es) ; zh-Hant ne prend jamais les pages zh-Hans.
Les pages se construisent avec le skill `app-site-pages`. Bibliothèque standard uniquement ; aucune écriture réseau.
(Nom `apppages`, pas `site` : `site` est un module de la bibliothèque standard.)
"""

from __future__ import annotations

import http.client
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiches

DEFAULT_BASE = "https://www.francois-g.com"
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PATH = re.compile(SLUG.pattern + "/?")
# Sans `languages`, les pages sont en français, à la racine du slug : seules les locales fr-* de la fiche les reçoivent.
DEFAULT_LANGUAGES = {"fr": ""}
DEFAULT_PATHS = {"support": "assistance/", "privacy": "confidentialite/"}

# Attribut de la fiche → (section de fiche.json, page : clé de `paths`, ou None pour la présentation).
PAGES = {
    "marketingUrl": ("appStoreVersionLocalization", None),
    "supportUrl": ("appStoreVersionLocalization", "support"),
    "privacyPolicyUrl": ("appInfoLocalization", "privacy"),
}


class NoSite(Exception):
    """La config d'app n'a pas de bloc `site` exploitable."""


def _site(cfg: dict) -> dict:
    site = cfg.get("site")
    if site is None:
        raise NoSite(f'{cfg.get("name", "app")}: no \'site\' block in the app config (e.g. "site": {{"slug": "hfr"}})')
    if not isinstance(site, dict):
        raise NoSite('\'site\' must be an object, e.g. {"slug": "hfr"}')
    return site


def _folder(value, field: str, empty: bool = False) -> str:
    """Un seul segment de chemin, avec son « / » final."""
    if empty and value == "":
        return ""
    if not isinstance(value, str) or not PATH.fullmatch(value):
        raise NoSite(f"{field} must be one path segment such as 'support/': {value!r}")
    return value.rstrip("/") + "/"


def languages(cfg: dict) -> dict[str, str]:
    """{langue: dossier} des pages de l'app."""
    site = _site(cfg)
    if "languages" not in site:
        return DEFAULT_LANGUAGES
    given = site["languages"]
    if not isinstance(given, dict) or not given:
        raise NoSite('site.languages must map a language to its folder, e.g. {"en": "", "fr": "fr/"}')
    for lang in given:
        if not any(match(loc, [lang]) for loc in fiches.LOCALES):
            raise NoSite(f"site.languages: '{lang}' is not the language of any App Store locale")
    out = {lang: _folder(v, f"site.languages.{lang}", empty=True) for lang, v in given.items()}
    if len(set(out.values())) != len(out):
        raise NoSite("site.languages: two languages share a folder")
    return out


def default_language(cfg: dict) -> str:
    """Langue des pages à la racine du slug, sinon la première déclarée."""
    langs = languages(cfg)
    return next((lang for lang, folder in langs.items() if not folder), next(iter(langs)))


def match(locale: str | None, langs) -> str | None:
    """Clé de `langs` qui convient à la locale : la locale exacte, sinon sa langue ; None si aucune."""
    by_lower = {lang.lower(): lang for lang in langs}
    parts = (locale or "").lower().split("-")
    return next((by_lower[k] for k in ("-".join(parts), parts[0]) if k in by_lower), None)


def language_of(cfg: dict, locale: str | None) -> str | None:
    """Langue des pages données à cette locale (fiche ou App Store Connect), None si le site ne l'a pas."""
    return match(locale, languages(cfg))


def urls(cfg: dict, language: str | None = None) -> dict[str, str]:
    """Les trois URL de l'app dans une langue (défaut : celle de la racine), par attribut de fiche."""
    site = _site(cfg)
    slug = str(site.get("slug") or "")
    if not SLUG.fullmatch(slug):
        raise NoSite(f"site.slug must be lowercase letters, digits and dashes (the pages' path): '{slug}'")
    base = str(site.get("base") or DEFAULT_BASE).rstrip("/")
    if not base.startswith("https://"):
        raise NoSite(f"site.base must be an https URL: {base}")
    given = site.get("paths", {})
    if not isinstance(given, dict) or set(given) - set(DEFAULT_PATHS):
        raise NoSite(f"site.paths takes only {sorted(DEFAULT_PATHS)}")
    paths = {k: _folder(v, f"site.paths.{k}") for k, v in (DEFAULT_PATHS | given).items()}
    folders = languages(cfg)
    taken = [*paths.values(), *(f for f in folders.values() if f)]
    if len(set(taken)) != len(taken):
        raise NoSite("site: a page or a language folder is used twice")
    root = f"{base}/{slug}/{folders[language or default_language(cfg)]}"
    return {attr: root + (paths[page] if page else "") for attr, (_, page) in PAGES.items()}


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


def check(cfg: dict, status: Callable[[str], int] | None = None, language: str | None = None) -> dict[str, dict]:
    """Pour chaque attribut : l'URL attendue (dans une langue) et son code HTTP."""
    status = status or http_status
    return {attr: {"url": u, "status": status(u)} for attr, u in urls(cfg, language).items()}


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


def mismatches(fiche: dict, checked: dict[str, dict]) -> list[str]:
    """Attributs de la fiche qui ne pointent pas la page attendue (vides compris)."""
    out = []
    for attr, (section, _) in PAGES.items():
        have = ((fiche.get(section) or {}).get(attr) or "").strip()
        if have != checked[attr]["url"]:
            out.append(f"{section}.{attr}: '{have or '(empty)'}', expected {checked[attr]['url']}")
    return out
