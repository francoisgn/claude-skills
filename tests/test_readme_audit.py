"""Tests sans réseau de readme-audit.py : règles d'en-tête, sitemap, star history."""

import importlib.util
import struct
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "plugins/readme/skills/readme-style/scripts/readme-audit.py"
spec = importlib.util.spec_from_file_location("readme_audit", SCRIPT)
readme_audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readme_audit)

GOOD = """<p align="center">
  <img src="docs/assets/header.png" width="100%" alt="Demo banner: a lighthouse over a calm sea">
</p>

<h1 align="center">Demo</h1>

<p align="center">
  <strong>Does one thing well, for people who need it.</strong><br>
  <sub>fast · small · tested</sub>
</p>

<p align="center"><sub>license <a href="LICENSE">MIT</a></sub></p>

<p align="center">
  <a href=".github/workflows/ci.yml"><img alt="CI" src="https://github.com/o/demo/actions/workflows/ci.yml/badge.svg"></a>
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
    (root / "docs/assets/header.png").write_bytes(b"")
    (root / "docs/assets/social-preview.png").write_bytes(png(1280, 640))
    (root / "docs/diagrams").mkdir()
    (root / "docs/diagrams/gen.py").write_text("")
    for name in ("functional", "architecture"):
        (root / f"docs/diagrams/{name}.excalidraw").write_text("{}")
        for suffix in ("", "-dark"):
            (root / f"docs/diagrams/{name}{suffix}.svg").write_text("<svg><!-- svg-source:excalidraw --></svg>")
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

    def test_both_diagrams_with_versioned_sources(self):
        root = repo(GOOD.replace("docs/diagrams/functional", "docs/diagrams/flow"))
        self.assertIn("D1", rules(readme_audit.audit(root, stars=None, forced="tool")[1]))
        root = repo(GOOD)
        (root / "docs/diagrams/architecture.excalidraw").unlink()
        self.assertIn("D3", rules(readme_audit.audit(root, stars=None, forced="tool")[1]))
        root = repo(GOOD)
        (root / "docs/diagrams/functional.svg").write_text("<svg>drawn by hand</svg>")
        self.assertIn("D3", rules(readme_audit.audit(root, stars=None, forced="tool")[1]))
        _, findings = readme_audit.audit(repo(GOOD), stars=None, forced="private")
        self.assertNotIn("D1", rules(findings))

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

    def test_star_history_below_threshold(self):
        text = GOOD + "\n![Star history of o/demo](https://api.star-history.com/svg?repos=o/demo)\n\nStars over time.\n"
        _, findings = readme_audit.audit(repo(text), stars=0, forced="tool")
        self.assertIn("C1", rules(findings))
        _, findings = readme_audit.audit(repo(text), stars=500, forced="tool")
        self.assertNotIn("C1", rules(findings))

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
