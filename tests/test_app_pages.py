"""Tests sans réseau extérieur des pages d'app sur le site : URL dérivées du bloc `site`, remplissage de la fiche,
code HTTP sans suivre les redirections (serveur local), asc-state."""

import http.server
import importlib.util
import sys
import threading
import unittest
from pathlib import Path

ASC_DIR = Path(__file__).resolve().parents[1] / "plugins/app-publish/tools/asc"
sys.path.insert(0, str(ASC_DIR))


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ASC_DIR / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


apppages = _load("apppages", "apppages.py")
asc_state = _load("asc_state", "asc-state.py")

HFR = {"name": "HFR β", "site": {"slug": "hfr"}}
WANT = {
    "marketingUrl": "https://www.francois-g.com/hfr/",
    "supportUrl": "https://www.francois-g.com/hfr/assistance/",
    "privacyPolicyUrl": "https://www.francois-g.com/hfr/confidentialite/",
}


def all_up(_url):
    return 200


class UrlTests(unittest.TestCase):
    def test_urls_come_from_the_slug_with_www_and_final_slash(self):
        self.assertEqual(apppages.urls(HFR), WANT)

    def test_base_can_be_overridden_but_must_be_https(self):
        cfg = {"site": {"slug": "x", "base": "https://example.org/"}}
        self.assertEqual(apppages.urls(cfg)["supportUrl"], "https://example.org/x/assistance/")
        with self.assertRaises(apppages.NoSite):
            apppages.urls({"site": {"slug": "x", "base": "http://example.org"}})

    def test_a_missing_or_malformed_site_is_refused(self):
        for cfg in (
            {},
            {"site": {}},
            {"site": "hfr"},
            {"site": {"slug": "a/b"}},
            {"site": {"slug": ".."}},
            {"site": {"slug": "a b?x#y"}},
            {"site": {"slug": "HFR"}},
            {"site": {"slug": "-x"}},
        ):
            with self.assertRaises(apppages.NoSite, msg=repr(cfg)):
                apppages.urls(cfg)

    def test_slugs_with_digits_and_dashes_are_accepted(self):
        self.assertEqual(
            apppages.urls({"site": {"slug": "credit-immo"}})["marketingUrl"], "https://www.francois-g.com/credit-immo/"
        )


class FillTests(unittest.TestCase):
    def test_fill_writes_only_pages_that_answer_200(self):
        status = {WANT["supportUrl"]: 404}
        checked = apppages.check(HFR, lambda u: status.get(u, 200))
        fiche, changed, kept = apppages.fill({"appInfoLocalization": {"name": "HFR β"}}, checked)
        self.assertEqual(sorted(c.split(":")[0] for c in changed), ["marketingUrl", "privacyPolicyUrl"])
        self.assertEqual(kept, [])
        self.assertEqual(fiche["appInfoLocalization"]["privacyPolicyUrl"], WANT["privacyPolicyUrl"])
        self.assertNotIn("supportUrl", fiche["appStoreVersionLocalization"])
        self.assertEqual(fiche["appInfoLocalization"]["name"], "HFR β")

    def test_fill_is_idempotent_and_mismatches_lists_wrong_or_empty_urls(self):
        checked = apppages.check(HFR, all_up)
        fiche, _, _ = apppages.fill({}, checked)
        self.assertEqual(apppages.fill(fiche, checked)[1], [])
        self.assertEqual(apppages.mismatches(fiche, checked), [])
        fiche["appStoreVersionLocalization"]["supportUrl"] = "https://francois-g.com/hfr/assistance"
        self.assertEqual(len(apppages.mismatches(fiche, checked)), 1)
        self.assertEqual(len(apppages.mismatches({}, checked)), 3)

    def test_an_url_pointing_elsewhere_is_kept_unless_forced(self):
        checked = apppages.check(HFR, all_up)
        fiche = {"appInfoLocalization": {"privacyPolicyUrl": "https://other.example/privacy"}}
        fiche, changed, kept = apppages.fill(fiche, checked)
        self.assertEqual(fiche["appInfoLocalization"]["privacyPolicyUrl"], "https://other.example/privacy")
        self.assertTrue(kept and "privacyPolicyUrl" in kept[0])
        fiche, changed, kept = apppages.fill(fiche, checked, force=True)
        self.assertEqual(fiche["appInfoLocalization"]["privacyPolicyUrl"], WANT["privacyPolicyUrl"])
        self.assertIn("other.example", " ".join(changed))

    def test_a_null_section_is_replaced_not_a_crash(self):
        checked = apppages.check(HFR, all_up)
        fiche, _, _ = apppages.fill({"appStoreVersionLocalization": None}, checked)
        self.assertEqual(fiche["appStoreVersionLocalization"]["supportUrl"], WANT["supportUrl"])

    def test_only_french_locales_share_the_pages_language(self):
        self.assertTrue(apppages.language_of(HFR, "fr-FR"))
        self.assertTrue(apppages.language_of(HFR, "fr-CA"))
        self.assertFalse(apppages.language_of(HFR, "en-US"))
        self.assertFalse(apppages.language_of(HFR, None))


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        code = {"/ok/": 200, "/moved": 301}.get(self.path, 404)
        self.send_response(code)
        if code == 301:
            self.send_header("Location", "/ok/")
        self.end_headers()

    def log_message(self, *args):
        pass


class HttpStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_a_redirect_is_reported_not_followed(self):
        self.assertEqual(apppages.http_status(self.base + "/moved"), 301)

    def test_ok_missing_unreachable_and_invalid(self):
        self.assertEqual(apppages.http_status(self.base + "/ok/"), 200)
        self.assertEqual(apppages.http_status(self.base + "/nope/"), 404)
        self.assertEqual(apppages.http_status("http://127.0.0.1:9/"), 0)
        self.assertEqual(apppages.http_status("http://exa mple/"), 0)


class AscStateTests(unittest.TestCase):
    def test_no_site_block_is_a_warning_pointing_to_the_skill(self):
        findings = asc_state.site_findings({"site_pages": asc_state.site_pages({"name": "X"}, all_up)})
        self.assertEqual(findings[0][0], "warn")
        self.assertIn("app-site-pages", findings[0][1])

    def test_offline_page_is_ko_and_asc_urls_are_compared(self):
        pages = asc_state.site_pages(HFR, lambda u: 301 if u == WANT["supportUrl"] else 200)
        urls = {"fr-FR": {"privacyPolicyUrl": WANT["privacyPolicyUrl"], "supportUrl": "", "marketingUrl": "https://x/"}}
        findings = asc_state.site_findings({"site_pages": pages, "urls": urls})
        levels = {m.split(":")[0]: lvl for lvl, m in findings if m.startswith("site page")}
        self.assertEqual(levels["site page supportUrl"], "ko")
        self.assertEqual(levels["site page marketingUrl"], "ok")
        texts = " ".join(m for _, m in findings)
        self.assertIn("marketingUrl in App Store Connect is https://x/", texts)
        self.assertNotIn("privacyPolicyUrl in App Store Connect", texts)
        self.assertNotIn("supportUrl in App Store Connect", texts)  # page not 200: already reported, no hint

    def test_other_locales_are_not_compared_with_the_french_pages(self):
        pages = asc_state.site_pages(HFR, all_up)
        findings = asc_state.site_findings({"site_pages": pages, "urls": {"en-US": {"supportUrl": "https://x/"}}})
        self.assertEqual([lvl for lvl, _ in findings], ["ok", "ok", "ok"])


if __name__ == "__main__":
    unittest.main()
