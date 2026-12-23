"""Tests sans réseau de app-publish : contrôle de fiche.json et chargement des configs d'app."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ASC_DIR = Path(__file__).resolve().parents[1] / "plugins/app-publish/tools/asc"
sys.path.insert(0, str(ASC_DIR))


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ASC_DIR / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fiche_check = _load("fiche_check", "fiche-check.py")


def fiche(**version):
    base = {
        "description": "Une description.",
        "keywords": "forum,hardware",
        "supportUrl": "https://example.com/aide",
    }
    base.update(version)
    return {
        "locale": "fr-FR",
        "appInfoLocalization": {"name": "App", "privacyPolicyUrl": "https://example.com/vie-privee"},
        "appStoreVersionLocalization": base,
    }


class FicheCheckTests(unittest.TestCase):
    def test_a_complete_fiche_passes(self):
        self.assertEqual(fiche_check.check(fiche()), [])

    def test_limits_are_enforced(self):
        errors = fiche_check.check(fiche(promotionalText="x" * 171, keywords="a" * 101))
        self.assertTrue(any("promotionalText" in e for e in errors))
        self.assertTrue(any("keywords" in e for e in errors))

    def test_keywords_are_counted_in_bytes(self):
        self.assertEqual(fiche_check.check(fiche(keywords="é" * 50)), [])
        self.assertTrue(any("bytes" in e for e in fiche_check.check(fiche(keywords="é" * 51))))

    def test_missing_required_field_blocks_unless_partial(self):
        data = fiche(supportUrl="")
        self.assertTrue(any("supportUrl" in e for e in fiche_check.check(data)))
        self.assertEqual(fiche_check.check(data, partial=True), [])

    def test_urls_must_be_https_and_keywords_tight(self):
        errors = fiche_check.check(fiche(supportUrl="http://example.com", keywords="forum, hardware,forum"))
        self.assertTrue(any("https" in e for e in errors))
        self.assertTrue(any("space" in e for e in errors))
        self.assertTrue(any("duplicate" in e for e in errors))

    def test_unknown_key_is_refused(self):
        self.assertTrue(any("unknown key" in e for e in fiche_check.check(fiche(whatsnew="typo"))))


class AppConfigTests(unittest.TestCase):
    def test_config_is_read_from_app_publish_apps(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "demo.json").write_text(json.dumps({"name": "Demo", "bundle_id": "x.y", "team_id": "T"}))
            os.environ["APP_PUBLISH_APPS"] = tmp
            try:
                asc = _load("asc_under_test", "asc.py")
                self.assertEqual(asc.load_app("demo")["bundle_id"], "x.y")
                with self.assertRaises(asc.Fail):
                    asc.load_app("missing")
            finally:
                del os.environ["APP_PUBLISH_APPS"]


if __name__ == "__main__":
    unittest.main()
