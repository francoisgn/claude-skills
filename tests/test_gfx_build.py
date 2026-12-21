"""Tests sans réseau ni navigateur de appstore-visuals/gfx/build.py : pages, manifeste, règles bloquantes."""

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

GFX = Path(__file__).resolve().parents[1] / "plugins/app-publish/skills/appstore-visuals/gfx"
BUILD = GFX / "build.py"
EXAMPLE = GFX / "examples/kadbix-nuit.json"


def png(path: Path, width: int = 414, height: int = 900) -> None:
    """Écrit un PNG gris uni valide, de la taille demandée."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    rows = (b"\x00" + b"\x80" * width) * height
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def spec(frames: list[dict], **extra) -> dict:
    return {
        "theme": "nuit",
        "icon": "icon.png",
        "captures_dir": "shots",
        "captures": {"home": "home.png"},
        "series": {"w": 1320, "h": 2868, "frames": frames},
        **extra,
    }


SHOT = {"type": "shot", "src": "home", "x": 180, "y": 720, "w": 960}
TEXT = {"type": "html", "html": "<p>brand</p>"}


class BuildTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name) / "project"
        png(self.project / "icon.png", 64, 64)
        png(self.project / "shots/home.png")
        self.out = Path(self.tmp.name) / "out"

    def build(self, data: dict) -> subprocess.CompletedProcess:
        path = Path(self.tmp.name) / "set.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(BUILD), str(path), "--project", str(self.project), "--out", str(self.out)],
            capture_output=True,
            text=True,
            check=False,
        )

    def manifest(self) -> list[dict]:
        return json.loads((self.out / "manifest.json").read_text(encoding="utf-8"))

    def test_series_is_cut_into_exact_size_clips(self) -> None:
        result = self.build(
            spec([{"caption": "A", "items": [SHOT]}, {"caption": "B", "items": [SHOT]}, {"items": [TEXT]}])
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        entry = self.manifest()[0]
        self.assertEqual((entry["w"], entry["h"], entry["in_use"]), (3960, 2868, 2))
        self.assertEqual(
            [(c["x"], c["w"], c["h"]) for c in entry["clips"]],
            [(0, 1320, 2868), (1320, 1320, 2868), (2640, 1320, 2868)],
        )
        self.assertEqual([c["name"] for c in entry["clips"]], ["capture-01", "capture-02", "capture-03"])
        self.assertIn("2 of 3 screenshots show the app in use", result.stdout)

    def test_majority_rule_blocks_a_set_with_too_few_in_use_screenshots(self) -> None:
        result = self.build(spec([{"items": [SHOT]}, {"items": [TEXT]}]))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("majority rule (guideline 2.3.3): 1 of 2", result.stderr)
        self.assertFalse((self.out / "manifest.json").exists())

    def test_in_use_can_be_forced_per_frame(self) -> None:
        result = self.build(spec([{"items": [SHOT], "in_use": False}, {"items": [SHOT]}, {"items": [SHOT]}]))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.manifest()[0]["in_use"], 2)

    def test_missing_capture_stops_the_build(self) -> None:
        data = spec([{"items": [SHOT]}])
        data["captures"]["home"] = "absent.png"
        result = self.build(data)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("missing files", result.stderr)
        self.assertIn("absent.png", result.stderr)

    def test_asset_keeps_its_safe_area_and_marks_the_guarded_block(self) -> None:
        asset = {
            "id": "entete",
            "class": "jaune",
            "w": 3840,
            "h": 1646,
            "safe": [1097, 493, 1646, 661],
            "items": [{"type": "html", "x": 1097, "y": 493, "w": 1646, "h": 661, "safe": True, "html": "<b>x</b>"}],
        }
        result = self.build(spec([{"items": [SHOT]}], assets=[asset]))
        self.assertEqual(result.returncode, 0, result.stderr)
        entry = self.manifest()[1]
        self.assertEqual(
            (entry["id"], entry["w"], entry["h"], entry["safe"]), ("entete", 3840, 1646, [1097, 493, 1646, 661])
        )
        page = Path(entry["html"]).read_text(encoding="utf-8")
        self.assertIn('class="asset jaune"', page)
        self.assertIn('class="box must-safe"', page)

    def test_loupe_scales_from_the_capture_width(self) -> None:
        loupe = {"type": "loupe", "src": "home", "x": 0, "y": 0, "w": 828, "h": 100, "cx": 0, "cy": 50, "cw": 207}
        result = self.build(spec([{"items": [loupe]}]))
        self.assertEqual(result.returncode, 0, result.stderr)
        page = Path(self.manifest()[0]["html"]).read_text(encoding="utf-8")
        # 207 px de capture sur 828 px : échelle 4, donc image de 1656 px décalée de 200 px vers le haut.
        self.assertIn("width:1656px;margin-left:0px;margin-top:-200px", page)

    def test_relative_project_and_out_give_absolute_page_paths(self) -> None:
        # render.js ouvre « file:// » + html : un chemin relatif y est une URL invalide.
        path = Path(self.tmp.name) / "set.json"
        path.write_text(json.dumps(spec([{"items": [SHOT]}])), encoding="utf-8")
        for args, out in (([], "build/appstore-gfx/set"), (["--out", "relative"], "relative")):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, str(BUILD), str(path), "--project", ".", *args],
                    cwd=self.project,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                manifest = json.loads((self.project / out / "manifest.json").read_text(encoding="utf-8"))
                page = Path(manifest[0]["html"])
                self.assertTrue(page.is_absolute(), page)
                self.assertTrue(page.is_file(), page)

    def test_wall_is_the_same_for_the_same_seed(self) -> None:
        wall = {"type": "wall", "rows": 3, "cols": 2, "seed": 5}
        pages = []
        for _ in range(2):
            self.assertEqual(self.build(spec([{"items": [SHOT, wall]}])).returncode, 0)
            pages.append(Path(self.manifest()[0]["html"]).read_text(encoding="utf-8"))
        self.assertEqual(pages[0], pages[1])


class SizesTest(BuildTest):
    def test_screenshot_size_must_be_one_apple_accepts(self) -> None:
        data = spec([{"items": [SHOT]}])
        data["series"]["w"] = 1300
        result = self.build(data)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("screenshots 1300 x 2868: not a size Apple accepts", result.stderr)

    def test_landscape_and_size_check_off_are_accepted(self) -> None:
        landscape = spec([{"items": [SHOT]}])
        landscape["series"].update(w=2853, h=2007)
        self.assertEqual(self.build(landscape).returncode, 0)
        odd = spec([{"items": [SHOT]}])
        odd["series"].update(w=1300, size_check=False)
        self.assertEqual(self.build(odd).returncode, 0)

    def test_asset_kind_checks_size_and_safe_area(self) -> None:
        asset = {"id": "recherche", "kind": "search", "w": 1920, "h": 1280, "safe": [418, 382, 1084, 515], "items": []}
        self.assertEqual(self.build(spec([{"items": [SHOT]}], assets=[asset])).returncode, 0)
        wrong_safe = dict(asset, safe=[836, 765, 2168, 1030])
        result = self.build(spec([{"items": [SHOT]}], assets=[wrong_safe]))
        self.assertIn("safe area [836, 765, 2168, 1030] differs from Apple's [418, 382, 1084, 515]", result.stderr)
        wrong_size = dict(asset, kind="header")
        result = self.build(spec([{"items": [SHOT]}], assets=[wrong_size]))
        self.assertIn("1920 x 1280 is not a header size", result.stderr)

    def test_kicker_and_caption_style_reach_the_page(self) -> None:
        frame = {"kicker": "Rubrique", "caption": "Titre", "caption_style": "top:230px", "items": [SHOT]}
        self.assertEqual(self.build(spec([frame])).returncode, 0)
        page = Path(self.manifest()[0]["html"]).read_text(encoding="utf-8")
        self.assertIn('<div class="k">Rubrique</div><h1 style="top:230px">Titre</h1>', page)


class ExamplesBuildTest(unittest.TestCase):
    def test_every_example_names_a_theme_that_exists_and_apple_sizes(self) -> None:
        examples = sorted((GFX / "examples").glob("*.json"))
        self.assertGreaterEqual(len(examples), 3)
        sizes = json.loads((GFX / "sizes.json").read_text(encoding="utf-8"))
        accepted = [size for group in sizes["screenshots"].values() for size in group]
        for path in examples:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue((GFX / "themes" / f"{data['theme']}.css").is_file(), path.name)
            self.assertIn([data["series"]["w"], data["series"]["h"]], accepted, path.name)
            for asset in data.get("assets", []):
                self.assertIn(asset["kind"], sizes["assets"], path.name)


class ExampleTest(unittest.TestCase):
    def test_example_matches_apple_sizes_and_the_majority_rule(self) -> None:
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual((data["series"]["w"], data["series"]["h"]), (1320, 2868))
        frames = data["series"]["frames"]
        in_use = sum(any(it["type"] in ("shot", "loupe") for it in fr.get("items", [])) for fr in frames)
        self.assertGreater(in_use * 2, len(frames))
        sizes = {a["id"]: (a["w"], a["h"], a["safe"]) for a in data["assets"]}
        self.assertEqual(sizes["entete"], (3840, 1646, [1097, 493, 1646, 661]))
        self.assertEqual(sizes["recherche"], (3840, 2560, [836, 765, 2168, 1030]))


if __name__ == "__main__":
    unittest.main()
