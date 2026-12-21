"""Tests of plugins/repo-bootstrap/tools/bootstrap.py (no network, no Chrome)."""

import importlib.util
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("bootstrap", ROOT / "plugins/repo-bootstrap/tools/bootstrap.py")
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)

ARGS = [
    "--name",
    "demo-tool",
    "--owner",
    "example",
    "--tagline",
    "A tool for <things> & more",
    "--promise",
    "does one thing",
    "--kicker",
    "demo · ready",
    "--item",
    "one",
    "--item",
    "two",
    "--item",
    "three",
    "--item",
    "four",
    "--command",
    "demo-tool check",
    "--command-ok",
    "all good",
    "--description",
    "Demo tool that checks one thing, for people who need it.",
    "--homepage",
    "https://example.com/demo",
] + [x for t in ("cli", "demo", "checks", "python", "automation") for x in ("--topic", t)]


class Bootstrap(unittest.TestCase):
    def run_tool(self, target, *extra):
        return bootstrap.main(["--target", str(target), *ARGS, *extra])

    def test_writes_every_template_with_values_filled(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_tool(d), 0)
            t = pathlib.Path(d)
            for rel in (
                "README.md",
                "docs/assets/header.svg",
                "docs/assets/social-preview.html",
                "docs/assets/src/render-visuals.sh",
                "docs/assets/src/README.md",
                "docs/diagrams/gen.py",
                "docs/diagrams/render.py",
                ".github/labels.local.json",
            ):
                text = (t / rel).read_text()
                self.assertNotIn("{{", text, rel)
            self.assertIn('<h1 align="center">demo-tool</h1>', (t / "README.md").read_text())
            self.assertIn("github.com/example/demo-tool", (t / "docs/assets/social-preview.html").read_text())
            json.loads((t / ".github/labels.local.json").read_text())

    def test_seo_settings_written(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_tool(d), 0)
            s = json.loads((pathlib.Path(d) / ".github/repo-settings.json").read_text())
            self.assertTrue(s["repository"]["description"].startswith("Demo tool"))
            self.assertEqual(s["repository"]["homepage"], "https://example.com/demo")
            self.assertEqual(len(s["topics"]), 5)

    def test_seo_settings_completed_never_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            gh = pathlib.Path(d) / ".github"
            gh.mkdir()
            existing = {
                "repository": {"description": "<one sentence: what>", "has_wiki": False},
                "topics": ["kept-topic"],
                "rulesets": [],
            }
            (gh / "repo-settings.json").write_text(json.dumps(existing))
            self.assertEqual(self.run_tool(d), 0)
            s = json.loads((gh / "repo-settings.json").read_text())
            self.assertTrue(s["repository"]["description"].startswith("Demo tool"))  # placeholder replaced
            self.assertFalse(s["repository"]["has_wiki"])
            self.assertEqual(s["topics"], ["kept-topic"])
            self.assertEqual(s["rulesets"], [])

    def test_bad_topics_refused(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertNotEqual(self.run_tool(d, "--topic", "Not_A_Topic"), 0)
            self.assertEqual(list(pathlib.Path(d).iterdir()), [])

    def test_readme_template_passes_the_house_style_audit(self):
        spec2 = importlib.util.spec_from_file_location(
            "readme_audit", ROOT / "plugins/readme/skills/readme-style/scripts/readme-audit.py"
        )
        audit = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(audit)
        with tempfile.TemporaryDirectory() as d:
            self.run_tool(d)
            _, findings = audit.audit(pathlib.Path(d), stars=None, forced="tool", check_files=False)
            # M1/M2: the source map is finished by hand once the harness (.harness/) and the code exist
            self.assertEqual([f for f in findings if f[1] not in ("M1", "M2")], [])

    def test_html_values_escaped_in_svg_and_html(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_tool(d)
            svg = (pathlib.Path(d) / "docs/assets/header.svg").read_text()
            self.assertIn("A tool for &lt;things&gt; &amp; more", svg)
            self.assertNotIn("<things>", svg)

    def test_never_overwrites_an_existing_file(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "README.md").write_text("mine\n")
            self.assertEqual(self.run_tool(d), 0)
            self.assertEqual((pathlib.Path(d) / "README.md").read_text(), "mine\n")
            self.assertTrue((pathlib.Path(d) / "docs/assets/header.svg").exists())

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_tool(d, "--dry-run"), 0)
            self.assertEqual(list(pathlib.Path(d).iterdir()), [])

    def test_four_items_required(self):
        with tempfile.TemporaryDirectory() as d:
            argv = ["--target", d] + [a for a in ARGS if a != "four"]
            argv.remove("--item")  # drop one --item flag with its value already gone
            self.assertNotEqual(bootstrap.main(argv), 0)
            self.assertEqual(list(pathlib.Path(d).iterdir()), [])

    def test_render_script_stays_executable(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_tool(d)
            mode = (pathlib.Path(d) / "docs/assets/src/render-visuals.sh").stat().st_mode
            self.assertTrue(mode & 0o100)

    def test_bad_accent_refused(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertNotEqual(self.run_tool(d, "--accent", 'red"/><script>'), 0)

    def test_no_ai_review_without_the_flag(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_tool(d), 0)
            self.assertFalse((pathlib.Path(d) / ".github/workflows/ai-review.yml").exists())
            self.assertNotEqual(self.run_tool(d, "--review-author", "someone"), 0)

    def test_ai_review_modes_name_credentials_never_values(self):
        expect = {
            "api": ("secrets.ANTHROPIC_API_KEY", "vars.ANTHROPIC_FEDERATION_RULE_ID", "api.anthropic.com/v1/messages"),
            "claude-code": ("secrets.ANTHROPIC_API_KEY", "vars.ANTHROPIC_FEDERATION_RULE_ID", "ai-review.yml@"),
            "subscription": ("secrets.CLAUDE_CODE_OAUTH_TOKEN", "ai-review.yml@"),
        }
        for mode, refs in expect.items():
            with tempfile.TemporaryDirectory() as d:
                self.assertEqual(self.run_tool(d, "--ai-review", mode), 0)
                text = (pathlib.Path(d) / ".github/workflows/ai-review.yml").read_text()
                for ref in refs:
                    self.assertIn(ref, text)
                self.assertNotRegex(text, r"\{\{[A-Z_]+\}\}")
                code = "\n".join(x for x in text.splitlines() if not x.lstrip().startswith("#"))
                self.assertNotIn("pull_request_target", code)
                self.assertNotRegex(code, r"sk-ant-|fdrl_[A-Za-z0-9]")
                if mode == "api":
                    self.assertNotIn("claude-code-action", code)
                    self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", code)
                    self.assertIn('-H @"$work/auth.hdr"', code)  # the key never on a command line
                else:
                    self.assertRegex(text, r"ai-review\.yml@[0-9a-f]{40} # v1\.0\.0")

    def test_ai_review_only_for_listed_authors(self):
        with tempfile.TemporaryDirectory() as d:
            owner = ARGS[ARGS.index("--owner") + 1]
            self.assertEqual(self.run_tool(d, "--ai-review", "subscription"), 0)
            text = (pathlib.Path(d) / ".github/workflows/ai-review.yml").read_text()
            self.assertIn(f"fromJSON('[\"{owner}\"]')", text)
            self.assertIn("head.repo.full_name == github.repository", text)
        with tempfile.TemporaryDirectory() as d:
            args = ("--ai-review", "api", "--review-author", "alice", "--review-author", "agent-bot[bot]")
            self.assertEqual(self.run_tool(d, *args), 0)
            text = (pathlib.Path(d) / ".github/workflows/ai-review.yml").read_text()
            self.assertIn('fromJSON(\'["agent-bot[bot]", "alice"]\')', text)
        with tempfile.TemporaryDirectory() as d:
            self.assertNotEqual(self.run_tool(d, "--ai-review", "api", "--review-author", "x'); evil"), 0)

    def test_coffee_badge_top_and_bottom_passes_h6(self):
        spec2 = importlib.util.spec_from_file_location(
            "readme_audit", ROOT / "plugins/readme/skills/readme-style/scripts/readme-audit.py"
        )
        audit = importlib.util.module_from_spec(spec2)
        spec2.loader.exec_module(audit)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_tool(d, "--coffee", "demo_handle"), 0)
            root = pathlib.Path(d)
            self.assertEqual((root / ".github/FUNDING.yml").read_text(), "buy_me_a_coffee: demo_handle\n")
            text = (root / "README.md").read_text()
            self.assertEqual(text.count("buymeacoffee.com/demo_handle"), 2)
            self.assertTrue(text.endswith("</p>\n"))
            _, findings = audit.audit(root, stars=None, forced="tool")
            self.assertEqual([f for f in findings if f[1] == "H6"], [])
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.run_tool(d), 0)
            text = (pathlib.Path(d) / "README.md").read_text()
            self.assertNotIn("buymeacoffee", text)
            self.assertFalse(text.endswith("\n\n"))
            self.assertFalse((pathlib.Path(d) / ".github/FUNDING.yml").exists())
            self.assertNotEqual(self.run_tool(d, "--coffee", "bad handle"), 0)


if __name__ == "__main__":
    unittest.main()
