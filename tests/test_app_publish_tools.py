"""Tests sans réseau des outils app-publish : audit de dépôt, conformité, bilan avant soumission, écarts de fiche."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "plugins/app-publish"
ASC_DIR = ROOT / "tools/asc"
sys.path.insert(0, str(ASC_DIR))


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ASC_DIR / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


import asc

repo_audit = _load("repo_audit", "repo-audit.py")
compliance = _load("asc_compliance", "asc-compliance.py")
preflight = _load("asc_preflight", "asc-preflight.py")
fiche_diff = _load("fiche_diff", "fiche-diff.py")
testflight = _load("asc_testflight", "asc-testflight.py")

PBX = """
    PRODUCT_BUNDLE_IDENTIFIER = com.example.app;
    PRODUCT_BUNDLE_IDENTIFIER = com.example.app.Tests;
    MARKETING_VERSION = 1.0.0;
    IPHONEOS_DEPLOYMENT_TARGET = 26.0;
    TARGETED_DEVICE_FAMILY = "1,2";
    DEVELOPMENT_TEAM = ABCDE12345;
"""


def make_repo(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "add", "-A", "-f"], check=True, capture_output=True)
    return root


class RepoAuditTests(unittest.TestCase):
    def audit(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            return repo_audit.audit(make_repo(Path(tmp), files))

    def levels(self, result):
        return {(f["topic"], f["level"]) for f in result["findings"]}

    def test_gaps_that_block_a_first_build_are_red(self):
        r = self.audit({"App.xcodeproj/project.pbxproj": PBX, "App/A.swift": "UserDefaults.standard"})
        for topic in ("shared schemes", "export compliance", "privacy manifest", "privacy policy link"):
            self.assertIn((topic, "ko"), self.levels(r), topic)

    def test_a_ready_repository_has_no_red(self):
        r = self.audit(
            {
                "App.xcodeproj/project.pbxproj": PBX + "INFOPLIST_KEY_ITSAppUsesNonExemptEncryption = NO;",
                "App.xcodeproj/xcshareddata/xcschemes/App.xcscheme": "<Scheme/>",
                "App/A.swift": 'let privacy = "https://example.com/privacy"; UserDefaults.standard',
                "App/PrivacyInfo.xcprivacy": "NSPrivacyAccessedAPICategoryUserDefaults",
            }
        )
        self.assertEqual([f for f in r["findings"] if f["level"] == "ko"], [])

    def test_an_undeclared_required_reason_api_in_a_package_is_red(self):
        r = self.audit(
            {
                "App.xcodeproj/project.pbxproj": PBX,
                "Packages/Kit/Sources/Kit/Clock.swift": "ProcessInfo.processInfo.systemUptime",
                "App/PrivacyInfo.xcprivacy": "NSPrivacyAccessedAPICategoryUserDefaults",
            }
        )
        found = next(f for f in r["findings"] if f["topic"] == "privacy manifest")
        self.assertIn("SystemBootTime", found["message"])

    def test_a_tracked_secret_is_named_but_never_shown(self):
        r = self.audit({"App.xcodeproj/project.pbxproj": PBX, "Config/Secrets.xcconfig": "KEY = hunter2-value"})
        self.assertIn(("secrets", "ko"), self.levels(r))
        self.assertNotIn("hunter2-value", json.dumps(r))

    def test_the_draft_config_guesses_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = make_repo(Path(tmp), {"App.xcodeproj/project.pbxproj": PBX})
            draft = repo_audit.draft_config(repo, repo_audit.audit(repo))
        self.assertEqual(draft["bundle_id"], "com.example.app")
        self.assertEqual(draft["devices"], ["iphone", "ipad"])
        self.assertIsNone(draft["asc_app_id"])
        self.assertIsNone(draft["scheme"])


class ComplianceTests(unittest.TestCase):
    def write(self, tmp, data, notes=None):
        if notes is not None:
            (Path(tmp) / "review-notes.txt").write_text(notes, encoding="utf-8")
        path = Path(tmp) / "compliance.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_empty_fields_are_filled_and_filled_ones_are_kept(self):
        live = {"version.copyright": None, "review.notes": "typed by hand"}
        want = {"version.copyright": "2026 X", "review.notes": "from the file"}
        write, blocked = compliance.plan(want, live, set())
        self.assertEqual(write, {"version.copyright": "2026 X"})
        self.assertEqual(blocked, {"review.notes": "typed by hand"})
        write, blocked = compliance.plan(want, live, {"review.notes"})
        self.assertIn("review.notes", write)
        self.assertEqual(blocked, {})

    def test_an_age_answer_already_given_needs_overwrite(self):
        live, want = {"ageRating.userGeneratedContent": False}, {"ageRating.userGeneratedContent": True}
        self.assertEqual(compliance.plan(want, live, set())[0], {})
        self.assertEqual(compliance.plan(want, live, {"ageRating"})[0], want)

    def test_an_unknown_age_attribute_is_refused(self):
        with self.assertRaises(asc.Fail):
            compliance.plan({"ageRating.violence": "NONE"}, {}, set())

    def test_personal_data_and_unknown_fields_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            for data in (
                {"review": {"contactPhone": "+33"}},
                {"review": {"demoAccountPassword": "x"}},
                {"version": {"versionString": "2"}},
                {"other": {"a": 1}},
            ):
                with self.assertRaises(asc.Fail, msg=repr(data)):
                    compliance.load(self.write(tmp, data))

    def test_notes_are_limited_in_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = {"review": {"notes_file": "review-notes.txt"}}
            self.assertEqual(compliance.load(self.write(tmp, data, "é" * 2000))["review.notes"], "é" * 2000)
            with self.assertRaises(asc.Fail):
                compliance.load(self.write(tmp, data, "é" * 2001))

    def test_the_example_is_valid(self):
        data = json.loads((ROOT / "examples/compliance.example.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("ageRating.sharedLocation", compliance.load(self.write(tmp, data, "Notes.")))


def ready_state():
    version = {"description": True, "keywords": True, "supportUrl": True}
    return {
        "app_info": {"fr-FR": {"name": True, "privacyPolicyUrl": True}},
        "editable_version": {"version": "1.0.0", "localizations": {"fr-FR": version}},
        "screenshots": {"fr-FR": {"APP_IPHONE_67": ["COMPLETE"], "APP_IPAD_PRO_3GEN_129": ["COMPLETE"]}},
        "texts": {"fr-FR": "Demo β, une app."},
        "build": {"number": "1", "state": "VALID", "encryption": False, "version": "1.0.0"},
        "compliance": {
            "categories.primary": "FINANCE",
            "app.contentRightsDeclaration": "DOES_NOT_USE_THIRD_PARTY_CONTENT",
            "version.copyright": "2026 X",
            "version.releaseType": "MANUAL",
            "review.notes": "Notes",
            "review.demoAccountRequired": False,
            "ageRating.gambling": False,
            "ageRating.koreaAgeRatingOverride": None,
            "computed.ageRating": {},
            "computed.reviewContact": True,
        },
        "price_set": True,
        "availability_set": True,
        "internal_testers": 1,
        "site_pages": {},
        "urls": {},
    }


CFG = {"name": "Demo β", "devices": ["iphone", "ipad"], "login": False}


class PreflightTests(unittest.TestCase):
    def red(self, state, cfg=CFG):
        return [m for level, m in preflight.findings(state, cfg) if level == "ko"]

    def test_a_complete_app_has_no_blocker(self):
        self.assertEqual(self.red(ready_state()), [])

    def test_each_gap_blocks(self):
        for change in (
            lambda s: s.update(build=None),
            lambda s: s["build"].update(version="5.0"),
            lambda s: s["build"].update(encryption=None),
            lambda s: s["screenshots"]["fr-FR"].pop("APP_IPAD_PRO_3GEN_129"),
            lambda s: s["screenshots"]["fr-FR"].update(APP_IPHONE_67=["FAILED"]),
            lambda s: s["compliance"].update({"categories.primary": None}),
            lambda s: s["compliance"].update({"ageRating.gambling": None}),
            lambda s: s["compliance"].update({"computed.reviewContact": False}),
            lambda s: s.update(price_set=False),
            lambda s: s.update(availability_set=False),
        ):
            state = ready_state()
            change(state)
            self.assertEqual(len(self.red(state)), 1, self.red(state))

    def test_beta_wording_and_missing_demo_account_are_warnings(self):
        state = ready_state()
        state["texts"]["fr-FR"] = "Demo β est une version bêta."
        found = preflight.findings(state, {**CFG, "login": True})
        text = " ".join(m for level, m in found if level == "warn")
        self.assertIn("bêta", text)
        self.assertIn("demo account", text)
        self.assertEqual([m for level, m in found if level == "ko"], [])


class FicheDiffTests(unittest.TestCase):
    def test_only_texts_changed_by_hand_are_reported(self):
        base = {"description": "A", "keywords": "x", "marketingUrl": ""}
        self.assertEqual(fiche_diff.manual_edits({"description": "A", "keywords": ""}, base), [])
        self.assertEqual(fiche_diff.manual_edits({"description": "B", "keywords": "x"}, base), ["description"])


class FakeClient:
    def __init__(self, answers):
        self.answers = answers

    def get_all(self, path, *_a, **_k):
        return self.answers[path]


class TestflightGroupsTests(unittest.TestCase):
    def test_a_group_without_tester_is_not_a_delivery(self):
        said = []
        answers = {
            "/v1/apps/1/betaGroups": [{"id": "g", "attributes": {"name": "team"}}],
            "/v1/betaGroups/g/builds": [{"id": "b"}],
            "/v1/betaGroups/g/betaTesters": [],
        }
        warn, asc.warn = asc.warn, said.append
        try:
            testflight.report_groups(FakeClient(answers), "1", "b")
        finally:
            asc.warn = warn
        self.assertEqual(len(said), 1)
        self.assertIn("no tester", said[0])


if __name__ == "__main__":
    unittest.main()
