"""Run from the skill directory with: python -m unittest tests.test_close_up"""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import close_up  # noqa: E402
import preview_sizes  # noqa: E402

# One black line, one CSS pixel wide, 100 px from the left. The rest is white.
RULE = """<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>body{margin:0;background:#fff}
i{position:absolute;left:100px;top:0;width:1px;height:100vh;background:#000}</style></head><body><i></i>%s</body></html>"""


def pixels(path):
    """Rows of (r, g, b) from an 8-bit PNG without interlacing, which is what Chrome writes."""
    data, at, body = path.read_bytes(), 8, b""
    while at < len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        if kind == b"IHDR":
            width, height, _, color = struct.unpack(">IIBB", data[at + 8:at + 18])
        if kind == b"IDAT":
            body += data[at + 8:at + 8 + length]
        at += length + 12
    step, raw = {2: 3, 6: 4}[color], zlib.decompress(body)
    rows, before = [], bytearray(width * step)
    for y in range(height):
        start = y * (width * step + 1)
        method, row = raw[start], bytearray(raw[start + 1:start + 1 + width * step])
        for i in range(len(row)):
            left = row[i - step] if i >= step else 0
            up, corner = before[i], before[i - step] if i >= step else 0
            if method == 1:
                row[i] = (row[i] + left) & 255
            elif method == 2:
                row[i] = (row[i] + up) & 255
            elif method == 3:
                row[i] = (row[i] + (left + up) // 2) & 255
            elif method == 4:
                guess = left + up - corner
                near = min((abs(guess - left), 0, left), (abs(guess - up), 1, up), (abs(guess - corner), 2, corner))[2]
                row[i] = (row[i] + near) & 255
        rows.append([tuple(row[x * step:x * step + 3]) for x in range(width)])
        before = row
    return rows


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def page(self, name="home.html", more=""):
        path = self.dir / name
        path.write_text(RULE % more, encoding="utf-8")
        return path

    def run_tool(self, *args, **env):
        return subprocess.run([sys.executable, str(ROOT / "scripts/close_up.py"), *map(str, args)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", env={**os.environ, **env})


class Arguments(Fixture):
    def test_never_replaces_a_page_or_an_earlier_picture(self):
        page, shot = self.page(), self.dir / "shot.png"
        shot.write_bytes(b"earlier")
        self.assertEqual(self.run_tool(page, page).returncode, 2)
        self.assertEqual(self.run_tool(shot, page).returncode, 2)
        self.assertEqual(shot.read_bytes(), b"earlier")

    def test_no_browser_is_not_a_pass(self):
        done = self.run_tool(self.dir / "shot.png", self.page(), MOBILE_UI_CRAFT_BROWSER="no-such-browser")
        self.assertEqual(done.returncode, 3)
        self.assertIn("No Chrome", done.stderr)


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Picture(Fixture):
    def shoot(self, *args):
        done = self.run_tool(self.dir / "shot.png", *args)
        self.assertEqual(done.returncode, 0, done.stderr)
        return pixels(self.dir / "shot.png")

    def test_details_are_drawn_at_twice_the_size(self):
        rows = self.shoot(self.page(), "--size", "320x400")
        x, y = close_up.places(1, (320, 400))[0]["large"]
        line = [rows[y + 300][x + column] for column in range(640)]
        self.assertEqual([i for i, color in enumerate(line) if color == (0, 0, 0)], [200, 201])
        x, y = close_up.places(1, (320, 400))[0]["held"]
        self.assertEqual([i for i in range(320) if rows[y + 200][x + i] == (0, 0, 0)], [100])

    def test_the_blurred_copy_keeps_no_detail(self):
        rows = self.shoot(self.page(), "--size", "320x400")
        x, y = close_up.places(1, (320, 400))[0]["blurred"]
        self.assertGreater(min(min(rows[y + 200][x + i]) for i in range(320)), 200)

    def test_two_looks_make_one_picture(self):
        rows = self.shoot(self.page("a.html"), self.page("b.html"), "--size", "320x300")
        for place in close_up.places(2, (320, 300)):
            x, y = place["large"]
            self.assertEqual(rows[y + 200][x + 200], (0, 0, 0))

    def test_the_state_after_a_tap(self):
        turn = '<button onclick="document.body.style.background=\'#00f\'" style="position:absolute;left:200px;top:9px">Go</button>'
        rows = self.shoot(self.page(more=turn), "--size", "320x300", "--tap", "button")
        x, y = close_up.places(1, (320, 300))[0]["large"]
        self.assertEqual(rows[y + 200][x + 20], (0, 0, 255))

    def test_the_page_finds_the_size_of_the_phone_when_it_loads(self):
        rows = self.shoot(self.page(more='<script>document.body.style.background = innerWidth < 300 ? "#f00" : "#00f"</script>'), "--size", "320x300")
        x, y = close_up.places(1, (320, 300))[0]["held"]
        self.assertEqual(rows[y + 200][x + 20], (0, 0, 255))

    def test_a_tap_that_finds_nothing_names_its_page(self):
        pages = self.page("a.html", '<button id="go">Go</button>'), self.page("b.html")
        done = self.run_tool(self.dir / "shot.png", *pages, "--size", "320x300", "--tap", "#go")
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertEqual(done.stdout.count("b: Nothing to tap at #go"), 1, done.stdout)
        self.assertNotIn("a: ", done.stdout)
        self.assertTrue((self.dir / "shot.png").is_file())

    def test_a_page_that_fails_is_said(self):
        done = self.run_tool(self.dir / "shot.png", self.page(more="<script>orders.map(String)</script>"), "--size", "320x300")
        self.assertIn("orders is not defined", done.stdout)


if __name__ == "__main__":
    unittest.main()
