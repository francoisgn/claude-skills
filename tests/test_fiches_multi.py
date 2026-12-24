"""Tests sans réseau d'une fiche en plusieurs langues : fichiers par locale, contrôles entre locales, pages du site par
langue, garde contre l'écrasement par locale, lanes fastlane (deliver et sh remplacés par des bouchons)."""

import contextlib
import copy
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "plugins/app-publish"
ASC_DIR = ROOT / "tools/asc"
sys.path.insert(0, str(ASC_DIR))


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ASC_DIR / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


import apppages
import asc
import fiches

fiche_check = _load("fiche_check", "fiche-check.py")
fiche_diff = _load("fiche_diff", "fiche-diff.py")
site_pages = _load("site_pages", "site-pages.py")
asc_state = _load("asc_state", "asc-state.py")
preflight = _load("asc_preflight", "asc-preflight.py")
release = _load("asc_release", "asc-release.py")

BASE = "https://www.francois-g.com/kadbix/"
FOLDERS = {"en-US": "", "fr-FR": "fr/", "es-ES": "es/", "zh-Hans": "zh-hans/", "ar-SA": "ar/"}
KADBIX = {
    "name": "Kadbix",
    "bundle_id": "app.kadbix",
    "team_id": "T",
    "primary_locale": "en-US",
    "fiche": "docs/app-store/fiche.<locale>.json",
    "site": {
        "slug": "kadbix",
        "paths": {"support": "support/", "privacy": "privacy/"},
        "languages": {"en": "", "fr": "fr/", "es": "es/", "zh-Hans": "zh-hans/", "ar": "ar/"},
    },
}
TEXTS = {
    "en-US": ("Offline password vault", "Your passwords, on your device.", "password,vault,offline"),
    "fr-FR": ("Coffre de mots de passe", "Vos mots de passe, sur votre appareil.", "coffre,secret,trousseau"),
    "es-ES": ("Gestor de claves", "Tus claves, en tu dispositivo.", "claves,seguridad,llavero"),
    "zh-Hans": ("离线密码管理器", "您的密码只保存在您的设备上。", "密码,安全,离线,保险库"),
    "ar-SA": ("خزنة كلمات المرور", "كلمات مرورك على جهازك فقط.", "كلمات,مرور,خزنة"),
}


def fiche(locale: str) -> dict:
    subtitle, description, keywords = TEXTS[locale]
    url = BASE + FOLDERS[locale]
    return {
        "version": "1.0",
        "locale": locale,
        "appInfoLocalization": {"name": "Kadbix", "subtitle": subtitle, "privacyPolicyUrl": url + "privacy/"},
        "appStoreVersionLocalization": {
            "description": description,
            "keywords": keywords,
            "promotionalText": "",
            "whatsNew": "",
            "supportUrl": url + "support/",
            "marketingUrl": url,
        },
    }


def quiet(func, *args, **kwargs):
    """(résultat, sortie) sans rien afficher."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        result = func(*args, **kwargs)
    return result, out.getvalue()


class Folder(unittest.TestCase):
    """Un dossier de travail avec les cinq fiches de Kadbix et sa config d'app."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.listing = self.dir / "docs/app-store"
        self.listing.mkdir(parents=True)
        self.pattern = self.listing / "fiche.<locale>.json"
        for locale in TEXTS:
            self.write(locale, fiche(locale))
        self.config = self.dir / "kadbix.json"
        self.config.write_text(json.dumps({**KADBIX, "local_path": str(self.dir)}), encoding="utf-8")

    def path(self, locale):
        return self.listing / f"fiche.{locale}.json"

    def write(self, locale, data):
        self.path(locale).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def edit(self, locale, section, **values):
        data = json.loads(self.path(locale).read_text(encoding="utf-8"))
        data[section].update(values)
        self.write(locale, data)

    def run_tool(self, module, *args):
        with unittest.mock.patch.object(sys, "argv", ["tool", *map(str, args)]):
            return quiet(module.main)


class FichesTests(Folder):
    def test_a_file_a_folder_and_a_pattern_are_read(self):
        self.assertEqual(list(fiches.load(self.path("es-ES"))), ["es-ES"])
        for spec in (self.listing, self.pattern):
            self.assertEqual(sorted(fiches.load(spec)), sorted(TEXTS))
        self.assertEqual(list(fiches.load(self.pattern, "zh-Hans")), ["zh-Hans"])

    def test_other_files_of_the_folder_are_ignored(self):
        (self.listing / "compliance.json").write_text("{}")
        self.assertEqual(len(fiches.load(self.listing)), 5)

    def test_one_file_without_a_locale_in_its_name_is_still_a_fiche(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "fiche.json").write_text(json.dumps(fiche("fr-FR")))
            self.assertEqual(list(fiches.load(Path(tmp))), ["fr-FR"])

    def test_bad_sets_are_refused(self):
        def wrong_name():
            self.path("es-ES").rename(self.path("en-UK"))

        def wrong_locale():
            self.write("es-ES", fiche("fr-FR"))

        def both():
            (self.listing / "fiche.json").write_text(json.dumps(fiche("fr-FR")))

        def broken():
            self.path("es-ES").write_text("{")

        for change, spec in ((wrong_name, self.pattern), (wrong_locale, self.pattern), (broken, self.listing)):
            with self.subTest(change.__name__):
                saved = {loc: self.path(loc).read_text(encoding="utf-8") for loc in TEXTS}
                change()
                with self.assertRaises(asc.Fail):
                    fiches.load(spec)
                for p in self.listing.glob("*.json"):
                    p.unlink()
                for loc, text in saved.items():
                    self.path(loc).write_text(text, encoding="utf-8")
        both()
        with self.assertRaises(asc.Fail):
            fiches.load(self.listing)

    def test_nothing_found_or_an_absent_locale_is_an_error(self):
        with self.assertRaises(asc.Fail):
            fiches.load(self.dir / "none.<locale>.json")
        with self.assertRaises(asc.Fail):
            fiches.load(self.pattern, "de-DE")

    def test_apple_locale_codes(self):
        self.assertEqual(len(fiches.LOCALES), 50)
        for good in ("en-US", "fr-FR", "es-ES", "zh-Hans", "ar-SA", "ja", "bn-BD"):
            self.assertIn(good, fiches.LOCALES)
        for bad in ("fr", "zh-CN", "zh-hans", "en-UK", "ar"):
            self.assertNotIn(bad, fiches.LOCALES)

    def test_expected_locales_only_for_a_config_with_one_file_per_locale(self):
        cfg = json.loads(self.config.read_text(encoding="utf-8"))
        self.assertEqual(fiches.expected(cfg), (sorted(TEXTS), None))
        self.assertIsNone(fiches.expected({**cfg, "fiche": "docs/app-store/fiche.json"}))
        self.assertIsNone(fiches.expected({"name": "x"}))

    def test_an_unreadable_set_is_said_not_ignored(self):
        cfg = json.loads(self.config.read_text(encoding="utf-8"))
        for bad in ({"local_path": str(self.dir / "gone")}, {"local_path": None}, {"fiche": "docs/gone"}):
            locales, problem = fiches.expected({**cfg, **bad})
            self.assertEqual(locales, [])
            self.assertTrue(problem)
        self.path("fr-FR").rename(self.path("fr"))
        self.assertIn("fiche.fr.json", fiches.expected(cfg)[1])

    def test_a_folder_with_one_fiche_gives_its_locale(self):
        for locale in TEXTS:
            self.path(locale).unlink()
        (self.listing / "fiche.json").write_text(json.dumps(fiche("fr-FR")))
        cfg = {"fiche": "docs/app-store", "local_path": str(self.dir)}
        self.assertEqual(fiches.expected(cfg), (["fr-FR"], None))


class CheckTests(Folder):
    def check(self, *args):
        return self.run_tool(fiche_check, *args)

    def test_five_complete_locales_pass_with_and_without_the_app(self):
        for args in ((self.pattern,), (self.listing, "--app", self.config)):
            code, out = self.check(*args)
            self.assertEqual(code, 0, out)
            self.assertNotIn("warn", out)

    def test_an_unknown_locale_is_refused_in_a_single_file(self):
        self.assertTrue(any("locale" in e for e in quiet(fiche_check.check, {**fiche("fr-FR"), "locale": "fr"})[0]))

    def test_two_character_chinese_keywords_raise_no_warning_but_latin_ones_do(self):
        _, out = quiet(fiche_check.check, fiche("zh-Hans"))
        self.assertNotIn("two characters", out)
        data = fiche("zh-Hans")
        data["appStoreVersionLocalization"]["keywords"] = "密码,pc,锁"
        _, out = quiet(fiche_check.check, data)
        self.assertIn("'pc'", out)
        self.assertIn("'锁'", out)
        self.assertNotIn("密码", out)

    def test_chinese_keywords_weigh_three_bytes_each(self):
        data = fiche("zh-Hans")
        data["appStoreVersionLocalization"]["keywords"] = "密" * 33
        self.assertEqual(quiet(fiche_check.check, data)[0], [])
        data["appStoreVersionLocalization"]["keywords"] = "密" * 34
        self.assertTrue(any("102 bytes" in e for e in quiet(fiche_check.check, data)[0]))

    def test_the_wrong_comma_is_a_warning(self):
        for locale, keywords in (("zh-Hans", "密码，安全"), ("ar-SA", "كلمات، خزنة")):
            data = fiche(locale)
            data["appStoreVersionLocalization"]["keywords"] = keywords
            self.assertIn("comma", quiet(fiche_check.check, data)[1])

    def test_beta_wording_is_seen_in_the_other_languages(self):
        for locale, text in (("zh-Hans", "这是beta版"), ("zh-Hans", "测试版"), ("es-ES", "versión de prueba")):
            data = fiche(locale)
            data["appStoreVersionLocalization"]["description"] = text
            self.assertIn("App Review may refuse", quiet(fiche_check.check, data)[1], text)

    def consistency_error(self, text, *args):
        code, out = self.check(self.pattern, *args)
        self.assertEqual(code, 1, out)
        self.assertIn(text, out)
        return out

    def test_versions_must_match(self):
        self.write("es-ES", {**fiche("es-ES"), "version": "1.1"})
        self.assertIn("es-ES", self.consistency_error("version"))

    def test_a_required_field_missing_in_one_locale_names_the_locale(self):
        self.edit("ar-SA", "appStoreVersionLocalization", keywords="")
        self.consistency_error("ar-SA: appStoreVersionLocalization.keywords: empty")

    def test_an_optional_field_filled_in_the_primary_locale_only(self):
        self.edit("en-US", "appStoreVersionLocalization", promotionalText="New: passkeys.")
        self.consistency_error("fr-FR: appStoreVersionLocalization.promotionalText: empty", "--app", self.config)
        code, out = self.check(self.pattern, "--app", self.config, "--partial")
        self.assertEqual(code, 0, out)

    def test_a_text_left_in_another_language_is_an_error_even_when_partial(self):
        english = fiche("en-US")["appStoreVersionLocalization"]["description"]
        self.edit("es-ES", "appStoreVersionLocalization", description=english)
        self.consistency_error("es-ES: appStoreVersionLocalization.description: same text as en-US", "--partial")

    def test_two_translations_with_the_same_text_are_both_named(self):
        french = fiche("fr-FR")["appStoreVersionLocalization"]["description"]
        self.edit("es-ES", "appStoreVersionLocalization", description=french)
        for one, other in (("es-ES", "fr-FR"), ("fr-FR", "es-ES")):
            self.consistency_error(f"{one}: appStoreVersionLocalization.description: same text as {other}")
            self.consistency_error("same text", "--app", self.config, "--locale", one)
        self.assertEqual(self.check(self.pattern, "--app", self.config, "--locale", "ar-SA")[0], 0)

    def test_a_translation_pasted_in_the_primary_fiche_is_seen_with_that_locale_alone(self):
        french = fiche("fr-FR")["appStoreVersionLocalization"]["description"]
        self.edit("en-US", "appStoreVersionLocalization", description=french)
        code, out = self.check(self.pattern, "--app", self.config, "--locale", "en-US")
        self.assertEqual(code, 0, out)
        self.assertIn("en-US: appStoreVersionLocalization.description: same text as fr-FR", out)

    def test_a_short_text_shared_by_both_chinese_scripts_is_a_warning(self):
        hant = {**fiche("zh-Hans"), "locale": "zh-Hant"}
        hant["appStoreVersionLocalization"]["description"] = "您的密碼只保存在您的裝置上。"
        self.write("zh-Hant", hant)
        code, out = self.check(self.pattern)
        self.assertEqual(code, 0, out)
        self.assertIn("zh-Hant: appInfoLocalization.subtitle: same text as zh-Hans", out)

    def test_a_fiche_may_declare_a_field_deliberately_identical(self):
        for locale in ("en-US", "fr-FR"):
            self.edit(locale, "appStoreVersionLocalization", keywords="KeePass,KDBX,TOTP")
        self.consistency_error("fr-FR: appStoreVersionLocalization.keywords", "--app", self.config)
        data = json.loads(self.path("fr-FR").read_text(encoding="utf-8"))
        self.write("fr-FR", {**data, "same_text_ok": ["keywords"]})
        code, out = self.check(self.pattern, "--app", self.config)
        self.assertEqual(code, 0, out)
        self.assertNotIn("same text", out)

    def test_two_locales_of_one_language_may_share_their_texts(self):
        self.write("en-GB", {**fiche("en-US"), "locale": "en-GB"})
        code, out = self.check(self.pattern, "--app", self.config)
        self.assertEqual(code, 0, out)

    def test_traditional_chinese_is_not_simplified_chinese(self):
        self.write("zh-Hant", {**fiche("zh-Hans"), "locale": "zh-Hant"})
        self.consistency_error("zh-Hant: appStoreVersionLocalization.description: same text as zh-Hans")

    def test_an_url_of_another_language_is_an_error(self):
        self.edit("es-ES", "appStoreVersionLocalization", supportUrl=BASE + "fr/support/")
        self.consistency_error("es-ES: appStoreVersionLocalization.supportUrl", "--app", self.config)

    def test_variants_of_an_url_are_read_as_the_same_page(self):
        host = "https://francois-g.com/kadbix"
        for url, code in ((host, 1), (host + "/support/", 1), (host + "/es/support", 0), (BASE + "es/support/#faq", 0)):
            self.edit("es-ES", "appStoreVersionLocalization", supportUrl=url)
            self.assertEqual(self.check(self.pattern, "--app", self.config)[0], code, url)

    def test_a_language_the_site_does_not_have_is_a_warning(self):
        german = fiche("en-US")
        german.update(locale="de-DE")
        german["appInfoLocalization"]["subtitle"] = "Passwort-Tresor"
        german["appStoreVersionLocalization"].update(description="Nur auf dem Gerät.", keywords="tresor,geheim")
        self.write("de-DE", german)
        code, out = self.check(self.pattern, "--app", self.config)
        self.assertEqual(code, 0, out)
        self.assertIn("the site has no page in the language of de-DE", out)

    def test_the_primary_locale_must_have_its_file(self):
        self.path("en-US").unlink()
        self.consistency_error("en-US", "--app", self.config)

    def test_one_locale_is_checked_against_the_others(self):
        self.edit("es-ES", "appStoreVersionLocalization", supportUrl="")
        self.assertEqual(self.check(self.pattern, "--locale", "fr-FR")[0], 0)
        self.assertEqual(self.check(self.pattern, "--locale", "es-ES")[0], 1)


class PagesTests(Folder):
    def test_each_language_has_its_urls(self):
        self.assertEqual(
            apppages.urls(KADBIX),
            {
                "marketingUrl": BASE,
                "supportUrl": BASE + "support/",
                "privacyPolicyUrl": BASE + "privacy/",
            },
        )
        self.assertEqual(apppages.urls(KADBIX, "zh-Hans")["privacyPolicyUrl"], BASE + "zh-hans/privacy/")

    def test_the_documented_example_is_valid(self):
        example = json.loads((ROOT / "examples/app.example.json").read_text(encoding="utf-8"))
        several = example["_several_languages"]
        self.assertEqual(several["fiche"], KADBIX["fiche"])
        self.assertEqual(
            {k: v for k, v in several["site"].items() if k != "slug"},
            {k: v for k, v in KADBIX["site"].items() if k != "slug"},
        )
        self.assertEqual(
            len({u for lang in several["site"]["languages"] for u in apppages.urls(several, lang).values()}), 15
        )

    def test_a_locale_gets_the_pages_of_its_language_only(self):
        want = {"en-US": "en", "en-GB": "en", "es-MX": "es", "zh-Hans": "zh-Hans", "ar-SA": "ar"}
        for locale, language in want.items():
            self.assertEqual(apppages.language_of(KADBIX, locale), language)
        for locale in ("zh-Hant", "de-DE", None):
            self.assertIsNone(apppages.language_of(KADBIX, locale))
        exact = copy.deepcopy(KADBIX)
        exact["site"]["languages"] = {"pt-BR": "br/", "pt": ""}
        self.assertEqual(apppages.language_of(exact, "pt-BR"), "pt-BR")
        self.assertEqual(apppages.language_of(exact, "pt-PT"), "pt")

    def test_a_malformed_site_is_refused(self):
        for change in (
            {"languages": []},
            {"languages": {}},
            {"languages": {"fr": "../x/"}},
            {"languages": {"fr": "/fr/"}},
            {"languages": {"fr": "fr/", "es": "fr/"}},
            {"languages": {"fr": None}},
            {"languages": {"xx": ""}},
            {"paths": {"support": ""}},
            {"paths": {"help": "help/"}},
            {"paths": {"support": "a b/"}},
            {"paths": {"support": "x/", "privacy": "x/"}},
        ):
            with self.assertRaises(apppages.NoSite, msg=repr(change)):
                apppages.urls({"site": {"slug": "kadbix", **change}})

    def test_a_final_slash_is_added(self):
        cfg = {"site": {"slug": "x", "paths": {"support": "help"}, "languages": {"en": "", "fr": "fr"}}}
        self.assertEqual(apppages.urls(cfg, "fr")["supportUrl"], "https://www.francois-g.com/x/fr/help/")

    def pages(self, *args, down=()):
        status = lambda url, *_: 404 if url in down else 200
        with unittest.mock.patch.object(apppages, "http_status", status):
            return self.run_tool(site_pages, self.config, *args)

    def test_every_language_is_checked_or_one(self):
        code, out = self.pages(down=[BASE + "es/support/"])
        self.assertEqual((code, len(set(re.findall(r"https://[^ ]+", out)))), (1, 15), out)
        code, out = self.pages("--locale", "fr-FR", down=[BASE + "es/support/"])
        self.assertEqual((code, out.count("https://")), (0, 3), out)

    def test_fill_gives_each_fiche_its_language(self):
        for locale in TEXTS:
            self.edit(locale, "appStoreVersionLocalization", supportUrl="", marketingUrl="")
            self.edit(locale, "appInfoLocalization", privacyPolicyUrl="")
        code, out = self.pages("--fiche", self.pattern, "--fill")
        self.assertEqual(code, 0, out)
        for locale in TEXTS:
            self.assertEqual(json.loads(self.path(locale).read_text(encoding="utf-8")), fiche(locale))

    def test_a_locale_without_pages_is_not_filled_and_nothing_is_written(self):
        german = {**fiche("en-US"), "locale": "de-DE"}
        german["appStoreVersionLocalization"] = {"description": "Hallo"}
        self.write("de-DE", german)
        self.edit("en-US", "appStoreVersionLocalization", supportUrl="")
        before = {p.name: p.read_bytes() for p in self.listing.iterdir()}
        with self.assertRaises(asc.Fail):
            self.pages("--fiche", self.pattern, "--fill")
        self.assertEqual({p.name: p.read_bytes() for p in self.listing.iterdir()}, before)


class FakeAsc:
    """App Store Connect en mémoire : une version modifiable, ses locales. Toute écriture est une erreur."""

    def __init__(self, live, editable=True):
        self.live, self.editable = live, editable

    def request(self, method, path, *_a, **_k):
        raise AssertionError(f"unexpected {method} {path}")

    def get_all(self, path, *_a, **_k):
        if path == "/v1/apps":
            return [{"id": "1"}]
        if path == "/v1/apps/1/appInfos":
            return [{"id": "i", "attributes": {"state": "PREPARE_FOR_SUBMISSION"}}]
        if path == "/v1/apps/1/appStoreVersions":
            state = "PREPARE_FOR_SUBMISSION" if self.editable else "READY_FOR_SALE"
            return [{"id": "v", "attributes": {"appVersionState": state}}]
        section = {
            "/v1/appInfos/i/appInfoLocalizations": "appInfoLocalization",
            "/v1/appStoreVersions/v/appStoreVersionLocalizations": "appStoreVersionLocalization",
        }[path]
        return [
            {"id": loc, "attributes": {"locale": loc, **f[section]}} for loc, f in self.live.items() if section in f
        ]


class FakeToken:
    def close(self):
        pass


class DiffTests(Folder):
    def setUp(self):
        super().setUp()
        self.live = {loc: fiche(loc) for loc in TEXTS}

    def diff(self, *args, editable=True):
        with (
            unittest.mock.patch.object(asc, "Asc", lambda *_a, **_k: FakeAsc(self.live, editable)),
            unittest.mock.patch.object(asc, "token_from_env", FakeToken),
        ):
            return self.run_tool(fiche_diff, self.config, *args)

    def test_a_text_edited_by_hand_stops_its_locale_only(self):
        self.live["es-ES"]["appStoreVersionLocalization"]["description"] = "Corregido a mano."
        code, out = self.diff("--fiche", self.pattern, "--base", self.pattern)
        self.assertEqual(code, 3, out)
        self.assertIn("es-ES", next(x for x in out.splitlines() if "edited by hand" in x))
        self.assertEqual(out.count("edited by hand"), 1)
        self.assertEqual(self.diff("--fiche", self.pattern, "--base", self.pattern, "--locale", "fr-FR")[0], 0)

    def test_a_live_locale_missing_from_the_base_counts_as_edited(self):
        base = self.dir / "base"
        shutil.copytree(self.listing, base)
        (base / "fiche.ar-SA.json").unlink()
        code, out = self.diff("--fiche", self.pattern, "--base", base)
        self.assertEqual(code, 3, out)
        self.assertIn("ar-SA", next(x for x in out.splitlines() if "edited by hand" in x))

    def test_a_locale_absent_from_app_store_connect_is_said_and_never_created_here(self):
        del self.live["zh-Hans"]
        code, out = self.diff("--fiche", self.pattern, "--base", self.pattern)
        self.assertEqual(code, 0, out)
        self.assertIn("zh-Hans: not in App Store Connect", out)

    def test_a_live_locale_without_a_fiche_is_reported(self):
        self.path("ar-SA").unlink()
        _, out = self.diff("--fiche", self.pattern)
        self.assertIn("ar-SA", out)

    def test_verify_fails_when_a_text_did_not_arrive(self):
        self.assertEqual(self.diff("--fiche", self.pattern, "--verify")[0], 0)
        del self.live["zh-Hans"]["appInfoLocalization"]
        code, out = self.diff("--fiche", self.pattern, "--verify")
        self.assertEqual(code, 1, out)
        self.assertIn("subtitle", out)

    def test_verify_ignores_whats_new_on_a_first_version(self):
        self.edit("en-US", "appStoreVersionLocalization", whatsNew="First.")
        self.assertEqual(self.diff("--fiche", self.pattern, "--verify", "--locale", "en-US")[0], 0)

    def test_save_live_keeps_one_locale_flat_and_several_by_locale(self):
        out = self.dir / "live.json"
        self.diff("--fiche", self.path("fr-FR"), "--save-live", out)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["name"], "Kadbix")
        self.diff("--fiche", self.pattern, "--save-live", out)
        self.assertEqual(sorted(json.loads(out.read_text(encoding="utf-8"))), sorted(TEXTS))

    def test_one_fiche_and_its_base_print_no_locale(self):
        code, out = self.diff("--fiche", self.path("fr-FR"), "--base", self.path("fr-FR"))
        self.assertEqual(code, 0)
        self.assertNotIn("fr-FR", out)


class StateTests(unittest.TestCase):
    def state(self):
        full = {"description": True, "keywords": True, "supportUrl": True, "screenshot_sets": 1}
        return {
            "app": {"id": "1", "bundle_id": "app.kadbix", "name": "Kadbix"},
            "versions": [],
            "app_info": {loc: {"name": True, "privacyPolicyUrl": True} for loc in ("en-US", "es-ES")},
            "editable_version": {
                "version": "1.0",
                "state": "X",
                "build": None,
                "localizations": {loc: {**full, "creative_placements": []} for loc in ("en-US", "es-ES")},
            },
            "recent_builds": [],
            "beta_groups": [],
            "fiche_locales": ["en-US", "es-ES", "fr-FR"],
            "urls": {
                "en-US": {"supportUrl": BASE + "support/"},
                "es-ES": {"supportUrl": BASE + "support/"},
                "de-DE": {"supportUrl": "https://x/"},
            },
            **asc_state.pages(KADBIX, lambda _u: 200),
        }

    def test_urls_are_compared_with_the_pages_of_their_language(self):
        warns = [m for level, m in asc_state.site_findings(self.state()) if level == "warn"]
        self.assertEqual(len(warns), 2, warns)
        self.assertIn("es-ES supportUrl", warns[0])
        self.assertIn("de-DE", warns[1])

    def test_a_locale_with_a_fiche_but_not_online_is_reported(self):
        _, out = quiet(asc_state.report, self.state())
        self.assertIn("fr-FR: not in App Store Connect", out)

    def test_one_locale_can_be_selected(self):
        only = asc_state.select(self.state(), "es-ES")
        self.assertEqual(list(only["app_info"]), ["es-ES"])
        self.assertEqual(list(only["editable_version"]["localizations"]), ["es-ES"])
        self.assertEqual(list(only["urls"]), ["es-ES"])
        self.assertEqual(only["fiche_locales"], ["es-ES"])
        pages = [m for _, m in asc_state.site_findings(only) if m.startswith("site page")]
        self.assertEqual(len(pages), 3)
        self.assertTrue(all("/es/" in m for m in pages))

    def test_a_selected_locale_absent_online_is_reported(self):
        self.assertEqual(asc_state.absent(asc_state.select(self.state(), "ja")), ["ja"])

    def test_a_site_in_one_language_keeps_the_same_state(self):
        one = asc_state.pages({"name": "HFR β", "site": {"slug": "hfr"}}, lambda _u: 200)
        self.assertEqual(list(one), ["site_pages"])

    def test_preflight_blocks_on_a_locale_absent_online(self):
        s = {
            **self.state(),
            "screenshots": {},
            "texts": {},
            "build": None,
            "compliance": {},
            "price_set": True,
            "availability_set": True,
            "internal_testers": 1,
        }
        red = [m for level, m in preflight.findings(s, KADBIX) if level == "ko"]
        self.assertTrue(any(m.startswith("fr-FR: not in App Store Connect") for m in red), red)
        unread = [m for level, m in preflight.findings({**s, "fiche_problem": "x"}, KADBIX) if level == "ko"]
        self.assertTrue(any("not compared" in m for m in unread), unread)
        gone = copy.deepcopy(s)
        del gone["editable_version"]["localizations"]["es-ES"]
        for state in (gone, asc_state.select(gone, "es-ES")):
            red = [m for level, m in preflight.findings(state, KADBIX) if level == "ko"]
            self.assertTrue(any(m.startswith("es-ES: ") and "version 1.0" in m for m in red), red)
        self.assertIn("es-ES: no texts in version 1.0", quiet(asc_state.report, gone)[1])
        del s["app_info"]["es-ES"]
        red = [m for level, m in preflight.findings(s, KADBIX) if level == "ko"]
        self.assertTrue(any(m.startswith("es-ES: ") and "app information" in m for m in red), red)


class ReleaseNotesTests(unittest.TestCase):
    """Un seul fichier « Nouveautés » ne doit pas écraser les autres langues."""

    def run_notes(self, locales, primary="en-US"):
        self.calls = calls = []

        class Client:
            def get_all(self, *_a, **_k):
                return [{"id": k, "attributes": {"locale": k, "whatsNew": v}} for k, v in locales.items()]

            def request(self, _method, path, *_a, **_k):
                calls.append(path.rsplit("/", 1)[1])

        quiet(release.set_whats_new, Client(), "v", "Notes", primary)
        return calls

    def test_an_app_with_one_fiche_fills_every_locale_as_before(self):
        self.assertEqual(self.run_notes({"fr-FR": "", "en-US": ""}, None), ["fr-FR", "en-US"])

    def test_several_locales_fill_the_primary_one_only(self):
        self.assertEqual(self.run_notes({"en-US": "", "es-ES": "Novedades"}), ["en-US"])

    def test_an_empty_translation_or_an_unknown_primary_stops_before_writing(self):
        for locales in ({"en-US": "", "es-ES": ""}, {"fr-FR": "x", "es-ES": "x"}):
            with self.assertRaises(asc.Fail):
                self.run_notes(locales)
            self.assertEqual(self.calls, [])

    def test_the_stop_comes_before_the_wait_for_the_build_even_in_a_dry_run(self):
        cfg = {**KADBIX, "local_path": "/nowhere"}
        locs = [{"id": x, "attributes": {"locale": x, "whatsNew": ""}} for x in ("en-US", "es-ES")]
        client = unittest.mock.Mock(get_all=lambda *_a, **_k: locs)
        wait = unittest.mock.Mock()
        with tempfile.TemporaryDirectory() as tmp:
            notes = Path(tmp, "notes.txt")
            notes.write_text("Notes")
            argv = ["t", "kadbix", "--commit", "a" * 40, "--version", "1.1", "--whats-new", str(notes)]
            with (
                unittest.mock.patch.object(sys, "argv", argv),
                unittest.mock.patch.multiple(
                    asc,
                    load_app=lambda _k: cfg,
                    token_from_env=FakeToken,
                    Asc=lambda *_a: client,
                    app_id=lambda *_a: "1",
                    wait_xcode_cloud_build=wait,
                ),
                unittest.mock.patch.object(release, "prepare_version", lambda *_a: ({"id": "v"}, False)),
                self.assertRaises(asc.Fail),
            ):
                quiet(release.main)
        wait.assert_not_called()


HARNESS = r"""
# Bouchon de fastlane : charge le Fastfile, exécute une lane, imprime les paramètres passés à `deliver` (aucun envoi).
require 'json'
require 'fileutils'
LANES = {}
CALLS = []
module UI
  def self.user_error!(m); raise(m); end
  def self.important(m); CALLS << ['ui', m]; end
  def self.message(_m); end
  def self.success(_m); end
end
def default_platform(*); end
def opt_out_usage(*); end
def desc(*); end
def platform(_); yield; end
def lane(name, &block); LANES[name] = block; end
def app_store_connect_api_key(**_); end
def sh(*cmd, **_)
  return "pixelWidth: 10\npixelHeight: 20\nhasAlpha: no\n" if cmd[0] == 'sips'
  CALLS << ['sh', cmd.map { |c| File.basename(c.to_s) }]
  ''
end
def deliver(p)
  p = p.dup
  if p[:screenshots_path]
    root = p.delete(:screenshots_path)
    p[:shots] = Dir.glob('*/*', base: root).sort
  end
  CALLS << ['deliver', p]
end
load ARGV[0]
begin
  LANES.fetch(ARGV[1].to_sym).call(JSON.parse(ARGV[2]).transform_keys(&:to_sym))
rescue LocalJumpError
  nil
rescue RuntimeError => e
  CALLS << ['error', e.message]
end
puts JSON.generate(CALLS)
"""


@unittest.skipUnless(shutil.which("ruby"), "no ruby")
class LaneTests(Folder):
    def lane(self, name, **options):
        harness = self.dir / "harness.rb"
        harness.write_text(HARNESS, encoding="utf-8")
        key = self.dir / "key.p8"
        key.write_text("not a key")
        env = {
            "PATH": os.environ["PATH"],
            "LANG": "C",  # le Fastfile ne doit pas dépendre de la locale du shell
            "APP_PUBLISH_APPS": str(self.dir),
            "ASC_KEY_ID": "x",
            "ASC_ISSUER_ID": "x",
            "ASC_KEY_PATH": str(key),
        }
        options = {k: str(v) for k, v in options.items()}
        cmd = ["ruby", str(harness), str(ROOT / "tools/fastlane/Fastfile"), name, json.dumps(options)]
        out = subprocess.run(cmd, check=False, capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        calls = json.loads(out.stdout)
        return calls, next((c[1] for c in calls if c[0] == "deliver"), None)

    def test_a_check_never_calls_deliver(self):
        for name, extra in (("metadata", {"fiche": self.pattern}), ("screenshots", {"dir": self.shots()})):
            calls, sent = self.lane(name, app="kadbix", **extra)
            self.assertIsNone(sent)
            said = " ".join(c[1] for c in calls if c[0] == "ui")
            for locale in TEXTS:
                self.assertIn(locale, said)

    def test_every_locale_is_sent_at_once_with_its_own_texts(self):
        calls, sent = self.lane("metadata", app="kadbix", fiche=self.pattern, base=self.pattern, apply="true")
        self.assertEqual(sent["description"], {loc: TEXTS[loc][1] for loc in sent["description"]})
        self.assertEqual(sorted(sent["description"]), sorted(TEXTS))
        self.assertEqual(sent["privacy_url"]["zh-Hans"], BASE + "zh-hans/privacy/")
        self.assertNotIn("promotional_text", sent)
        self.assertFalse(sent["submit_for_review"])
        tools = [c[1] for c in calls if c[0] == "sh"]
        self.assertEqual([t[1] for t in tools], ["fiche-check.py", "fiche-diff.py", "fiche-diff.py"])
        self.assertIn("--base", tools[1])
        self.assertIn("--verify", tools[2])

    def test_one_locale_only(self):
        calls, sent = self.lane("metadata", app="kadbix", fiche=self.pattern, locale="es-ES", apply="true")
        self.assertEqual(list(sent["name"]), ["es-ES"])
        for call in (c[1] for c in calls if c[0] == "sh"):
            self.assertEqual(call[call.index("--locale") + 1], "es-ES")

    def test_an_app_in_one_language_runs_the_same_commands_as_before(self):
        (self.dir / "one.json").write_text(json.dumps({"bundle_id": "x.y", "site": {"slug": "x"}}))
        calls, sent = self.lane("metadata", app="one", fiche=self.path("fr-FR"), base=self.path("fr-FR"), apply="true")
        name = "fiche.fr-FR.json"
        self.assertEqual(
            [c[1] for c in calls if c[0] == "sh"],
            [
                ["python3", "fiche-check.py", name],
                ["python3", "fiche-diff.py", "one", "--fiche", name, "--base", name],
            ],
        )
        self.assertEqual(sent["name"], {"fr-FR": "Kadbix"})

    def shots(self, locales=tuple(TEXTS)):
        root = self.dir / "shots"
        for locale in locales:
            for size in ("iphone-large", "ipad-13"):
                folder = root / locale / size
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "01.png").write_bytes(b"x")
        return root

    def test_screenshots_in_one_folder_per_locale(self):
        _, sent = self.lane("screenshots", app="kadbix", dir=self.shots(), apply="true")
        want = [f"{loc}/{size}-01.png" for loc in TEXTS for size in ("iphone-large", "ipad-13")]
        self.assertEqual(sent["shots"], sorted(want))
        _, sent = self.lane("screenshots", app="kadbix", dir=self.shots(), locale="ar-SA", apply="true")
        self.assertEqual(sent["shots"], ["ar-SA/ipad-13-01.png", "ar-SA/iphone-large-01.png"])

    def test_screenshots_of_sizes_go_to_the_primary_locale_or_the_one_given(self):
        sizes = self.shots() / "fr-FR"
        for extra, locale in (({}, "en-US"), ({"locale": "fr-FR"}, "fr-FR")):
            _, sent = self.lane("screenshots", app="kadbix", dir=sizes, apply="true", **extra)
            self.assertEqual(sent["shots"], [f"{locale}/ipad-13-01.png", f"{locale}/iphone-large-01.png"])

    def test_bad_screenshot_requests_are_refused(self):
        root = self.shots(("en-US", "fr-FR"))
        for extra in ({"locale": "es-ES"}, {"locale": "fr"}):
            calls, sent = self.lane("screenshots", app="kadbix", dir=root, apply="true", **extra)
            self.assertIsNone(sent)
            self.assertEqual(calls[-1][0], "error")
        for wrong in ("en-us", "fr", "fr_FR"):
            alone = self.dir / "alone" / wrong / wrong
            alone.mkdir(parents=True)
            (alone / "01.png").write_bytes(b"x")
            calls, sent = self.lane("screenshots", app="kadbix", dir=alone.parent, apply="true")
            self.assertIsNone(sent)
            self.assertIn(wrong, calls[-1][1])
        self.shots(("en-UK",))
        calls, sent = self.lane("screenshots", app="kadbix", dir=root, apply="true")
        self.assertIsNone(sent)
        self.assertIn("en-UK", calls[-1][1])


if __name__ == "__main__":
    unittest.main()
