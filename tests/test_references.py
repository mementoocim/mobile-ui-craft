"""Run from the skill directory with: python -m unittest tests.test_references"""
from datetime import date
import http.server
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import find_references  # noqa: E402
import preview_sizes  # noqa: E402


def png(width, height):
    def part(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 1, 0, 0, 0, 0))
            + part(b"IDAT", zlib.compress(b"".join(b"\0" + bytes((width + 7) // 8) for _ in range(height)))) + part(b"IEND", b""))


PAGE = """<title>Counting stock · Help</title><header><img src="/logo.svg"><img src="data:image/png;base64,AA=="></header>
<img src="/shot-300.png" srcset="/shot-300.png 300w, /shot-1200.png 1200w, /shot-600.png 600w" alt="">"""
MIXED = """<title>Pick &lt;b&gt; list</title><img src="/logo-64.png"><img src="/vector.svg"><img src="/icon-512.png">
<img src="/phone.png" alt="List"><img src="/gone.png">"""
WIDE = '<title>Wide</title><img src="/wide.png"><img src="/phone.png">'
STORE_PAGE = "<title>App</title>" + "".join(f'<img src="/logo-64.png?{i}">' for i in range(9)) + '<img src="/phone.png">'
STORE = {"results": [
    {"trackName": name, "trackViewUrl": f"https://apps.example/{name}?uo=4", "userRatingCount": count, "primaryGenreName": "Business",
     "screenshotUrls": [f"{{here}}/art/{name}-{i}.png/392x696bb.jpg" for i in range(1, 6)]}
    for name, count in (("tiny", 3), ("middle", 1200), ("large", 90000))]}
LIBRARY = {"results": [
    {"url": "{here}/good", "title": "Counting stock", "description": "Two steps", "headings": [], "excerpt": ""},
    {"url": "{here}/mixed", "title": "Sign in to your account", "description": "Watch a stock", "headings": [], "excerpt": ""}]}


class Site(http.server.BaseHTTPRequestHandler):
    seen = []

    def reply(self, status, body=b"", kind="text/html; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def filled(self, data):
        return json.dumps(data).replace("{here}", f"http://127.0.0.1:{self.server.server_port}")

    def do_GET(self):
        path = urlparse(self.path).path
        self.seen.append((self.path, dict(self.headers)))
        sizes = {"/shot-1200.png": (1200, 2600), "/logo-64.png": (64, 64), "/icon-512.png": (512, 512), "/phone.png": (390, 844),
                 "/wide.png": (900, 500)}
        pages = {"/good": PAGE, "/mixed": MIXED, "/wide": WIDE, "/app": STORE_PAGE}
        if path in pages:
            self.reply(200, pages[path].encode())
        elif path in sizes:
            self.reply(200, png(*sizes[path]), "image/png")
        elif path.startswith("/art/"):
            self.reply(200, png(300, 650), "image/png")
        elif path == "/store":
            self.reply(200, self.filled(STORE).encode(), "text/javascript")
        elif path == "/refused":
            self.reply(403, b"no")
        elif path == "/silent":
            time.sleep(4)
        elif path == "/drip":
            self.send_response(200)
            self.end_headers()
            for _ in range(40):
                try:
                    self.wfile.write(b" ")
                    self.wfile.flush()
                    time.sleep(0.1)
                except OSError:
                    break
        else:
            self.reply(404)

    def do_POST(self):
        self.seen.append((self.path, dict(self.headers), json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        answer = {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": self.filled(LIBRARY)}]}}
        self.reply(200, json.dumps(answer).encode(), "application/json")

    def log_message(self, *_):
        pass


class Local(unittest.TestCase):
    """A small web site on this computer. Nothing here reaches the internet."""

    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Site)
        cls.server.daemon_threads = True
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.here = f"http://127.0.0.1:{cls.server.server_port}"
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def setUp(self):
        Site.seen.clear()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name in ("STORE", "LIBRARY"):
            patch = mock.patch.object(find_references, name, f"{self.here}/{name.lower()}")
            patch.start()
            self.addCleanup(patch.stop)


class Pictures(Local):
    def test_largest_picture_is_chosen(self):
        self.assertEqual(find_references.pictures(PAGE, self.here), [self.here + "/shot-1200.png"])

    def test_one_picture_in_several_formats_is_taken_once(self):
        page = """<picture><source srcset="a-300.webp 300w, a-600.webp 600w" type="image/webp"><source srcset="a.avif 900w" type="image/avif">
        <img src="a-small.jpg"></picture> <img data-src="late.jpg" src="data:image/gif;base64,R0" width="640"> <img src="b.png 1x" srcset="b.png 1x, b@2x.png 2x">"""
        self.assertEqual(find_references.pictures(page, "https://help.example/a/list"),
                         [f"https://help.example/a/{n}" for n in ("a-600.webp", "late.jpg", "b@2x.png")])

    def test_addresses_inside_a_network_are_left_alone(self):
        page = '<img src="http://localhost/a.png"><img src="http://169.254.169.254/b.png"><img src="file:///c.png"><img src="//cdn.example/d.png">'
        self.assertEqual(find_references.pictures(page, "https://help.example/x"), ["https://cdn.example/d.png"])

    def test_sizes_are_read_from_the_file(self):
        jpeg = b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc2\x00\x0b\x08\x05\x14\x02\x56\x01\x01\x11\x00"
        webp = b"RIFF\x00\x00\x00\x00WEBPVP8X\x0a\x00\x00\x00\x00\x00\x00\x00\x55\x02\x00\x13\x05\x00"
        lossy = b"RIFF\x00\x00\x00\x00WEBPVP8 \x0a\x00\x00\x00\x00\x00\x00\x9d\x01\x2a\x56\x02\x14\x05"
        lossless = b"RIFF\x00\x00\x00\x00WEBPVP8L\x0a\x00\x00\x00\x2f" + (597 | 1299 << 14).to_bytes(4, "little")
        for data, kind in ((png(598, 1300), "png"), (jpeg, "jpeg"), (webp, "webp"), (lossy, "webp"), (lossless, "webp")):
            with self.subTest(kind=kind, data=data[:20]):
                self.assertEqual(find_references.measure(data), (kind, 598, 1300))
        for data in (b"<html>", b"", b"\xff\xd8\xff", b"RIFF\x00\x00\x00\x00WEBP"):
            self.assertIsNone(find_references.measure(data))


class Gather(Local):
    def test_small_and_vector_images_are_ignored(self):
        items, skipped = find_references.gather([self.here + "/mixed"])
        self.assertEqual([(i["width"], i["height"], i["title"], i["page"]) for i in items], [(390, 844, "Pick <b> list", self.here + "/mixed")])
        self.assertEqual(skipped, [])

    def test_a_refusing_site_is_skipped(self):
        items, skipped = find_references.gather([self.here + "/refused", self.here + "/good"])
        self.assertEqual(len(items), 1)
        self.assertEqual(skipped, [f"{self.here}/refused: skipped, the site answered 403"])
        self.assertEqual([path for path, *_ in Site.seen].count("/refused"), 1)

    def test_a_silent_site_does_not_hold_the_work(self):
        self.assertLessEqual(find_references.WAIT + find_references.PATIENCE, 20)
        with mock.patch.object(find_references, "WAIT", 1.5), mock.patch.object(find_references, "PATIENCE", 0.6):
            began = time.monotonic()
            items, skipped = find_references.gather([self.here + "/silent", self.here + "/drip", self.here + "/good"])
            self.assertLess(time.monotonic() - began, 3)
        self.assertEqual(len(items), 1)
        self.assertEqual([line.split(": ", 1)[1] for line in skipped], ["skipped, no answer in time"] * 2)

    def test_phone_pictures_come_first_and_everyone_gets_a_turn(self):
        items, _ = find_references.gather([self.here + "/wide", self.here + "/good"], limit=2)
        self.assertEqual([(i["title"], i["width"]) for i in items], [("Wide", 390), ("Counting stock · Help", 1200)])

    def test_screens_after_a_row_of_badges_are_found(self):
        self.assertEqual(len(find_references.gather([self.here + "/app"])[0]), 1)

    def test_a_page_without_a_usable_picture_is_named(self):
        _, skipped = find_references.gather([{"page": "https://x.example", "title": "X", "pictures": [self.here + "/logo-64.png"]}])
        self.assertEqual(skipped, ["https://x.example: skipped, no picture large enough to read"])


class Search(Local):
    def test_apps_in_wide_use_keep_the_stores_order_and_the_rest_follow(self):
        found, skipped = find_references.search("stock count")
        self.assertEqual([f["title"] for f in found[:3]], ["middle", "large", "tiny"])
        self.assertEqual(found[0]["pictures"][0], f"{self.here}/art/middle-1.png/600x1300bb.jpg")
        self.assertEqual((found[1]["note"], found[1]["page"]), ("90,000 ratings, Business", "https://apps.example/large"))
        self.assertEqual(skipped, [])

    def test_library_pages_without_most_of_the_words_are_left_out(self):
        found, _ = find_references.search("stock count")        # "account" is not a count
        self.assertEqual(found[3:], [f"{self.here}/good"])

    def test_requests_carry_nothing_personal(self):
        find_references.search("stock count")
        store = next(s for s in Site.seen if s[0].startswith("/store"))
        asked = next(s for s in Site.seen if s[0] == "/library")
        self.assertEqual(parse_qs(urlparse(store[0]).query), {"term": ["stock count"], "entity": ["software"], "limit": ["15"]})
        self.assertEqual(asked[2]["params"], {"name": "lazyweb_search", "arguments": {"search_query": "stock count"}})
        for sent in (store[1], asked[1]):
            self.assertEqual(sent["User-Agent"], "design-reference-check/1.0")
            self.assertEqual(set(sent) & {"Referer", "Cookie", "Authorization", "From"}, set())

    def test_a_search_that_refuses_is_skipped(self):
        with mock.patch.object(find_references, "STORE", self.here + "/refused"):
            found, skipped = find_references.search("stock count")
        self.assertEqual((found, skipped), ([f"{self.here}/good"], ["App Store search: skipped, the site answered 403. It limits searches, so try again in a minute"]))


class Sheet(Local):
    def run_tool(self, *args):
        # Port 9 answers nothing, so the search never leaves this computer.
        env = {**os.environ, "HTTPS_PROXY": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9", "no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"}
        return subprocess.run([sys.executable, str(ROOT / "scripts/find_references.py"), *map(str, args)], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")

    def test_each_picture_has_its_source_and_nothing_is_loaded_later(self):
        items, _ = find_references.gather([self.here + "/mixed"])
        page = find_references.sheet(items, date(2026, 12, 22))
        self.assertIn("Pick &lt;b&gt; list", page)
        self.assertIn(f'href="{self.here}/mixed"', page)
        self.assertIn("opened 2026-12-22", page)
        self.assertNotRegex(page, r'src="(?!data:)')

    def test_wrong_input(self):
        out = self.dir / "sheet.html"
        self.assertEqual(self.run_tool(out).returncode, 2)
        self.assertEqual(self.run_tool(out, "--page", "file:///etc/hosts").returncode, 2)
        out.write_text("mine")
        self.assertEqual(self.run_tool(out, "--page", self.here + "/good").returncode, 2)
        self.assertEqual(out.read_text(), "mine")

    def test_nothing_reached_is_said(self):
        done = self.run_tool(self.dir / "sheet.html", "--search", "stock count")
        self.assertEqual(done.returncode, 3)
        self.assertIn("No pictures", done.stdout)
        self.assertIn("App Store search: skipped", done.stdout)
        self.assertFalse((self.dir / "sheet.html").exists())

    @unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
    def test_sheet_and_picture_are_written(self):
        out, shot = self.dir / "sheet.html", self.dir / "sheet.png"
        done = self.run_tool(out, "--page", self.here + "/good", "--page", self.here + "/refused", "--capture", shot)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn(f"1  Counting stock · Help  {self.here}/good", done.stdout)
        self.assertIn("skipped, the site answered 403", done.stdout)
        self.assertEqual(find_references.measure(shot.read_bytes())[0], "png")


if __name__ == "__main__":
    unittest.main()
