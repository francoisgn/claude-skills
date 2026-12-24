"""Tests sans réseau de readme-audit.py : règles d'en-tête, sitemap, star history."""

import importlib.util
import os
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "plugins/readme/skills/readme-style/scripts/readme-audit.py"
spec = importlib.util.spec_from_file_location("readme_audit", SCRIPT)
readme_audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readme_audit)

GOOD = """<p align="center">
  <img src="docs/assets/banner.png" width="100%" alt="Demo banner: a lighthouse over a calm sea">
</p>

<h1 align="center">Demo</h1>

<p align="center">
  <strong>Does one thing well, for people who need it.</strong><br>
  <sub>fast · small · tested</sub>
</p>

<p align="center"><sub>license <a href="LICENSE">MIT</a></sub></p>

<p align="center">
  <a href="https://github.com/o/demo/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/o/demo/actions/workflows/ci.yml/badge.svg"></a>
</p>

**TL;DR**: a demo.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/functional-dark.svg">
  <img alt="How Demo works: a user asks, the tool answers" src="docs/diagrams/functional.svg">
</picture>

A user asks; the tool answers.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/architecture-dark.svg">
  <img alt="Demo is made of one CLI over one library" src="docs/diagrams/architecture.svg">
</picture>

One CLI over one library.

## Quick start

Run it.

## Source map

<!-- readme:begin sitemap -->
```text
README.md  — this page
docs/      — notes and assets
src/       — the code
```
<!-- readme:end sitemap -->

## Contributing

See CONTRIBUTING.md.

## License

MIT.
"""


def repo(readme: str, entries=("docs", "src")) -> Path:
    root = Path(tempfile.mkdtemp())
    (root / "README.md").write_text(readme, encoding="utf-8")
    for entry in entries:
        (root / entry).mkdir()
    (root / "docs/assets").mkdir(parents=True, exist_ok=True)
    (root / "docs/assets/banner.png").write_bytes(b"")
    (root / "docs/assets/social-preview.png").write_bytes(png(1280, 640))
    (root / "docs/diagrams").mkdir()
    (root / "docs/diagrams/gen.py").write_text("")
    for name in ("functional", "architecture"):
        (root / f"docs/diagrams/{name}.excalidraw").write_text("{}")
        for suffix in ("", "-dark"):
            (root / f"docs/diagrams/{name}{suffix}.svg").write_text("<svg><!-- svg-source:excalidraw --></svg>")
    return root


def git_repo(pages) -> Path:
    """Un dépôt git jetable avec ces pages Markdown suivies et un commit."""
    root = Path(tempfile.mkdtemp())
    for page in pages:
        (root / page).parent.mkdir(parents=True, exist_ok=True)
        (root / page).write_text(f"# {page}\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    for cmd in (["init", "-q"], ["add", "."], ["-c", "commit.gpgsign=false", "commit", "-q", "-m", "init"]):
        subprocess.run(["git", "-C", str(root), *cmd], env=env, check=True, capture_output=True)
    return root


def png(width: int, height: int) -> bytes:
    """Just enough of a PNG for the size check: signature + IHDR width and height."""
    return b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", width, height)


def rules(findings):
    return {rule for _, rule, _ in findings}


class ReadmeAuditTest(unittest.TestCase):
    def test_house_style_readme_has_no_finding(self):
        _, findings = readme_audit.audit(repo(GOOD), stars=None, forced="tool")
        self.assertEqual(findings, [])

    def test_old_banner_name_is_reported_with_the_new_one(self):
        root = repo(GOOD.replace("docs/assets/banner.png", "docs/assets/header.png"))
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertTrue(any(r == "H1" and "expected docs/assets/banner.png" in m for _, r, m in findings))

    def test_jpeg_banner_is_accepted(self):
        root = repo(GOOD.replace("docs/assets/banner.png", "docs/assets/banner.jpg"))
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertNotIn("H1", rules(findings))

    def test_coffee_badge_top_above_licence_line_and_support_last(self):
        badge = (
            '<p align="center">\n  <a href="https://buymeacoffee.com/demo"><img alt="Buy me a coffee" '
            'src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00"></a>\n</p>\n'
        )
        lic = '<p align="center"><sub>license <a href="LICENSE">MIT</a></sub></p>'
        self.assertIn(lic, GOOD)
        root = repo(GOOD)
        (root / ".github").mkdir()
        (root / ".github/FUNDING.yml").write_text("buy_me_a_coffee: demo\n")
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertEqual(len([r for _, r, _ in findings if r == "H6"]), 2)  # none at the top, no Support
        good = GOOD.replace(lic, badge + "\n" + lic).rstrip("\n") + "\n\n## Support\n\n" + badge
        (root / "README.md").write_text(good)
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertEqual([f for f in findings if f[1] == "H6"], [])
        below = GOOD.replace(lic, lic + "\n\n" + badge).rstrip("\n") + "\n\n## Support\n\n" + badge
        (root / "README.md").write_text(below)
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertIn("H6", rules(findings))
        (root / ".github/FUNDING.yml").write_text("github: demo\n")
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertNotIn("H6", rules(findings))

    def test_licence_line_is_the_link_not_a_word_in_the_tagline(self):
        lic = '<p align="center"><sub>license <a href="LICENSE">MIT</a></sub></p>'
        tagline = "<strong>Does one thing well, for people who need it.</strong>"
        about_licences = "<strong>Manages software licenses for a team.</strong>"
        _, findings = readme_audit.audit(repo(GOOD.replace(tagline, about_licences)), stars=None, forced="tool")
        self.assertEqual(findings, [])
        no_line = GOOD.replace(tagline, about_licences).replace(lic + "\n", "")
        _, findings = readme_audit.audit(repo(no_line), stars=None, forced="tool")
        self.assertIn("H4", rules(findings))
        badge = '<p align="center">\n  <a href="https://buymeacoffee.com/demo"><img alt="Buy me a coffee" src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00"></a>\n</p>\n'
        good = (
            GOOD.replace(tagline, about_licences).replace(lic, badge + "\n" + lic).rstrip("\n")
            + "\n\n## Support\n\n"
            + badge
        )
        root = repo(good)
        (root / ".github").mkdir()
        (root / ".github/FUNDING.yml").write_text("buy_me_a_coffee: demo\n")
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertNotIn("H6", rules(findings))

    def test_a_slug_with_license_in_it_is_not_the_licence_line(self):
        lic = '<p align="center"><sub>license <a href="LICENSE">MIT</a></sub></p>'
        slug = GOOD.replace(
            'href=".github/workflows/ci.yml"', 'href="https://github.com/o/demo-license-manager/actions"'
        )
        slug = slug.replace(lic + "\n", "")
        _, findings = readme_audit.audit(repo(slug), stars=None, forced="tool")
        self.assertIn("H4", rules(findings))
        for line in (
            '<a href="docs/LICENSE.md">MIT</a>',
            "[MIT](LICENSE)",
            "<a href='COPYING'>GPL-3.0</a>",
            '<img src="https://img.shields.io/github/license/o/demo">',
        ):
            text = GOOD.replace('<a href="LICENSE">MIT</a>', line)
            _, findings = readme_audit.audit(repo(text), stars=None, forced="tool")
            self.assertNotIn("H4", rules(findings), line)

    def test_french_contributing_heading_counts(self):
        _, findings = readme_audit.audit(
            repo(GOOD.replace("## Contributing", "## Contribuer")), stars=None, forced="tool"
        )
        self.assertNotIn("S9", rules(findings))
        _, findings = readme_audit.audit(repo(GOOD.replace("## Contributing", "## Notes")), stars=None, forced="tool")
        self.assertIn("S9", rules(findings))

    def test_both_diagrams_with_versioned_sources(self):
        root = repo(GOOD.replace("docs/diagrams/functional", "docs/diagrams/flow"))
        self.assertIn("D1", rules(readme_audit.audit(root, stars=None, forced="tool")[1]))
        root = repo(GOOD)
        (root / "docs/diagrams/architecture.excalidraw").unlink()
        self.assertIn("D3", rules(readme_audit.audit(root, stars=None, forced="tool")[1]))
        root = repo(GOOD)
        (root / "docs/diagrams/functional.svg").write_text("<svg>drawn by hand</svg>")
        self.assertIn("D3", rules(readme_audit.audit(root, stars=None, forced="tool")[1]))
        png = GOOD.replace("functional.svg", "functional.png").replace("functional-dark.svg", "functional-dark.png")
        self.assertNotIn("D1", rules(readme_audit.audit(repo(png), stars=None, forced="tool")[1]))
        _, findings = readme_audit.audit(repo(GOOD), stars=None, forced="private")
        self.assertNotIn("D1", rules(findings))

    def test_ci_badge_links_the_runs_page_not_the_yaml(self):
        runs = '<a href="https://github.com/o/demo/actions/workflows/ci.yml"><img alt="CI"'
        self.assertIn(runs, GOOD)
        for link in (".github/workflows/ci.yml", "https://github.com/o/demo/blob/main/.github/workflows/ci.yml"):
            with self.subTest(link=link):
                text = GOOD.replace(runs, f'<a href="{link}"><img alt="CI"')
                _, findings = readme_audit.audit(repo(text), stars=None, forced="tool")
                self.assertIn("B2", rules(findings))
        badge = "[![CI](https://github.com/o/demo/actions/workflows/ci.yml/badge.svg)]"
        md = GOOD.replace(
            runs + ' src="https://github.com/o/demo/actions/workflows/ci.yml/badge.svg"></a>',
            badge + "(.github/workflows/ci.yml)",
        )
        self.assertNotEqual(md, GOOD)
        self.assertIn("B2", rules(readme_audit.audit(repo(md), stars=None, forced="tool")[1]))
        self.assertNotIn("B2", rules(readme_audit.audit(repo(GOOD), stars=None, forced="tool")[1]))

    def test_title_first_and_bare_badges_are_flagged(self):
        text = "# Demo\n\n![CI](https://img.shields.io/badge/ci-ok-green)\n\n" + GOOD.split("**TL;DR**", 1)[1]
        _, findings = readme_audit.audit(repo(text), stars=None, forced="tool")
        self.assertTrue({"H1", "H2", "H4", "B1", "B2"} <= rules(findings))

    def test_sitemap_reports_missing_and_gone_entries(self):
        root = repo(GOOD, entries=("docs", "scripts"))
        missing, gone = readme_audit.sitemap_diff(root, GOOD)
        self.assertEqual(missing, ["scripts"])
        self.assertEqual(gone, ["src"])

    def test_hidden_entry_listed_in_the_map_is_not_gone(self):
        text = GOOD.replace("src/       — the code", ".claude-plugin/ — manifest\nsrc/       — the code")
        root = repo(text)
        (root / ".claude-plugin").mkdir()
        self.assertEqual(readme_audit.sitemap_diff(root, text), ([], []))

    def test_comment_inside_the_sitemap_is_not_an_entry(self):
        text = GOOD.replace("```text\nREADME.md", "<!-- one line per top-level entry -->\n```text\nREADME.md")
        self.assertEqual(readme_audit.sitemap_diff(repo(text), text), ([], []))

    def test_backend_repository_is_not_guessed_as_an_app(self):
        root = Path(tempfile.mkdtemp()) / "ios-app_demo_backend"
        root.mkdir()
        self.assertNotEqual(readme_audit.profile_of(root, GOOD, None), "app")
        app = Path(tempfile.mkdtemp()) / "ios-app_demo"
        app.mkdir()
        self.assertEqual(readme_audit.profile_of(app, GOOD, None), "app")

    def test_image_inside_an_html_comment_is_not_checked(self):
        text = GOOD.replace("**TL;DR**", '<!--\n<img src="docs/assets/none.png" alt="later">\n-->\n\n**TL;DR**')
        _, findings = readme_audit.audit(repo(text), stars=None, forced="tool")
        self.assertNotIn("V1", rules(findings))

    def test_seo_fields(self):
        meta = {
            "description": "Demo tool for people who need it.",
            "topics": ["a", "b", "c", "d", "e"],
            "homepage": "",
            "html_url": "https://github.com/o/demo",
            "private": False,
        }
        self.assertEqual(readme_audit.seo(meta, None), [])
        self.assertIn("G1", rules(readme_audit.seo(dict(meta, description=""), None)))
        self.assertIn("G1", rules(readme_audit.seo(dict(meta, description="x" * 351), None)))
        self.assertIn("G2", rules(readme_audit.seo(dict(meta, topics=["a"]), None)))
        self.assertIn("G3", rules(readme_audit.seo(dict(meta, homepage="https://github.com/o/demo#readme"), None)))
        declared = {"repository": {"description": meta["description"]}, "topics": ["a", "b", "c", "d", "e", "f"]}
        self.assertIn("G4", rules(readme_audit.seo(meta, declared)))
        # a private repository needs a description and topics, not 5 of them
        self.assertEqual(readme_audit.seo(dict(meta, private=True, topics=["a"]), None), [])
        self.assertIn("G2", rules(readme_audit.seo(dict(meta, private=True, topics=[]), None)))

    def test_private_repository_svg_images(self):
        # GitHub iOS app (2026-12-19): a private repository's SVGs do not load, PNG and shields badges do
        text = GOOD.replace(
            "**TL;DR**",
            '<img src="docs/diagrams/a.svg" alt="A diagram of the parts">\n'
            '<img src="https://github.com/o/demo/actions/workflows/ci.yml/badge.svg" alt="CI">\n\n**TL;DR**',
        )
        # GOOD itself carries a workflow badge and its two diagrams (<picture>, light and dark SVG)
        base = len(readme_audit.private_images(GOOD, private=True))
        self.assertEqual(base, 7)
        flagged = readme_audit.private_images(text, private=True)
        self.assertEqual([f[1] for f in flagged], ["V6"] * (base + 2))
        self.assertEqual(readme_audit.private_images(text, private=False), [])
        png = '<img src="docs/diagrams/a.png" alt="A diagram"> <img src="https://img.shields.io/badge/CI-x-blue" alt="CI">'
        self.assertEqual(readme_audit.private_images(png, private=True), [])
        # dark source, GitHub's theme fragment, the raw host; not a shields URL that only links to github.com
        more = (
            '<picture><source media="(prefers-color-scheme: dark)" srcset="docs/d-dark.svg">'
            '<img src="docs/d.png" alt="d"></picture>\n![d](docs/e.svg#gh-dark-mode-only)\n'
            '<img src="https://raw.githubusercontent.com/o/demo/main/f.svg" alt="f">\n'
            '<img src="https://img.shields.io/badge/x-y-blue.svg?link=https://github.com/o/demo" alt="x">'
        )
        flagged = [m for _, _, m in readme_audit.private_images(more, private=True)]
        self.assertEqual(len(flagged), 4, flagged)
        # a <picture> fails in the app even with PNGs only; a commented one is no image
        picture = '<picture><source srcset="docs/d-dark.png"><img src="docs/d.png" alt="d"></picture>'
        flagged = [m for _, _, m in readme_audit.private_images(picture, private=True)]
        self.assertEqual(len(flagged), 1, flagged)
        self.assertIn("<picture>", flagged[0])
        self.assertEqual(readme_audit.private_images(f"<!-- {picture} -->", private=True), [])

    def test_private_images_on_every_markdown_page(self):
        # A sub-folder README or a doc opens in the iOS app like the root README (V6)
        png = '<img src="docs/d.png" alt="d">'
        root = repo(png)
        (root / "ops").mkdir()
        (root / "ops" / "README.md").write_text('<img src="../docs/d.svg" alt="d">\n', encoding="utf-8")
        (root / "docs" / "guide.md").write_text(png + "\n", encoding="utf-8")
        hidden = root / ".github"
        hidden.mkdir()
        (hidden / "notes.md").write_text('<img src="x.svg" alt="x">\n', encoding="utf-8")
        flagged = [m for _, _, m in readme_audit.private_pages(root, private=True)]
        self.assertEqual(len(flagged), 1, flagged)
        self.assertTrue(flagged[0].startswith("ops/README.md: "), flagged)
        self.assertEqual(readme_audit.private_pages(root, private=False), [])

    def test_git_environment_of_a_hook_does_not_redirect_the_audit(self):
        # Un hook pre-commit lancé depuis un worktree exporte GIT_DIR et GIT_INDEX_FILE : l'audit lit quand même le dépôt donné
        target = git_repo(["README.md", "docs/guide.md"])
        other = git_repo(["README.md", "elsewhere.md"])
        for root in (target, other):
            self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        readme_audit.git(target, "remote", "add", "origin", "https://github.com/o/target.git", check=True)
        hook_env = {
            "GIT_DIR": str(other / ".git"),
            "GIT_WORK_TREE": str(other),
            "GIT_INDEX_FILE": str(other / ".git" / "index"),
        }
        with mock.patch.dict(os.environ, hook_env):
            pages = [p.relative_to(target).as_posix() for p in readme_audit.markdown_pages(target)]
            stamp = readme_audit._commit_time(target, target / "README.md")
            url = readme_audit.git(target, "remote", "get-url", "origin").stdout.strip()
            self.assertNotIn("GIT_DIR", readme_audit.clean_env())
        self.assertEqual(pages, ["README.md", "docs/guide.md"])
        self.assertIsNotNone(stamp)
        self.assertEqual(url, "https://github.com/o/target.git")

    def test_git_missing_answers_like_a_failed_command(self):
        with mock.patch.object(readme_audit.subprocess, "run", side_effect=FileNotFoundError("git")):
            self.assertEqual(readme_audit.git(Path("."), "status").returncode, 127)
            with self.assertRaises(OSError):
                readme_audit.git(Path("."), "status", check=True)

    def test_progress_state_never_contradicts_its_count(self):
        table = "\n| | Step | Progress | Lots done |\n|---|---|---|---|\n| {} | **M1** · Engine | `x` | {} |\n"
        for state, count, flagged in (
            ("⚪", "10 of 12", True),
            ("🟢", "11 of 12", True),
            ("⚪", "1 of 26 (LOT-176 dropped)", True),
            ("⏸", "1 of 26", False),
            ("⚪", "0 of 12", False),
            ("🟠", "10 of 12", False),
            ("🟢", "12 of 12", False),
            ("🟢", "—", False),
        ):
            with self.subTest(state=state, count=count):
                _, findings = readme_audit.audit(repo(GOOD + table.format(state, count)), stars=None, forced="tool")
                self.assertEqual("P3" in rules(findings), flagged, findings)
        generated = (
            "\n<!-- harness:begin progress -->\n| Lot | State | Done | Issue / PR |\n|---|---|---|---|\n"
            "| M1 Engine | ⚪ to do | 10/12 | #1 |\n<!-- harness:end progress -->\n"
        )
        _, findings = readme_audit.audit(repo(GOOD + generated), stars=None, forced="tool")
        self.assertIn("no hand edit", next(m for _, r, m in findings if r == "P3"))
        # another table with the same emoji, or a fenced example, is not a progress table
        other = "\n| Item | State |\n|---|---|\n| 1 of 2 | ⚪ to do |\n\n```\n" + table.format("⚪", "1 of 2") + "```\n"
        _, findings = readme_audit.audit(repo(GOOD + other), stars=None, forced="tool")
        self.assertNotIn("P3", rules(findings))

    def test_progress_drift_asks_the_harness_generator(self):
        root = repo(GOOD)
        self.assertEqual(readme_audit.progress_drift(root), [])
        script = root / ".harness/scripts/readme-progress.py"
        script.parent.mkdir(parents=True)
        for code, rule in ((0, []), (1, ["P5"]), (2, ["P0"])):
            with self.subTest(code=code):
                script.write_text(
                    f"import sys\nsys.exit({code} if sys.argv[1:] == ['--check'] else 9)\n", encoding="utf-8"
                )
                self.assertEqual([f[1] for f in readme_audit.progress_drift(root)], rule)

    def test_star_history_below_threshold(self):
        text = GOOD + "\n![Star history of o/demo](https://api.star-history.com/svg?repos=o/demo)\n\nStars over time.\n"
        _, findings = readme_audit.audit(repo(text), stars=0, forced="tool")
        self.assertIn("C1", rules(findings))
        _, findings = readme_audit.audit(repo(text), stars=500, forced="tool")
        self.assertNotIn("C1", rules(findings))

    def test_seo_declared_settings_drift(self):
        meta = {
            "description": "Demo.",
            "topics": ["a", "b", "c", "d", "e"],
            "homepage": "https://example.com/",
            "html_url": "https://github.com/o/demo",
            "private": False,
        }
        same = {
            "repository": {"description": "Demo.", "homepage": "https://example.com"},
            "topics": ["e", "d", "c", "b", "a", "a"],
        }  # order, duplicates and a trailing slash do not count
        self.assertEqual(readme_audit.seo(meta, same), [])
        for declared in (
            {"repository": {"description": "Other."}},
            {"repository": {"homepage": "https://x.test"}},
            {"topics": ["a", "b", "c", "d", "z"]},
        ):
            self.assertIn("G4", rules(readme_audit.seo(meta, declared)), declared)
        self.assertEqual(readme_audit.seo(dict(meta, private=True, description=""), None)[0][0], readme_audit.ORANGE)
        # malformed values are reported, never raised
        self.assertIn("G4", rules(readme_audit.seo(meta, {"repository": {"description": 3}, "topics": "a"})))
        self.assertIn("G0", rules(readme_audit.seo({"description": 3, "topics": None}, None)))
        self.assertIn("G0", rules(readme_audit.seo([], None)))

    def test_github_slug_of_a_remote(self):
        slug = readme_audit.github_slug
        self.assertEqual(slug("https://github.com/o/r.git"), "o/r")
        self.assertEqual(slug("git@github.com:o/r.git"), "o/r")
        self.assertEqual(slug("http://local_proxy@127.0.0.1:41437/git/o/r"), "o/r")
        self.assertIsNone(slug("https://gitlab.com/git/o/r"))
        self.assertIsNone(slug("/srv/git/o/r"))

    def test_malformed_repo_settings_is_a_finding(self):
        root = repo(GOOD)
        (root / ".github").mkdir()
        (root / ".github/repo-settings.json").write_text("{not json")
        meta = {"description": "Demo.", "topics": list("abcde"), "html_url": "https://github.com/o/demo"}
        self.assertIn("G4", rules(readme_audit.seo_findings(root, meta)))

    def test_multiline_comment_in_the_sitemap_is_not_an_entry(self):
        text = GOOD.replace("```text\nREADME.md", "<!-- one line\nper entry -->\n```text\nREADME.md")
        self.assertEqual(readme_audit.sitemap_diff(repo(text), text), ([], []))

    def test_synonym_section_names(self):
        text = GOOD.replace("## Quick start", "## Getting started")
        _, findings = readme_audit.audit(repo(text), stars=None, forced="tool")
        self.assertIn("S0", rules(findings))

    def test_social_preview_missing_or_wrong_size(self):
        root = repo(GOOD)
        (root / "docs/assets/social-preview.png").write_bytes(png(1200, 630))
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertIn("SP1", rules(findings))
        (root / "docs/assets/social-preview.png").unlink()
        _, findings = readme_audit.audit(root, stars=None, forced="tool")
        self.assertIn("SP1", rules(findings))


if __name__ == "__main__":
    unittest.main()
