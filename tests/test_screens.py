"""Run from the skill directory with: python -m unittest tests.test_screens"""
import contextlib
import http.server
import io
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlparse
import urllib.request
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from before_after import png_size  # noqa: E402
import preview_sizes  # noqa: E402
import screens  # noqa: E402
from test_close_up import pixels  # noqa: E402
import web  # noqa: E402

BROWSER = unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")


def png(width, height, shade=0, body=None, kind=0):
    def part(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    row = b"\0" + bytes([shade]) * width
    return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, kind, 0, 0, 0))
            + part(b"IDAT", zlib.compress(body or row * height)) + part(b"IEND", b""))


def poster(kind):
    """What a store shows: "advert" is a headline over a phone that the lower edge cuts off, "slogan" has no phone in it, and "whole" is
    a screen of its own, with a clock and a battery at the top and a card on it that is shaped like a phone."""
    wide, high, left, top, corner = 780, 1688, 120, 480, 80
    blue, white, dark, red = b"\x14\x5a\xdc", b"\xff\xff\xff", b"\x0c\x0c\x0e", b"\xc8\x1e\x1e"
    rows = []
    for y in range(high):
        row = [(0, wide, blue)]
        if kind != "whole" and 150 <= y < 230 and y % 40 < 26:
            row += [(x, x + 30, white) for x in range(150, 620, 52)]
        if kind == "whole" and 34 <= y < 52:
            row += [(60, 74, white), (84, 98, white), (650, 700, white)]
        if kind != "slogan" and y >= top:
            into = max(0, corner - (y - top))
            row.append((left + corner - round((corner ** 2 - into ** 2) ** 0.5), wide - left - corner + round((corner ** 2 - into ** 2) ** 0.5), dark))
            if y >= top + 20:
                row.append((left + 20, wide - left - 20, red if y < top + 170 else white))
                row += [(left + 60, left + 300, dark)] if y >= top + 170 and y % 90 < 16 else []
        line = bytearray()
        for start, end, color in row:
            line[start * 3:end * 3] = color * (end - start)
        rows.append(b"\0" + bytes(line))
    return png(wide, high, body=b"".join(rows), kind=2)


HELP = """<title>Counting stock · Help</title><header><img src="/logo.svg"><img src="data:image/png;base64,AA=="></header>
<img src="/shot-300.png" srcset="/shot-300.png 300w, /shot-1200.png 1200w, /shot-600.png 600w" alt="">"""
MIXED = """<title>Pick &lt;b&gt; list</title><img src="/logo-64.png"><img src="/vector.svg"><img src="/icon-512.png">
<img src="/phone.png" alt="List"><img src="/wide.png"><img src="/gone.png">"""
APPS = {"results": [
    {"trackName": name, "trackViewUrl": f"https://apps.example/{name}?uo=4", "userRatingCount": count, "primaryGenreName": kind,
     "screenshotUrls": [f"{{here}}/art/{name}-{i}.png/392x696bb.jpg" for i in range(1, 8)]}
    for name, count, kind in (("tiny", 3, "Business"), ("puzzle", 90000, "Games"), ("middle", 1200, "Business"), ("large", 90000, "Business"))]}
FOUND = {"results": [
    {"url": "{here}/flow/category/stock", "title": "Stock flows", "kind": "flow"},
    {"url": "{here}/flow/profile", "title": "Alma Set up a profile", "kind": "flow"},
    {"url": "{here}/flow/log", "title": "Alma: Log the count | Lazyweb", "kind": "flow"},
    {"url": "{here}/flow/count", "title": "Sortly — Count stock flow | Lazyweb Design", "kind": "flow"},
    {"url": "{here}/article", "title": "About stock", "kind": "page"}]}
FLOW = "".join(f'<img class="s" src="{{here}}/art/flow-{i}.png?w=600&amp;q=80" loading="lazy" alt="Step {i} of 3">' for i in (1, 2, 3)) + '<img src="/art/other.png" alt="Logo">'


class Site(http.server.BaseHTTPRequestHandler):
    seen, refusals, answers = [], 0, 99

    def reply(self, status, body=b"", kind="text/html; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def filled(self, text):
        return text.replace("{here}", f"http://127.0.0.1:{self.server.server_port}").encode()

    def do_GET(self):
        path = urlparse(self.path).path
        self.seen.append((self.path, dict(self.headers)))
        sizes = {"/shot-1200.png": (1200, 2600), "/logo-64.png": (64, 64), "/icon-512.png": (512, 512), "/phone.png": (390, 844), "/wide.png": (900, 500)}
        pages = {"/help": HELP, "/mixed": MIXED, "/flow/count": FLOW, "/flow/log": FLOW.replace("flow-", "log-"), "/flow/profile": FLOW.replace("flow-", "profile-"), "/flow/category/stock": FLOW, "/article": HELP, "/refusing": '<title>Shut</title><img src="/refused/1.png">', "/empty": "<title>None</title>"}
        if path in pages:
            self.reply(200, self.filled(pages[path]))
        elif path in sizes:
            self.reply(200, png(*sizes[path]), "image/png")
        elif path.startswith("/poster/"):
            self.reply(200, poster(path[8:]), "image/png")
        elif path.startswith("/art/"):
            self.reply(200, png(300, 650, sum(path.split(".png")[0].encode()) % 251), "image/png")
        elif path == "/store" or (path == "/busy" and Site.refusals == 0 and Site.answers > 0):
            Site.answers -= path == "/busy"
            self.reply(200, self.filled(json.dumps(APPS)), "text/javascript")
        elif path in ("/refused", "/busy") or path.startswith("/refused/"):
            Site.refusals = max(0, Site.refusals - 1)
            self.reply(403, b"no")
        elif path == "/silent":
            time.sleep(4)
        elif path == "/leave":
            self.send_response(302)
            self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/phone.png")
            self.end_headers()
        elif path == "/broken-off":
            body = png(390, 844)
            self.send_response(200)
            self.send_header("Content-Length", str(2 * len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif path in ("/drip", "/drip-headers"):
            self.wfile.write(b"HTTP/1.1 200 OK\r\n" + (b"\r\n" if path == "/drip" else b""))
            for _ in range(40):
                try:
                    self.wfile.write(b" " if path == "/drip" else b"X-Slow: 1\r\n")
                    self.wfile.flush()
                    time.sleep(0.1)
                except OSError:
                    break
        else:
            self.reply(404)

    def do_POST(self):
        self.seen.append((self.path, dict(self.headers), json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        if self.path != "/library":
            return self.reply(403, b"no")
        answer = {"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": self.filled(json.dumps(FOUND)).decode()}]}}
        self.reply(200, json.dumps(answer).encode(), "application/json")

    def log_message(self, *_):
        pass


class Local(unittest.TestCase):
    """A small web site on this computer. Nothing here reaches the internet."""
    handler, tool = Site, screens

    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), cls.handler)
        cls.server.daemon_threads = True
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.here = f"http://127.0.0.1:{cls.server.server_port}"
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def setUp(self):
        Site.seen.clear()
        Site.refusals, Site.answers = 0, 99
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name, value in (("STORE", self.here + "/store"), ("LIBRARY", self.here + "/library"), ("AGAIN", 0.2)):
            self.swap(screens, name, value)
        self.swap(web, "NAMED", {"127.0.0.1"})      # the site above stands on this computer

    def swap(self, module, name, value):
        patch = mock.patch.object(module, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def run_tool(self, *words):
        """The tool as a person starts it, in this process, so that it asks the site above."""
        with contextlib.redirect_stdout(io.StringIO()) as said, contextlib.redirect_stderr(io.StringIO()) as wrong, \
                mock.patch.object(sys, "argv", [self.tool.__name__ + ".py", *map(str, words)]):
            try:
                code = self.tool.main()
            except SystemExit as end:
                code = end.code
        return code, said.getvalue(), wrong.getvalue()

    def found(self):
        return json.loads((self.dir / "refs/found.json").read_text(encoding="utf-8"))


class Asking(Local):
    """What every request keeps to, whoever makes it."""

    def ask(self, path, wait=1.5, patience=0.6):
        began = time.monotonic()
        try:
            return web.download(self.here + path if path.startswith("/") else path, began + wait, patience=patience), time.monotonic() - began
        except web.FAILED as problem:
            return web.why(problem), time.monotonic() - began

    def test_a_silent_site_does_not_hold_the_work(self):
        for path in ("/silent", "/drip"):
            with self.subTest(path):
                answer, seconds = self.ask(path)
                self.assertEqual(answer, "no answer in time")
                self.assertLess(seconds, 2)

    def test_an_answer_that_never_begins_does_not_hold_the_work(self):
        """No socket timeout ends headers that drip along or a name lookup that hangs."""
        look_up = socket.getaddrinfo

        def slow(host, *more, **named):
            if host == "slow.example":
                time.sleep(4)
            return look_up(host, *more, **named)
        with mock.patch.object(socket, "getaddrinfo", slow), mock.patch.dict(os.environ, {"no_proxy": "*", "NO_PROXY": "*"}):
            for path in ("/drip-headers", "http://slow.example/a"):
                with self.subTest(path):
                    answer, seconds = self.ask(path)
                    self.assertEqual(answer, "no answer in time")
                    self.assertLess(seconds, 2)

    def test_a_refusal_is_named(self):
        self.assertEqual(self.ask("/refused")[0], "the site answered 403")

    def test_an_answer_that_breaks_off_is_no_answer(self):
        """Half a photograph has the size of the whole one in its first bytes."""
        self.assertEqual(self.ask("/broken-off")[0], "the answer was not readable")

    def test_a_site_cannot_send_the_tool_into_this_computer_or_its_network(self):
        """Pictures and flows are opened where another site says they are."""
        port, own = self.server.server_port, self.dir / "own.png"
        own.write_bytes(png(390, 844))
        with mock.patch.dict(os.environ, {"no_proxy": "*", "NO_PROXY": "*"}):
            web.NAMED.clear()
            for address in (f"http://127.0.0.1:{port}/phone.png", f"http://127.1:{port}/phone.png", f"http://localhost:{port}/phone.png",
                            f"http://0x7f.1:{port}/phone.png", "http://[::1]/a.png", "http://192.168.1.1/a.png", "http://169.254.169.254/a", own.as_uri()):
                with self.subTest(address):
                    self.assertEqual(self.ask(address)[0], "not reachable: an address inside this network")
            self.assertEqual(Site.seen, [])
            web.NAMED.add("localhost")                  # the user named this page, and it leads somewhere else
            # Windows knocks at ::1 first for this name, and takes two seconds to be refused there.
            self.assertEqual(self.ask(f"http://localhost:{port}/leave", 8, 8)[0], "not reachable: an address inside this network")
            self.assertEqual([s[0] for s in Site.seen], ["/leave"])

    def test_a_short_address_is_known_on_every_system(self):
        """Windows looks up no 127.1. There it passed for a name, and a proxy that knows better was asked for it."""
        look_up = socket.getaddrinfo

        def windows(host, *more, **named):
            if host in ("127.1", "0x7f.1"):
                raise socket.gaierror(11001, "getaddrinfo failed")
            return look_up(host, *more, **named)
        for proxy in ("", self.here):
            around = {"http_proxy": proxy, "HTTP_PROXY": proxy, "no_proxy": "" if proxy else "*", "NO_PROXY": "" if proxy else "*"}
            with mock.patch.dict(os.environ, around), mock.patch.object(socket, "getaddrinfo", windows), \
                    mock.patch.object(web, "OPENER", urllib.request.build_opener(web.Redirects)):
                for host in ("127.1", "0x7f.1"):
                    with self.subTest(host, proxy=proxy):
                        self.assertEqual(self.ask(f"http://{host}:{self.server.server_port}/phone.png")[0],
                                         "not reachable: an address inside this network")
        self.assertEqual(Site.seen, [])

    def test_sizes_are_read_from_the_file(self):
        jpeg = b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc2\x00\x0b\x08\x05\x14\x02\x56\x01\x01\x11\x00"
        webp = b"RIFF\x00\x00\x00\x00WEBPVP8X\x0a\x00\x00\x00\x00\x00\x00\x00\x55\x02\x00\x13\x05\x00"
        lossy = b"RIFF\x00\x00\x00\x00WEBPVP8 \x0a\x00\x00\x00\x00\x00\x00\x9d\x01\x2a\x56\x02\x14\x05"
        lossless = b"RIFF\x00\x00\x00\x00WEBPVP8L\x0a\x00\x00\x00\x2f" + (597 | 1299 << 14).to_bytes(4, "little")
        for data, kind in ((png(598, 1300), "png"), (jpeg, "jpeg"), (webp, "webp"), (lossy, "webp"), (lossless, "webp")):
            with self.subTest(kind=kind, data=data[:20]):
                self.assertEqual(web.measure(data), (kind, 598, 1300))
        for data in (b"<html>", b"", b"\xff\xd8\xff", b"RIFF\x00\x00\x00\x00WEBP"):
            self.assertIsNone(web.measure(data))


class Pictures(Local):
    def test_largest_picture_is_chosen(self):
        self.assertEqual(screens.pictures(HELP, self.here), [self.here + "/shot-1200.png"])

    def test_one_picture_in_several_formats_is_taken_once(self):
        page = """<picture><source srcset="a-300.webp 300w, a-600.webp 600w" type="image/webp"><source srcset="a.avif 900w" type="image/avif">
        <img src="a-small.jpg"></picture> <img data-src="late.jpg" src="data:image/gif;base64,R0" width="640"> <img src="b.png 1x" srcset="b.png 1x, b@2x.png 2x">"""
        self.assertEqual(screens.pictures(page, "https://help.example/a/list"),
                         [f"https://help.example/a/{n}" for n in ("a-600.webp", "late.jpg", "b@2x.png")])

    def test_markup_that_no_parser_understands_does_not_end_the_search(self):
        self.assertEqual(screens.pictures('<img src="a.png"><![foo[x]]><p>', "https://help.example/x"), ["https://help.example/a.png"])

    def test_addresses_inside_a_network_are_left_alone(self):
        page = '<img src="http://localhost/a.png"><img src="http://169.254.169.254/b.png"><img src="file:///c.png"><img src="//cdn.example/d.png">'
        self.assertEqual(screens.pictures(page, "https://help.example/x"), ["https://cdn.example/d.png"])


@BROWSER
class Find(Local):
    def test_every_screenshot_of_every_app_and_whole_flows_in_order(self):
        """Version 2 kept five apps and gave each a turn, so a cinema search showed no seat map."""
        code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count")
        self.assertEqual(code, 0, said)
        items = self.found()
        self.assertEqual([(i["from"], i["step"]) for i in items[:3]], [("Sortly — Count stock", n) for n in (1, 2, 3)])
        self.assertEqual([i["from"] for i in items[3:-3]], [name for name in ("middle", "large", "tiny", "puzzle") for _ in range(7)])
        self.assertEqual({i["from"] for i in items[-3:]}, {"Alma: Log the count"}, "one shared word is a guess, so it comes last")
        self.assertIn(f"   1-3    Sortly — Count stock  {self.here}/flow/count", said)
        self.assertIn("   4-10   middle  https://apps.example/middle", said)

    def test_a_flow_about_something_else_is_left_out(self):
        """The library answers a cinema search with a sign in and a ferry. Six such flows filled half of the first sheet."""
        self.run_tool("find", self.dir / "refs", "--search", "Count the stock with an app")
        self.assertEqual(len({i["from"] for i in self.found()} & {"Stock flows", "Alma Set up a profile"}), 0)
        self.assertNotIn("/flow/profile", [s[0] for s in Site.seen])

    def test_a_sheet_holds_what_can_still_be_told_apart(self):
        code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count")
        sheet = self.dir / "refs/sheet-001.png"
        self.assertIn(str(sheet), said)
        width, height = png_size(sheet)
        self.assertLessEqual(width, 2000)
        self.assertLessEqual(height, 1600)
        self.assertGreaterEqual((width - 20) // screens.ACROSS, 150)

    def test_the_name_of_an_app_is_enough_for_its_flows(self):
        self.run_tool("find", self.dir / "refs", "--search", "Sortly")
        self.assertEqual({i["from"] for i in self.found()[:3]}, {"Sortly — Count stock"})

    def test_the_same_screen_is_shown_once_and_numbers_stay_true(self):
        self.run_tool("find", self.dir / "refs", "--search", "stock count", "--search", "count stock")
        first = self.found()
        self.assertEqual(len(first), len({i["small"] for i in first}))
        code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count", "--page", self.here + "/help")
        self.assertEqual(code, 0)
        self.assertEqual(self.found()[:-1], first)
        self.assertIn(f"{len(first) + 1}  ", said)
        self.assertTrue((self.dir / f"refs/sheet-{len(first) + 1:03}.png").is_file())

    def test_a_page_gives_its_pictures_and_no_badges(self):
        self.run_tool("find", self.dir / "refs", "--page", self.here + "/mixed")
        self.assertEqual([(i["from"], i["small"]) for i in self.found()],
                         [("Pick <b> list", self.here + "/phone.png"), ("Pick <b> list", self.here + "/wide.png")])

    def test_more_than_there_is_room_for_is_shared_out(self):
        self.run_tool("find", self.dir / "refs", "--search", "stock count", "--most", "12")
        items = self.found()
        self.assertEqual(len(items), 12)
        self.assertGreater(len({i["from"] for i in items}), 2)

    def test_requests_carry_nothing_personal(self):
        self.run_tool("find", self.dir / "refs", "--search", "stock count", "--country", "ph")
        store = next(s for s in Site.seen if s[0].startswith("/store"))
        asked = next(s for s in Site.seen if s[0] == "/library")
        self.assertEqual(parse_qs(urlparse(store[0]).query), {"term": ["stock count"], "entity": ["software"], "limit": ["25"], "country": ["ph"]})
        self.assertEqual(asked[2]["params"], {"name": "lazyweb_search", "arguments": {"search_query": "stock count"}})
        for sent in Site.seen:
            self.assertEqual(sent[1]["User-Agent"], "design-reference-check/1.0")
            self.assertEqual(set(sent[1]) & {"Referer", "Cookie", "Authorization", "From"}, set())

    def test_a_store_that_limits_searches_is_asked_again_after_a_pause(self):
        self.swap(screens, "STORE", self.here + "/busy")
        Site.refusals = 1
        code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count")
        self.assertEqual(code, 0)
        self.assertIn("middle", said)

    def test_a_search_that_keeps_refusing_is_named_and_left(self):
        self.swap(screens, "STORE", self.here + "/refused")
        code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count", "--search", "count stock")
        self.assertEqual(code, 0)
        self.assertEqual(said.count("App Store: skipped, the site answered 403. It limits searches from one address: ask again in a minute."), 1)
        self.assertLessEqual([s[0].split("?")[0] for s in Site.seen].count("/refused"), 3)

    def test_a_silent_store_is_asked_once_for_all_wordings(self):
        self.swap(screens, "STORE", self.here + "/silent")
        self.swap(web, "PATIENCE", 0.6)
        with mock.patch.object(web.download, "__defaults__", (None, 0.6, 15_000_000)):
            code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count", "--search", "count stock", "--search", "counting stock")
        self.assertEqual(code, 0)
        self.assertIn("App Store: skipped, no answer in time.\n", said)
        self.assertEqual([s[0].split("?")[0] for s in Site.seen].count("/silent"), 1)
        self.assertEqual([s[0] for s in Site.seen].count("/library"), 3)

    def test_a_store_that_stops_answering_keeps_what_it_found(self):
        """The first wording got its apps, so only the later ones are named as skipped."""
        self.swap(screens, "STORE", self.here + "/busy")
        Site.answers = 1
        code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count", "--search", "count stock", "--search", "counting stock")
        self.assertIn('App Store for "count stock", "counting stock": skipped, the site answered 403.', said)
        self.assertIn("middle", said)

    def test_a_picture_can_be_named_directly(self):
        self.run_tool("find", self.dir / "refs", "--page", self.here + "/phone.png")
        self.assertEqual([(i["from"], i["small"]) for i in self.found()], [("127.0.0.1", self.here + "/phone.png")])

    def test_a_sheet_that_could_not_be_drawn_can_be_asked_for_again(self):
        """The list was saved first, so the second search knew every screen already and said that there are none."""
        for name, broken in (("no picture", lambda *given: ({}, False, "")), ("no answer", mock.Mock(side_effect=subprocess.TimeoutExpired("chrome", 60)))):
            with self.subTest(name):
                with mock.patch.object(preview_sizes, "render", broken):
                    self.assertEqual(self.run_tool("find", self.dir / name, "--search", "stock count")[0], 3)
                code, said, _ = self.run_tool("find", self.dir / name, "--search", "stock count")
                self.assertEqual(code, 0, said)

    def test_pictures_that_cannot_be_loaded_are_not_called_nothing(self):
        self.swap(screens, "LIBRARY", self.here + "/refused")
        for where, reason in (("http://127.0.0.1:9", "If a sandbox blocks the network, ask for access"),
                              (self.here + "/refused", "Pictures were found, but none could be loaded, the site answered 403")):
            gone = {"results": [{**app, "screenshotUrls": [where + "/392x696bb.jpg"]} for app in APPS["results"]]}
            with self.subTest(where), mock.patch.dict(APPS, gone):
                code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count")
                self.assertEqual(code, 3)
                self.assertIn(reason, said)
                self.assertNotIn("Nothing found", said)

    def test_a_page_whose_pictures_refuse_is_told_apart_from_one_without_pictures(self):
        code, said, _ = self.run_tool("find", self.dir / "refs", "--page", self.here + "/refusing", "--page", self.here + "/help")
        self.assertEqual(code, 0)
        self.assertIn(f"{self.here}/refusing: skipped, its pictures could not be loaded, the site answered 403.", said)

    def test_a_file_that_is_not_ours_is_left_alone(self):
        (self.dir / "refs").mkdir()
        for mine in ('{"found": 3}', '[{"name": "mine"}]', "not json"):
            (self.dir / "refs/found.json").write_text(mine, encoding="utf-8")
            code, _, wrong = self.run_tool("find", self.dir / "refs", "--page", self.here + "/phone.png")
            self.assertEqual(code, 2, mine)
            self.assertIn("not from this tool", wrong)
            self.assertEqual((self.dir / "refs/found.json").read_text(encoding="utf-8"), mine)

    def test_a_page_that_refuses_is_asked_once(self):
        code, said, _ = self.run_tool("find", self.dir / "refs", "--page", self.here + "/refused", "--page", self.here + "/empty", "--page", self.here + "/help")
        self.assertEqual(code, 0)
        self.assertIn(f"{self.here}/refused: skipped, the site answered 403", said)
        self.assertIn(f"{self.here}/empty: skipped, no picture large enough to read", said)
        self.assertEqual([s[0] for s in Site.seen].count("/refused"), 1)

    def test_nothing_found_is_said_and_is_not_a_success(self):
        for name in ("STORE", "LIBRARY"):
            self.swap(screens, name, self.here + "/refused")
        code, said, _ = self.run_tool("find", self.dir / "refs", "--search", "stock count")
        self.assertEqual(code, 3)
        self.assertIn("Nothing found", said)
        self.assertFalse((self.dir / "refs/found.json").exists())

    def test_wrong_input(self):
        self.assertEqual(self.run_tool("find", self.dir / "refs")[0], 2)
        self.assertEqual(self.run_tool("find", self.dir / "refs", "--page", "file:///etc/hosts")[0], 2)
        self.assertEqual(self.run_tool("find", self.dir / "refs", "--search", "a", "--country", "Philippines")[0], 2)
        self.assertEqual(Site.seen, [])


OWN = """<!doctype html><meta name="viewport" content="width=device-width"><style>body{margin:0;background:url(img/red.png)}</style>
<link rel="stylesheet" href="own.css"><p>Own</p><script src="own.js"></script>"""


@BROWSER
class Compare(Local):
    def setUp(self):
        super().setUp()
        self.refs = self.dir / "refs"
        self.run_tool("find", self.refs, "--search", "stock count")
        Site.seen.clear()

    def test_picks_are_shown_at_reading_size_with_their_source(self):
        shot = self.dir / "chosen.png"
        code, said, _ = self.run_tool("pick", self.refs, 1, 4, "--capture", shot)
        self.assertEqual(code, 0)
        width, height = png_size(shot)
        self.assertGreaterEqual(width, 2 * 390)
        self.assertGreaterEqual(height, 844)
        self.assertIn(f"   1      Sortly — Count stock  {self.here}/flow/count", said)
        self.assertIn("   4      middle  https://apps.example/middle", said)
        self.assertIn(f"/art/middle-1.png/{screens.LARGE}", [s[0] for s in Site.seen])

    def test_three_screens_of_one_app_are_too_many(self):
        _, said, _ = self.run_tool("pick", self.refs, 4, 5, 11, "--capture", self.dir / "a.png")
        self.assertNotIn("one app", said)
        _, said, _ = self.run_tool("pick", self.refs, 4, 5, 6, 11, "--capture", self.dir / "b.png")
        self.assertIn("3 of these are from one app, middle", said)

    def test_a_phone_is_cut_out_of_its_advertisement(self):
        """A store mostly shows advertisements. Beside one of them an own screen is compared with a poster."""
        refs, shot = self.dir / "store", self.dir / "chosen.png"
        self.run_tool("find", refs, *(word for kind in ("advert", "slogan", "whole") for word in ("--page", f"{self.here}/poster/{kind}")))
        for verb, more in (("pick", ()), ("beside", ("--mine", self.dir / "app.png"))):
            with self.subTest(verb):
                (self.dir / "app.png").write_bytes(png(780, 1688, 200))
                code, said, wrong = self.run_tool(verb, refs, 1, 2, 3, *more, "--capture", shot)
                self.assertEqual(code, 0, said + wrong)
                advert, slogan, whole = [line for line in said.splitlines() if "/poster/" in line]
                self.assertIn("cut out of an advertisement", advert)
                self.assertIn("no whole screen", slogan)
                self.assertTrue(whole.endswith("/poster/whole"), whole)
                rows = pixels(shot)
                at = {name: 10 + 398 * place for name, place in zip(("advert", "slogan", "whole"), (0, 1, 2) if verb == "pick" else (0, 2, 3))}
                self.assertGreater(rows[70][at["advert"] + 195][0], 150)                    # its red header leads the picture
                for x in (6, 383):
                    self.assertGreater(min(rows[400][at["advert"] + x]), 200, (verb, x))    # and its white screen fills the place
                    for name in ("slogan", "whole"):
                        self.assertLess(rows[400][at[name] + x][0], 60, (verb, name, x))    # the others keep their blue ground

    def test_a_recorded_screen_is_never_cut(self):
        """Each step of a flow is a screen of its own, also one without a clock."""
        _, said, _ = self.run_tool("pick", self.refs, 1, "--capture", self.dir / "chosen.png")
        self.assertTrue(said.rstrip().endswith("/flow/count"), said)

    def test_a_real_screen_that_is_missing_is_named(self):
        """Without them an own screen hung between nothing, and nobody was told."""
        (self.dir / "a.html").write_text("<!doctype html><p>A", encoding="utf-8")
        items = json.loads((self.refs / "found.json").read_text(encoding="utf-8"))
        items[3]["large"] = self.here + "/gone.png"
        (self.refs / "found.json").write_text(json.dumps(items), encoding="utf-8")
        for verb, more in (("pick", ()), ("beside", ("--mine", self.dir / "a.html"))):
            with self.subTest(verb):
                code, said, _ = self.run_tool(verb, self.refs, 1, 4, *more, "--capture", self.dir / "a.png")
                self.assertEqual(code, 3)
                self.assertRegex(said, r"(?m)^ +4  +middle: could not be loaded, the site answered 404\. Run it again or take another number\.$")
                self.assertIn("/flow/count", said)
                self.assertTrue((self.dir / "a.png").is_file())

    def test_a_second_look_needs_no_network(self):
        """An agent hangs its screen between the same real ones three or four times."""
        (self.dir / "a.html").write_text("<!doctype html><p>A", encoding="utf-8")
        self.assertEqual(self.run_tool("pick", self.refs, 1, 4, "--capture", self.dir / "a.png")[0], 0)
        Site.seen.clear()
        self.assertEqual(self.run_tool("beside", self.refs, 1, 4, "--mine", self.dir / "a.html", "--capture", self.dir / "b.png")[0], 0)
        self.assertEqual(Site.seen, [])

    def test_a_number_that_is_not_on_a_sheet(self):
        code, _, wrong = self.run_tool("pick", self.refs, 1, 400, "--capture", self.dir / "chosen.png")
        self.assertEqual(code, 2)
        self.assertIn("400", wrong)
        self.assertEqual(self.run_tool("pick", self.dir / "none", 1, "--capture", self.dir / "chosen.png")[0], 2)

    def test_own_screens_hang_between_real_ones_at_the_same_size(self):
        """An own page keeps its files beside it, and a picture of an app counts as a screen too."""
        (self.dir / "img").mkdir()
        (self.dir / "img/red.png").write_bytes(png(20, 20, 90))
        (self.dir / "own.css").write_text("p{color:#fff}", encoding="utf-8")
        (self.dir / "own.js").write_text("document.querySelector('p').textContent = 'Changed'", encoding="utf-8")
        (self.dir / "home.html").write_text(OWN, encoding="utf-8")
        (self.dir / "app.png").write_bytes(png(780, 1688, 200))
        shot = self.dir / "beside.png"
        code, said, wrong = self.run_tool("beside", self.refs, 1, 4, "--mine", self.dir / "home.html", "--mine", self.dir / "app.png", "--capture", shot)
        self.assertEqual(code, 0, said + wrong)
        self.assertEqual(said.splitlines()[0], str(shot))
        width, height = png_size(shot)
        self.assertTrue(4 * 390 <= width <= 4 * 390 + 80 and 844 < height < 940, (width, height))
        self.assertEqual([line.split()[0] for line in said.splitlines()[1:]], ["1", "yours:", "yours:", "4"])

    def test_an_own_page_finds_its_files_one_folder_up(self):
        (self.dir / "img").mkdir()
        (self.dir / "img/bg.css").write_text("body{background:#000}p{color:#fff}", encoding="utf-8")
        (self.dir / "pages å").mkdir()
        (self.dir / "pages å/home.html").write_text('<!doctype html><link rel="stylesheet" href="../img/bg.css"><p>Own</p>', encoding="utf-8")
        shots = [self.dir / "one.png", self.dir / "two.png"]
        self.assertEqual(self.run_tool("beside", self.dir / "none", "--mine", self.dir / "pages å/home.html", "--capture", shots[0])[0], 0)
        (self.dir / "img/bg.css").write_text("", encoding="utf-8")
        self.run_tool("beside", self.dir / "none", "--mine", self.dir / "pages å/home.html", "--capture", shots[1])
        self.assertNotEqual(shots[0].read_bytes(), shots[1].read_bytes())

    def test_a_draft_without_a_ground_stands_on_white(self):
        """That is how a phone shows it. On the gray of the sheet its colors would be judged wrongly."""
        shots = [self.dir / "one.png", self.dir / "two.png"]
        for shot, style in zip(shots, ("", "<style>html{background:#fff}</style>")):
            (self.dir / "a.html").write_text(f"<!doctype html>{style}<p>A", encoding="utf-8")
            self.assertEqual(self.run_tool("beside", self.dir / "none", "--mine", self.dir / "a.html", "--capture", shot)[0], 0)
        self.assertEqual(shots[0].read_bytes(), shots[1].read_bytes())

    def test_what_an_own_page_could_not_load_is_named(self):
        """A draft that hangs there without its font or its photograph is judged wrongly."""
        (self.dir / "a.html").write_text('<!doctype html><link rel="stylesheet" href="https://fonts.example/css2?family=Inter"><img src="img/gone.jpg"><p>A', encoding="utf-8")
        code, said, _ = self.run_tool("beside", self.dir / "none", "--mine", self.dir / "a.html", "--capture", self.dir / "beside.png")
        self.assertEqual(code, 0)
        self.assertIn("Not loaded: /img/gone.jpg, fonts.example", said)
        self.assertNotIn("A resource failed to load", said)

    def test_a_screenshot_may_be_a_jpeg_and_a_broken_one_is_refused(self):
        (self.dir / "shot.jpg").write_bytes(b"\xff\xd8\xff\xc0\x00\x11\x08" + (844).to_bytes(2, "big") + (390).to_bytes(2, "big") + b"\x03" * 12)
        for name in ("empty.png", "text.png"):
            (self.dir / name).write_bytes(b"<html>404</html>" * (name == "text.png"))
            code, _, wrong = self.run_tool("beside", self.dir / "none", "--mine", self.dir / name, "--capture", self.dir / "beside.png")
            self.assertEqual(code, 2, name)
            self.assertIn(f"{name} is not an HTML page or a picture", wrong)
        with mock.patch.object(preview_sizes, "render", lambda *given: ({"pictures": {}}, True, "")):
            self.assertEqual(self.run_tool("beside", self.dir / "none", "--mine", self.dir / "shot.jpg", "--capture", self.dir / "beside.png")[0], 0)

    def test_own_screens_can_be_compared_without_references(self):
        (self.dir / "a.html").write_text("<!doctype html><p>A", encoding="utf-8")
        code, _, _ = self.run_tool("beside", self.dir / "none", "--mine", self.dir / "a.html", "--capture", self.dir / "beside.png")
        self.assertEqual(code, 0)

    def test_an_own_screen_that_shows_nothing_is_not_a_success(self):
        (self.dir / "a.html").write_text("<!doctype html><script>nothing()</script>", encoding="utf-8")
        code, said, _ = self.run_tool("beside", self.refs, 1, "--mine", self.dir / "a.html", "--capture", self.dir / "beside.png")
        self.assertEqual(code, 3)
        self.assertIn("a.html", said)
        self.assertEqual(self.run_tool("beside", self.refs, 1, "--mine", self.dir / "gone.html", "--capture", self.dir / "x.png")[0], 2)


class Outside(unittest.TestCase):
    def test_a_computer_without_a_network_is_told(self):
        """Port 9 answers nothing, so the search never leaves this computer."""
        env = {**os.environ, "HTTPS_PROXY": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9", "no_proxy": "127.0.0.1", "NO_PROXY": "127.0.0.1"}
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, str(ROOT / "scripts/screens.py"), "find", folder, "--search", "stock count"], env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
        self.assertEqual(done.returncode, 3, done.stderr)
        self.assertIn("App Store: skipped, not reachable", done.stdout)
        self.assertIn("If a sandbox blocks the network, ask for access", done.stdout)
        self.assertNotIn("Nothing found", done.stdout, "or an agent goes on without real apps and reports that there are none")


if __name__ == "__main__":
    unittest.main()
