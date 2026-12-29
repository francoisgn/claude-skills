"""Tests sans réseau de build-check.py (app compilée comparée à sa config) et du rangement de la clé .p8."""

import contextlib
import importlib.util
import io
import json
import os
import plistlib
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
import zipfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/app-publish"
ASC_DIR = PLUGIN / "tools/asc"
sys.path.insert(0, str(ASC_DIR))
import asc

spec = importlib.util.spec_from_file_location("build_check", ASC_DIR / "build-check.py")
build_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_check)

SENTINEL = "zq9-sentinel-value"  # tient lieu de clé : ne doit jamais sortir
CFG = {
    "name": "Demo",
    "bundle_id": "com.example.app",
    "team_id": "ABCDE12345",
    "build_check": {
        "min_sdk": "27.0",
        "info_plist_not_empty": ["ExampleAPIKey"],
        "info_plist": {"testflight": {"AppChannel": "beta"}, "app_store": {"AppChannel": "appstore"}},
    },
}
INFO = {
    "CFBundleIdentifier": "com.example.app",
    "CFBundleShortVersionString": "1.2.0",
    "CFBundleVersion": "7",
    "CFBundleDisplayName": "Demo",
    "DTPlatformVersion": "27.1",
    "ITSAppUsesNonExemptEncryption": False,
    "ExampleAPIKey": SENTINEL,
    "AppChannel": "appstore",
}


class FindingsTests(unittest.TestCase):
    def levels(self, level, info=None, manifest=True, cfg=CFG, channel="app_store", version="1.2.0", build="7"):
        found = build_check.findings({**INFO, **(info or {})}, manifest, cfg, channel, version, build)
        return [m for lvl, m in found if lvl == level]

    def test_a_good_build_has_no_finding_to_act_on(self):
        self.assertEqual(self.levels("ko") + self.levels("warn"), [])

    def test_each_defect_blocks_once_and_is_named(self):
        for change, named in (
            ({"CFBundleIdentifier": "com.example.other"}, "bundle id"),
            ({"CFBundleShortVersionString": "1.1.0"}, "version"),
            ({"CFBundleVersion": "8"}, "build"),
            ({"DTPlatformVersion": "26.5"}, "26.5"),
            ({"DTPlatformVersion": None}, "SDK"),
            ({"ExampleAPIKey": ""}, "ExampleAPIKey"),
            ({"ExampleAPIKey": "  "}, "ExampleAPIKey"),
            ({"ExampleAPIKey": None}, "ExampleAPIKey"),
            ({"ExampleAPIKey": "$(EXAMPLE_API_KEY)"}, "unresolved"),
            ({"AppChannel": "dev"}, "'dev'"),
            ({"AppChannel": None}, "AppChannel"),
        ):
            red = self.levels("ko", change)
            self.assertEqual(len(red), 1, (change, red))
            self.assertIn(named, red[0])
        self.assertEqual(len(self.levels("ko", manifest=False)), 1)

    def test_the_value_of_a_key_is_never_reported(self):
        self.assertNotIn(SENTINEL, str(build_check.findings(INFO, True, CFG, "app_store", None, None)))

    def test_a_build_of_one_channel_is_refused_on_the_other(self):
        self.assertEqual(len(self.levels("ko", channel="testflight")), 1)
        self.assertEqual(self.levels("ko", {"AppChannel": "beta"}, channel="testflight"), [])

    def test_channel_values_left_unchecked_are_said(self):
        self.assertEqual(self.levels("ko", {"AppChannel": "dev"}, channel=None), [])
        self.assertIn("--channel", " ".join(self.levels("warn", channel=None)))

    def test_export_compliance_left_open_is_a_warning(self):
        for value in (None, True):
            self.assertEqual(len(self.levels("warn", {"ITSAppUsesNonExemptEncryption": value})), 1)

    def test_an_app_without_the_optional_block_is_still_checked(self):
        cfg = {k: v for k, v in CFG.items() if k != "build_check"}
        self.assertEqual(self.levels("ko", cfg=cfg), [])
        self.assertEqual(len(self.levels("ko", {"CFBundleIdentifier": "x"}, cfg=cfg)), 1)
        self.assertEqual(len(self.levels("ko", {"CFBundleVersion": "$(N)"}, cfg=cfg, build=None)), 1)

    def test_a_misspelt_rule_is_refused_instead_of_skipped(self):
        for block in (
            {"info_plist_non_empty": ["ExampleAPIKey"]},
            {"info_plist": {"appstore": {"AppChannel": "appstore"}}},
            {"info_plist_not_empty": "ExampleAPIKey"},
            {"min_sdk": "latest"},
        ):
            with self.assertRaises(asc.Fail, msg=block):
                build_check.rules({**CFG, "build_check": block})

    def test_the_example_config_is_valid(self):
        example = json.loads((PLUGIN / "examples/app.example.json").read_text(encoding="utf-8"))
        self.assertEqual(set(build_check.rules(example)), build_check.FIELDS)


class ProductTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def make_app(self, folder: Path) -> Path:
        app = folder / "Demo.app"
        app.mkdir(parents=True)
        (app / "Info.plist").write_bytes(plistlib.dumps(INFO, fmt=plistlib.FMT_BINARY))
        (app / "PrivacyInfo.xcprivacy").touch()
        return app

    def test_app_archive_and_ipa_read_the_same(self):
        archive = self.tmp / "Demo.xcarchive"
        app = self.make_app(archive / "Products/Applications")
        ipa = self.tmp / "Demo.ipa"
        with zipfile.ZipFile(ipa, "w") as z:
            for f in app.iterdir():
                z.write(f, f"Payload/Demo.app/{f.name}")
        self.assertEqual(build_check.read_product(app), (INFO, True, app))
        self.assertEqual(build_check.read_product(archive), (INFO, True, app))
        self.assertEqual(build_check.read_product(ipa), (INFO, True, None))

    def test_an_unreadable_product_is_a_clear_failure(self):
        (self.tmp / "Empty.xcarchive").mkdir()
        (self.tmp / "Bad.app").mkdir()
        (self.tmp / "Bad.app/Info.plist").write_text("not a plist")
        (self.tmp / "file.ipa").write_text("not a zip")
        for name in ("Empty.xcarchive", "Bad.app", "file.ipa", "absent.app"):
            with self.assertRaises(asc.Fail, msg=name):
                build_check.read_product(self.tmp / name)

    def test_the_command_fails_on_a_blocker_only(self):
        config = self.tmp / "demo.json"
        config.write_text(json.dumps(CFG))
        app = self.make_app(self.tmp)
        for channel, code in (("app_store", 0), ("testflight", 1)):
            argv = ["build-check.py", str(config), str(app), "--channel", channel, "--version", "1.2.0"]
            out = io.StringIO()
            with unittest.mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out):
                self.assertEqual(build_check.main(), code, out.getvalue())
            self.assertNotIn(SENTINEL, out.getvalue())
            self.assertIn("not signed", out.getvalue())


class KeyFileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def key(self, folder: Path, mode: int = 0o600) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "AuthKey_TEST.p8"
        path.write_text("not a key")
        path.chmod(mode)
        return path

    def test_a_private_key_outside_any_repository_is_fine(self):
        self.assertEqual(asc.key_file_risks(self.key(self.tmp / "keys")), [])

    def test_a_key_others_can_read_is_reported(self):
        self.assertIn("chmod 600", " ".join(asc.key_file_risks(self.key(self.tmp / "keys", 0o644))))

    def test_a_key_in_a_repository_is_reported_even_nested_linked_or_run_from_a_hook(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        for repo in ("outer", "outer/nested"):
            subprocess.run(["git", "init", "-q", str(self.tmp / repo)], check=True, env=env)
        (self.tmp / "link").symlink_to(self.tmp / "outer")
        self.key(self.tmp / "outer/sub")
        self.key(self.tmp / "outer/nested")
        with unittest.mock.patch.dict(os.environ, {"GIT_DIR": str(self.tmp / "elsewhere")}):
            for folder in ("outer/sub", "outer/nested", "link/sub"):
                risks = asc.key_file_risks(self.tmp / folder / "AuthKey_TEST.p8")
                self.assertEqual(len(risks), 1, folder)
                self.assertIn("git repository", risks[0])


if __name__ == "__main__":
    unittest.main()
