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

    def test_wall_is_the_same_for_the_same_seed(self) -> None:
        wall = {"type": "wall", "rows": 3, "cols": 2, "seed": 5}
        pages = []
        for _ in range(2):
            self.assertEqual(self.build(spec([{"items": [SHOT, wall]}])).returncode, 0)
            pages.append(Path(self.manifest()[0]["html"]).read_text(encoding="utf-8"))
        self.assertEqual(pages[0], pages[1])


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
