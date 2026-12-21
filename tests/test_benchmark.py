"""Tests sans réseau de appstore-visuals/scripts/benchmark.py : recherche, téléchargement, planche, index."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "plugins/app-publish/skills/appstore-visuals/scripts/benchmark.py"
spec = importlib.util.spec_from_file_location("benchmark", SCRIPT)
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)

APP = {
    "trackName": "Things 3",
    "trackId": 904237743,
    "sellerName": "Cultured Code",
    "primaryGenreName": "Productivity",
    "screenshotUrls": ["https://is1-ssl.mzstatic.com/a/1.jpg", "https://is1-ssl.mzstatic.com/a/2.png"],
    "ipadScreenshotUrls": ["https://is1-ssl.mzstatic.com/a/ipad.jpg"],
}


def fake(results):
    calls = []

    def get(url: str) -> bytes:
        calls.append(url)
        return json.dumps({"results": results}).encode() if "itunes.apple.com" in url else b"image:" + url.encode()

    return get, calls


class BenchmarkTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name)

    def test_search_url_carries_term_country_and_one_result(self) -> None:
        url = benchmark.search_url("Things 3", "fr")
        self.assertTrue(url.startswith("https://itunes.apple.com/search?"))
        self.assertIn("term=Things+3", url)
        self.assertIn("country=fr", url)
        self.assertIn("limit=1", url)

    def test_collect_downloads_in_display_order_and_writes_the_sheet(self) -> None:
        get, calls = fake([APP])
        entry = benchmark.collect("things", "fr", self.out, ipad=False, get=get)
        self.assertEqual((entry["name"], entry["screenshots"], entry["device"]), ("Things 3", 2, "iphone"))
        self.assertEqual(calls[1:], APP["screenshotUrls"])
        self.assertEqual((self.out / "things-3/01.jpg").read_bytes(), b"image:https://is1-ssl.mzstatic.com/a/1.jpg")
        self.assertTrue((self.out / "things-3/02.png").is_file())
        page = (self.out / entry["sheet"]).read_text(encoding="utf-8")
        self.assertLess(page.index("things-3/01.jpg"), page.index("things-3/02.png"))
        self.assertIn("Things 3 · Cultured Code · 2 captures", page)

    def test_ipad_takes_the_ipad_set(self) -> None:
        get, calls = fake([APP])
        entry = benchmark.collect("things", "fr", self.out, ipad=True, get=get)
        self.assertEqual((entry["screenshots"], entry["device"]), (1, "ipad"))
        self.assertEqual(calls[1:], APP["ipadScreenshotUrls"])

    def test_unknown_app_gives_none_and_writes_nothing(self) -> None:
        get, _ = fake([])
        self.assertIsNone(benchmark.collect("nope", "fr", self.out, ipad=False, get=get))
        self.assertEqual(list(self.out.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
