"""Tests sans réseau des outils app-publish : audit de dépôt, conformité, bilan avant soumission, écarts de fiche."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from typing import ClassVar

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
shots_check = _load("shots_check", "shots-check.py")
asc_state = _load("asc_state", "asc-state.py")
testflight = _load("asc_testflight", "asc-testflight.py")

PBX = """
    PRODUCT_BUNDLE_IDENTIFIER = com.example.app;
    PRODUCT_BUNDLE_IDENTIFIER = com.example.app.Tests;
    MARKETING_VERSION = 1.0.0;
    IPHONEOS_DEPLOYMENT_TARGET = 26.0;
    TARGETED_DEVICE_FAMILY = "1,2";
    DEVELOPMENT_TEAM = ABCDE12345;
"""


def run_git(*args: str) -> str:
    """git sans les variables du hook qui lance les tests : sinon il écrirait dans le vrai dépôt."""
    who = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath=/dev/null"]
    cmd = ["git", *who, *args]
    return subprocess.run(cmd, check=True, capture_output=True, text=True, env=repo_audit.clean_env()).stdout


def make_repo(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    run_git("init", "-q", str(root))
    run_git("-C", str(root), "add", "-A", "-f")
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

    def test_values_set_in_an_xcconfig_are_resolved_and_extensions_left_out(self):
        pbx = 'PRODUCT_BUNDLE_IDENTIFIER = "$(APP_ID)";\nPRODUCT_BUNDLE_IDENTIFIER = "$(APP_ID).AutoFill";\n'
        cfg = "APP_ID = app.example // the app\nDEVELOPMENT_TEAM = ABCDE12345\n"
        r = self.audit({"App.xcodeproj/project.pbxproj": pbx, "Config/App.xcconfig": cfg})
        self.assertEqual(repo_audit.app_ids(r["settings"]["PRODUCT_BUNDLE_IDENTIFIER"]), ["app.example"])
        self.assertEqual(r["settings"]["DEVELOPMENT_TEAM"], ["ABCDE12345"])

    def test_algorithms_shipped_with_the_app_are_reported(self):
        r = self.audit({"App.xcodeproj/project.pbxproj": PBX, "Kit/Argon2.swift": "public enum Argon2 {}"})
        self.assertIn(("encryption", "warn"), self.levels(r))

    def test_a_clone_behind_its_upstream_is_red(self):
        with tempfile.TemporaryDirectory() as tmp:
            up, clone = Path(tmp) / "up", Path(tmp) / "clone"
            up.mkdir()
            make_repo(up, {"App.xcodeproj/project.pbxproj": PBX})
            run_git("-C", str(up), "commit", "-qm", "1")
            run_git("clone", "-q", str(up), str(clone))
            run_git("-C", str(up), "commit", "-q", "--allow-empty", "-m", "2")
            run_git("-C", str(clone), "fetch", "-q")
            self.assertIn(("clone", "ko"), self.levels(repo_audit.audit(clone)))

    def test_the_repository_of_a_hook_is_neither_read_nor_written(self):
        with tempfile.TemporaryDirectory() as tmp:
            decoy = make_repo(Path(tmp) / "decoy", {"decoy.txt": "x"})
            run_git("-C", str(decoy), "commit", "-qm", "decoy")
            config = (decoy / ".git/config").read_bytes()
            index = (decoy / ".git/index").read_bytes()
            hook = {"GIT_DIR": str(decoy / ".git"), "GIT_INDEX_FILE": str(decoy / ".git/index")}
            with unittest.mock.patch.dict(os.environ, hook):
                repo = make_repo(Path(tmp) / "app", {"App.xcodeproj/project.pbxproj": PBX})
                run_git("-C", str(repo), "commit", "-qm", "app")
                self.assertEqual(repo_audit.tracked(repo), ["App.xcodeproj/project.pbxproj"])
            self.assertEqual((decoy / ".git/config").read_bytes(), config)
            self.assertEqual((decoy / ".git/index").read_bytes(), index)
            self.assertEqual(run_git("-C", str(decoy), "log", "--format=%s").split(), ["decoy"])

    def test_the_draft_config_finds_one_fiche_or_one_per_locale(self):
        for files, want in (
            (["fiche.json", "fiche.example.json"], "docs/fiche.json"),
            (["fiche.en-US.json", "fiche.zh-Hans.json", "fiche.schema.json"], "docs/fiche.<locale>.json"),
            (["fiche.example.json"], None),
        ):
            r = self.audit({"App.xcodeproj/project.pbxproj": PBX, **{f"docs/{f}": "{}" for f in files}})
            self.assertEqual(r["fiche"], want)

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


class ShotsCheckTests(unittest.TestCase):
    LOCAL: ClassVar = {"iphone-large": [("1.png", "a"), ("2.png", "b")], "ipad-13": [("1.png", "c")]}
    PHONE: ClassVar = [("x-1.png", "a", "COMPLETE"), ("x-2.png", "b", "COMPLETE")]
    PAD: ClassVar = [("y-1.png", "c", "COMPLETE")]

    def problems(self, online, local=None):
        return [m for level, m in shots_check.compare(local or self.LOCAL, online) if level == "ko"]

    def test_identical_sets_pass(self):
        self.assertEqual(self.problems({"PHONE": self.PHONE, "PAD": self.PAD}), [])

    def test_order_matters(self):
        found = self.problems({"PHONE": self.PHONE[::-1], "PAD": self.PAD})
        self.assertEqual(len(found), 1)
        self.assertIn("order", found[0])

    def test_changed_image_is_named_on_both_sides(self):
        found = self.problems({"PHONE": [self.PHONE[0], ("x-2.png", "old", "COMPLETE")], "PAD": self.PAD})
        self.assertEqual(len(found), 2)

    def test_missing_set_extra_set_and_unprocessed_image(self):
        self.assertIn("none of its 1 images", self.problems({"PHONE": self.PHONE})[0])
        self.assertIn(
            "WATCH", self.problems({"PHONE": self.PHONE, "PAD": self.PAD, "WATCH": [("w", "z", "COMPLETE")]})[0]
        )
        self.assertIn("FAILED", self.problems({"PHONE": self.PHONE, "PAD": [("y-1.png", "c", "FAILED")]})[0])

    def test_empty_folder_fails(self):
        self.assertEqual(len(self.problems({}, {"ipad-13": []})), 1)

    def test_files_and_api_are_read_in_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "ipad-13").mkdir()
            for name in ("03.png", "02.PNG", "01.png", "._01.png"):
                (Path(tmp) / "ipad-13" / name).write_bytes(name.encode())
            (Path(tmp) / "ipad-13" / "notes.txt").write_text("x")
            (Path(tmp) / "ipad-13" / "folder.png").mkdir()
            listed = sorted((Path(tmp) / "ipad-13").iterdir(), reverse=True)
            real = Path.iterdir
            shuffled = lambda p: iter(listed) if p.name == "ipad-13" else real(p)
            with unittest.mock.patch.object(Path, "iterdir", shuffled):
                found = shots_check.local_sets(Path(tmp))["ipad-13"]
            self.assertEqual([n for n, _ in found], ["01.png", "02.PNG", "03.png"])
        shot = {"fileName": "1.png", "sourceFileChecksum": "a", "assetDeliveryState": {"state": "COMPLETE"}}
        answers = {
            "/v1/appStoreVersionLocalizations/l/appScreenshotSets": [
                {"id": "s", "attributes": {"screenshotDisplayType": "PHONE"}}
            ],
            "/v1/appScreenshotSets/s/appScreenshots": [{"attributes": shot}],
        }
        self.assertEqual(shots_check.online_sets(FakeClient(answers), "l"), {"PHONE": [("1.png", "a", "COMPLETE")]})

    def test_empty_online_set_is_ignored_and_empty_locale_fails(self):
        self.assertEqual(self.problems({"PHONE": self.PHONE, "PAD": self.PAD, "WATCH": []}), [])
        self.assertEqual([level for level, _ in shots_check.compare({}, {})], ["ko"])

    def run_main(self, online_locales, md5):
        """Code de sortie et avertissements de la commande, sur un dossier fr-FR d'une image."""
        shot = {"fileName": "1.png", "sourceFileChecksum": md5, "assetDeliveryState": {"state": "COMPLETE"}}
        version = {"id": "v", "attributes": {"appVersionState": "PREPARE_FOR_SUBMISSION"}}
        answers = {
            "/v1/apps/1/appStoreVersions": [version],
            "/v1/appStoreVersions/v/appStoreVersionLocalizations": [
                {"id": x, "attributes": {"locale": x}} for x in online_locales
            ],
            "/v1/appStoreVersionLocalizations/fr-FR/appScreenshotSets": [
                {"id": "s", "attributes": {"screenshotDisplayType": "PAD"}}
            ],
            "/v1/appScreenshotSets/s/appScreenshots": [{"attributes": shot}],
        }
        warned, mock = [], unittest.mock
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "fr-FR" / "ipad-13"
            folder.mkdir(parents=True)
            (folder / "1.png").write_bytes(b"image")
            with (
                mock.patch.object(sys, "argv", ["shots-check.py", "demo", "--dir", tmp]),
                mock.patch.object(asc, "load_app", return_value={"bundle_id": "b"}),
                mock.patch.object(asc, "token_from_env"),
                mock.patch.object(asc, "app_id", return_value="1"),
                mock.patch.object(asc, "Asc", return_value=FakeClient(answers)),
                mock.patch.multiple(asc, ok=mock.DEFAULT, ko=mock.DEFAULT, warn=warned.append),
            ):
                return shots_check.main(), warned

    def test_command_fails_on_a_difference_or_a_missing_locale(self):
        same = "78805a221a988e79ef3f42d7c5bfd418"  # MD5 de b"image"
        self.assertEqual(self.run_main(["fr-FR"], same), (0, []))
        self.assertEqual(self.run_main(["fr-FR"], "other")[0], 1)
        self.assertEqual(self.run_main(["en-US"], same)[0], 1)
        code, warned = self.run_main(["fr-FR", "en-US"], same)
        self.assertEqual(code, 0)
        self.assertIn("en-US", warned[0])

    def test_state_lists_creative_assets_without_the_screenshots(self):
        self.assertEqual(asc_state.creative(["APP_SCREENSHOT"] * 3 + ["HEADER"]), "HEADER")
        self.assertEqual(asc_state.creative(["APP_SCREENSHOT"]), "none")
        self.assertEqual(asc_state.creative(None), "not available")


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
