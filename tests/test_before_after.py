"""Run from the skill directory with: python -m unittest tests.test_before_after"""
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import before_after  # noqa: E402
import preview_sizes  # noqa: E402

SIZE = (390, 844)


def picture(path, width, height, gray=200):
    """The smallest real PNG of that size."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = (b"\0" + bytes([gray]) * width) * height
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
    return path


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def page(self, name, text, extra=""):
        path = self.dir / name
        path.write_text(f"<!doctype html><html><head><title>Home</title></head><body>{extra}<p>{text}</p></body></html>",
                        encoding="utf-8")
        return path

    def run_tool(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/before_after.py"), str(self.dir / "sheet.html"),
                               *map(str, args)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")


class Shapes(Fixture):
    def test_different_shapes_are_refused(self):
        done = self.run_tool("--pair", "Home", picture(self.dir / "a.png", 390, 844), picture(self.dir / "b.png", 430, 932))
        self.assertEqual(done.returncode, 2)
        self.assertIn("390 × 844", done.stderr)
        self.assertIn("430 × 932", done.stderr)
        self.assertFalse((self.dir / "sheet.html").exists())

    def test_double_resolution_is_the_same_shape(self):
        done = self.run_tool("--pair", "Home", picture(self.dir / "a.png", 390, 844), picture(self.dir / "b.png", 780, 1688))
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_phone_picture_fits_a_page_at_its_rounded_size(self):
        # 1080 x 2400 at a density of 2.625 is 411.4 x 914.3 in CSS pixels.
        shot = picture(self.dir / "phone.png", 1080, 2400)
        page = self.page("new.html", "New")
        self.assertEqual(self.run_tool("--size", "411x914", "--pair", "Home", shot, page).returncode, 0)
        self.assertEqual(self.run_tool("--force", "--size", "390x844", "--pair", "Home", shot, page).returncode, 2)

    def test_a_broken_picture_is_named(self):
        (self.dir / "bad.png").write_bytes(b"not a picture")
        done = self.run_tool("--pair", "Home", self.dir / "bad.png", self.page("new.html", "New"))
        self.assertEqual(done.returncode, 2)
        self.assertIn("bad.png", done.stderr)
        self.assertNotIn("Traceback", done.stderr)


class Sheet(Fixture):
    def pairs(self, count=1):
        look = "<!-- look: a warm paper ground -->"
        return [(f"Screen {i}", self.page("old.html", "OLD"), self.page("new.html", "NEW", look), "Reads the total first")
                for i in range(1, count + 1)]

    def test_labels_and_note_are_shown_in_order(self):
        page, key = before_after.sheet(self.pairs(), SIZE)
        self.assertEqual(key, {})
        self.assertIn("Reads the total first", page)
        self.assertLess(page.index("Before</figcaption>"), page.index("After</figcaption>"))
        self.assertLess(page.index("OLD"), page.index("NEW"))

    def test_blind_sheet_hides_the_labels(self):
        page, key = before_after.sheet(self.pairs(), SIZE, seed=7)
        self.assertNotRegex(page, r"(?i)before|after|old\.html|new\.html")
        self.assertNotIn("warm paper", page)
        self.assertNotIn("Reads the total first", page)
        self.assertEqual(set(key["1"]), {"left", "right"})

    def test_the_key_tells_the_truth(self):
        page, key = before_after.sheet(self.pairs(12), SIZE, seed=7)
        shown = re.findall(r"&lt;p&gt;(OLD|NEW)&lt;/p&gt;", page)
        self.assertEqual(len(shown), 24)
        want = {"before": "OLD", "after": "NEW"}
        for i in range(12):
            sides = key[str(i + 1)]
            self.assertEqual([want[sides["left"]], want[sides["right"]]], shown[2 * i:2 * i + 2])
        self.assertEqual({sides["left"] for sides in key.values()}, {"before", "after"})

    def test_blind_sides_depend_only_on_the_seed(self):
        pairs = self.pairs(8)
        self.assertEqual(before_after.sheet(pairs, SIZE, seed=7)[1], before_after.sheet(pairs, SIZE, seed=7)[1])
        self.assertNotEqual(before_after.sheet(pairs, SIZE, seed=7)[1], before_after.sheet(pairs, SIZE, seed=8)[1])

    def test_two_outputs_need_two_files(self):
        """The key would replace the sheet that it belongs to."""
        done = self.run_tool("--pair", "Home", self.page("old.html", "Old"), self.page("new.html", "New"), "--blind", self.dir / "sheet.html")
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertIn("Two outputs have the same path", done.stderr)
        self.assertFalse((self.dir / "sheet.html").exists())

    def test_the_key_is_saved_apart_and_kept(self):
        old, new, key = self.page("old.html", "OLD"), self.page("new.html", "NEW"), self.dir / "key.json"
        done = self.run_tool("--pair", "Home", old, new, "--blind", key)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(sorted(json.loads(key.read_text())["1"].values()), ["after", "before"])
        self.assertNotIn("before", done.stdout.lower())
        (self.dir / "sheet.html").unlink()
        self.assertEqual(self.run_tool("--pair", "Home", old, new, "--blind", key).returncode, 2)


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Capture(Fixture):
    def test_html_and_picture_can_be_paired(self):
        shot = self.dir / "both.png"
        done = self.run_tool("--pair", "Home", picture(self.dir / "a.png", 780, 1688), self.page("b.html", "New"), "--capture", shot)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertGreater(before_after.png_size(shot)[0], 780)

    def test_a_side_that_fails_is_named(self):
        sides = self.page("old.html", "Old"), self.page("new.html", "New", "<script>orders.map(String)</script>")
        pairs = ["--pair", "Home", *sides, "--pair", "Row", picture(self.dir / "a.png", 390, 844), sides[1], "--capture", self.dir / "both.png"]
        said = self.run_tool(*pairs).stdout
        self.assertIn("1 · Home, after: Uncaught ReferenceError: orders is not defined", said)
        self.assertIn("2 · Row, after: Uncaught ReferenceError", said)
        self.assertNotIn("before:", said)
        key = self.dir / "key.json"
        said = self.run_tool(*pairs, "--force", "--blind", key, "--seed", "7").stdout
        self.assertNotRegex(said, "before|after")
        for number, sides in json.loads(key.read_text(encoding="utf-8")).items():
            place = "left" if sides["left"] == "after" else "right"
            self.assertRegex(said, rf"{number} · \w+, {place}: Uncaught ReferenceError")

    def test_the_page_finds_the_size_of_the_phone_when_it_loads(self):
        turned = self.page("a.html", "Old", "<script>if (innerWidth < 300) narrow()</script>"), self.page("b.html", "New", "<script>if (innerWidth > 300) wide()</script>")
        done = self.run_tool("--pair", "Home", *turned, "--capture", self.dir / "both.png")
        self.assertNotIn("narrow is not defined", done.stdout)
        self.assertIn("wide is not defined", done.stdout)

    def test_two_pictures_need_no_waiting(self):
        shot = self.dir / "both.png"
        done = subprocess.run([sys.executable, str(ROOT / "scripts/before_after.py"), str(self.dir / "s.html"), "--capture", str(shot),
                               "--pair", "Home", str(picture(self.dir / "a.png", 390, 844)), str(picture(self.dir / "b.png", 390, 844))],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertGreater(before_after.png_size(shot)[1], 844)

    def test_the_picture_is_sharp_and_ends_with_the_sheet(self):
        """People open it on screens with two pixels to a point, often on a phone."""
        shot = self.dir / "both.png"
        done = self.run_tool("--pair", "Row", picture(self.dir / "a.png", 780, 600), picture(self.dir / "b.png", 780, 600), "--capture", shot)
        self.assertEqual(done.returncode, 0, done.stderr)
        width, height = before_after.png_size(shot)
        self.assertEqual(width, 2 * (2 * 390 + 64))
        self.assertLess(height, 2 * (300 + 260))


if __name__ == "__main__":
    unittest.main()
