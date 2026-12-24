"""Tests without network or browser for the repo-bootstrap render scripts: a failed render is never reported as ok (#9).

A fake Chrome (a shell script) stands in for the browser: it fails, writes nothing, or fails only on --screenshot.
"""

import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "plugins/repo-bootstrap/templates"
RENDER_VISUALS = TEMPLATES / "docs/assets/src/render-visuals.sh"
RENDER_PY = [TEMPLATES / "docs/diagrams/render.py", ROOT / "docs/diagrams/render.py"]

# A valid Excalidraw export for render.py's checks: Excalifont embedded, marker present, nothing external.
SVG = (
    '<svg width="10" height="10"><!-- svg-source:excalidraw -->'
    "<style>@font-face { font-family: Excalifont; src: url(data:font/woff2;base64,AA); }</style>"
    '<text font-family="Excalifont">x</text></svg>'
)


def fake_chrome(directory: Path, body: str) -> Path:
    path = directory / "chrome"
    path.write_text("#!/usr/bin/env bash\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


class RenderVisualsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.assets = self.tmp / "repo #1/docs/assets"  # a `#` and a space in the checkout path
        (self.assets / "src").mkdir(parents=True)
        shutil.copy(RENDER_VISUALS, self.assets / "src/render-visuals.sh")
        for name in ("banner.svg", "social-preview.html"):
            (self.assets / name).write_text("<svg/>")

    def run_script(self, chrome):
        env = {**os.environ, "CHROME": str(chrome)}
        return subprocess.run(
            ["bash", str(self.assets / "src/render-visuals.sh")], capture_output=True, text=True, env=env, check=False
        )

    def test_failing_chrome_is_ko(self):
        out = self.run_script("/bin/false" if Path("/bin/false").exists() else "/usr/bin/false")
        self.assertEqual(out.returncode, 1)
        self.assertIn("ko: banner.png not rendered", out.stderr)

    def test_chrome_that_writes_nothing_does_not_pass_on_the_old_png(self):
        (self.assets / "banner.png").write_bytes(b"old image")
        out = self.run_script(fake_chrome(self.tmp, "exit 0\n"))
        self.assertEqual(out.returncode, 1)
        self.assertIn("ko: banner.png not rendered (Chrome exit 0)", out.stderr)
        self.assertFalse((self.assets / "banner.png").exists())

    def test_working_chrome_is_ok_and_gets_an_encoded_url(self):
        chrome = fake_chrome(
            self.tmp,
            'for a in "$@"; do case $a in --screenshot=*) printf png >"${a#--screenshot=}";; file://*) '
            'echo "$a" >>"$(dirname "$0")/urls";; esac; done\n',
        )
        out = self.run_script(chrome)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("ok: banner.png", out.stdout)
        self.assertIn("ok: social-preview.png", out.stdout)
        urls = (self.tmp / "urls").read_text()
        self.assertIn("repo%20%231/docs/assets/banner.svg", urls)


class RenderPyTest(unittest.TestCase):
    def run_render(self, script, chrome_body, preview):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        tools, out = tmp / "tools", tmp / "out"
        tools.mkdir()
        out.mkdir()
        (tools / "excalidraw.bundle.js").write_text("")
        (out / "demo.excalidraw").write_text('{"elements": [], "appState": {}}')
        (out / "demo.png").write_bytes(b"old preview")
        chrome = fake_chrome(tmp, chrome_body)
        env = {**os.environ, "CHROME": str(chrome), "EXCALIDRAW_TOOLS": str(tools), "PREVIEW": "1" if preview else "0"}
        run = subprocess.run(
            [sys.executable, str(script), str(out), "demo"], capture_output=True, text=True, env=env, check=False
        )
        return run, out

    DUMP = (
        'for a in "$@"; do case $a in --dump-dom) cat <<"EOF"\n<textarea id="out">'
        + SVG.replace("<", "&lt;").replace(">", "&gt;")
        + "</textarea>\nEOF\nexit 0;; esac; done\n"
    )

    def test_failed_screenshot_is_an_error(self):
        for script in RENDER_PY:
            with self.subTest(script=script.relative_to(ROOT)):
                run, out = self.run_render(script, self.DUMP + 'echo "screenshot crashed" >&2; exit 3\n', True)
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("demo: PNG preview not rendered (Chrome exit 3)", run.stderr)
                self.assertIn("screenshot crashed", run.stderr)
                self.assertFalse((out / "demo.png").exists())  # the old preview is gone, not passed off as new
                self.assertTrue((out / "demo.svg").exists())

    def test_export_failure_reports_chrome(self):
        for script in RENDER_PY:
            with self.subTest(script=script.relative_to(ROOT)):
                run, _ = self.run_render(script, 'echo "no display" >&2; exit 5\n', False)
                self.assertNotEqual(run.returncode, 0)
                self.assertIn("demo: export failed (Chrome exit 5)", run.stderr)
                self.assertIn("no display", run.stderr)

    def test_export_without_preview_succeeds(self):
        for script in RENDER_PY:
            with self.subTest(script=script.relative_to(ROOT)):
                run, out = self.run_render(script, self.DUMP, False)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn("demo: 10x10", run.stdout)
                self.assertTrue((out / "demo.svg").read_text().startswith("<svg"))


if __name__ == "__main__":
    unittest.main()
