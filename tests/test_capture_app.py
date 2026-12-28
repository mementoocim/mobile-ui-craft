"""Run from the skill directory with: python -m unittest tests.test_capture_app"""
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import http.client
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from before_after import png_size  # noqa: E402
from capture_app import serve, sheet  # noqa: E402
from preview_sizes import describe, find_browser, frames_for, render  # noqa: E402

PAGE = """<!doctype html><html><head><title>Orders</title>{head}</head>
<body style="margin:0"><noscript>You need JavaScript.</noscript><div id="root"></div>
<script src="/app.js"></script></body></html>"""
# The screen arrives late, names its own route and theme, and has one button that is too small. A short text could
# be a loading line, which the tool gives more time, so this one has a sentence of its own.
APP = """setTimeout(function () {
  var dark = matchMedia("(prefers-color-scheme: dark)").matches;
  document.getElementById("root").innerHTML = "<h1>Orders</h1><p style='font-size:9px'>" + location.pathname +
    " dark: " + dark + "</p><p>Ring at the side door. The front stays locked until nine, and on market days until ten, " +
    "so leave the crates where Dana can see them.</p><button id='add' style='width:20px;height:20px;padding:0'>+</button>";
  document.getElementById("add").onclick = function () { document.querySelector("h1").textContent = "Order added"; };
}, 600);"""
# A loading line stands still too. The screen follows after so many milliseconds, and the 600 of the app.
LOADING = """document.getElementById("root").textContent = "Loading your orders…";
setTimeout(function () {%s}, %d);"""
# Here the screen follows as soon as the loading line has been measured, so before the picture.
CHANGES = """document.getElementById("root").textContent = "Loading your orders…";
var real = document.elementsFromPoint.bind(document);
document.elementsFromPoint = function (x, y) {
  setTimeout(function () { document.getElementById("root").textContent = "Orders"; });
  return real(x, y);
};"""
CSS = """p{color:#fff}@media (prefers-color-scheme: dark){body{background:#fff}}
@media not (prefers-color-scheme: dark){body{background:#000}}"""
# Clear in light. In dark its text stays dark too.
FOLLOWS = "body{background:#fff;color:#111}@media (prefers-color-scheme: dark){body{background:#222}}"
SEALED = '<link rel="stylesheet" href="/app.css" integrity="sha256-%s">' % base64.b64encode(hashlib.sha256(CSS.encode()).digest()).decode()
POLICY = """<meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'unsafe-inline'">"""


def build(folder, app=APP, head="", css=""):
    folder.mkdir(parents=True)
    (folder / "index.html").write_text(PAGE.replace("{head}", head), encoding="utf-8")
    if app:
        (folder / "app.js").write_text(app, encoding="utf-8")
    if css:
        (folder / "app.css").write_text(css, encoding="utf-8")
    return folder


def capture(folder, png, *arguments, route="/"):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts/capture_app.py"), str(folder), route, str(png), "--sizes", "390x844", *arguments],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")


def ask(server, path, **headers):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
    connection.request("GET", path, headers=headers)
    answer = connection.getresponse()
    return answer.status, answer.getheader("Content-Type"), answer.read().decode("utf-8")


def started(test, folder, **config):
    server = serve(folder, {"frame": "frame-1", **config})
    test.addCleanup(server.server_close)
    test.addCleanup(server.shutdown)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class ServerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.build = build(self.folder / "dist")

    def ask(self, path, **headers):
        server = started(self, self.build)
        self.assertEqual(server.server_address[0], "127.0.0.1")
        return ask(server, path, **headers)

    def test_files_outside_the_build_are_refused(self):
        secret = self.folder / "secret.txt"
        secret.write_text("not part of the build")
        try:
            (self.build / "link.txt").symlink_to(secret)
        except OSError:                 # Windows without the right to make links
            pass
        for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/link.txt", f"/{secret}"):
            status, _, body = self.ask(path)
            self.assertEqual(status, 404, path)
            self.assertNotIn("not part of the build", body)

    def test_a_missing_script_is_not_answered_with_the_page(self):
        self.assertEqual(self.ask("/gone.js", Accept="*/*")[0], 404)
        self.assertEqual(self.ask("/app.js", Accept="*/*")[1].split(";")[0], "text/javascript")
        self.assertEqual(self.ask("/orders/14", Accept="text/html")[0], 200)

    def test_wrong_input_gets_one_plain_line(self):
        png = self.folder / "shot.png"
        png.write_bytes(b"")
        done = capture(self.build, png)
        self.assertEqual(done.returncode, 2)
        self.assertIn("--force", done.stdout)
        (self.build / "index.html").unlink()
        done = capture(self.build, png, "--force")
        self.assertEqual(done.returncode, 2)
        self.assertIn("index.html", done.stdout)

    def test_a_route_that_git_bash_has_rewritten(self):
        with tempfile.TemporaryDirectory() as folder:
            done = capture(build(Path(folder) / "dist"), Path(folder) / "a.png", route="C:/Program Files/Git/orders")
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertIn("Write it without the first slash, such as orders", done.stdout)

    def test_a_page_that_is_not_there_is_not_answered_with_another(self):
        """An address without a file is a route of the app. A missing page of a mockup is a dead link."""
        with tempfile.TemporaryDirectory() as folder:
            server = started(self, build(Path(folder) / "dist"))
            status, kind, page = ask(server, "/detail.html", Accept="text/html")
            self.assertEqual((status, server.missing), (404, ["/detail.html"]))
            self.assertIn("Not there: /detail.html", page)
            self.assertIn("mobileUiCraft", page, "it reports, so nobody waits for it")
            self.assertEqual(ask(server, "/orders/12", Accept="text/html")[0], 200)

    def test_a_wait_that_outlasts_the_browser_is_refused(self):
        done = capture(self.build, self.folder / "shot.png", "--wait", "60")
        self.assertEqual(done.returncode, 2)
        self.assertIn("0 to 20 seconds", done.stdout)


@unittest.skipUnless(find_browser(), "needs Chrome, Chromium or Edge")
class CaptureTests(unittest.TestCase):
    """Every case is one browser run, so they run side by side before the tests read them."""

    CASES = {
        "late": ({}, "/", ["--audit"]),
        "missing": ({"app": ""}, "/", []),
        "crash": ({"app": "document.getElementById('root').append(orders.length)"}, "/", []),
        "route": ({}, "/orders/14", ["--audit", "--dark"]),
        "css": ({"head": '<link rel="stylesheet" href="/app.css">', "css": CSS}, "/", ["--audit", "--dark"]),
        "tap": ({}, "/", ["--audit", "--tap", "#add"]),
        "policy": ({"head": POLICY}, "/", ["--audit"]),
        "sealed": ({"head": SEALED, "css": CSS}, "/", ["--audit"]),
        "sizes": ({}, "/", ["--sizes", "390x844,430x932"]),
        "narrow": ({}, "/", ["--sizes", "240x480"]),
        "gone": ({}, "/", ["--tap", "#gone"]),
        "gone, audited": ({}, "/", ["--audit", "--tap", "#gone"]),
        "bad selector": ({}, "/", ["--tap", "#add["]),
        "half": ({"app": "document.getElementById('root').innerHTML = '<h1>Orders</h1>'; orders.map(String)"}, "/", []),
        "loading": ({"app": LOADING % (APP, 1400)}, "/", ["--audit"]),
        "waited for": ({"app": LOADING % (APP, 5000)}, "/", ["--audit", "--wait", "6"]),
        "changed": ({"app": CHANGES}, "/", ["--audit"]),
        "growing": ({"app": CHANGES.replace('"Orders"', '"Loading your orders… 4 of 12"')}, "/", ["--audit"]),
        "empty": ({"app": "0"}, "/", []),
        "canvas": ({"app": "document.getElementById('root').append(document.createElement('canvas'))"}, "/", ["--audit"]),
    }

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.folder = Path(folder.name)

        def one(name):
            files, route, arguments = cls.CASES[name]
            return capture(build(cls.folder / name / "dist", **files), cls.folder / name / "shot.png", *arguments, route=route)

        with ThreadPoolExecutor(4) as pool:
            cls.done = dict(zip(cls.CASES, pool.map(one, cls.CASES)))

    def test_late_screen_is_captured_and_checked(self):
        done = self.done["late"]
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertTrue((self.folder / "late/shot.png").is_file())
        self.assertIn("small-target", done.stdout)

    def test_one_size_gives_the_screen_alone(self):
        """No caption and no margin, so two of these make a before and after pair."""
        self.assertEqual(png_size(self.folder / "late/shot.png"), (780, 1688))
        self.assertEqual(png_size(self.folder / "narrow/shot.png"), (720, 1440))

    def test_one_size_with_a_tap_is_the_screen_after_it(self):
        self.assertEqual(png_size(self.folder / "tap/shot.png"), (780, 1688))
        self.assertNotEqual((self.folder / "tap/shot.png").read_bytes(), (self.folder / "late/shot.png").read_bytes())

    def test_several_sizes_share_a_sheet(self):
        self.assertGreater(png_size(self.folder / "sizes/shot.png")[0], 390 + 430)

    def test_blank_app_is_not_a_pass(self):
        done = self.done["missing"]
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn("NOT CHECKED", done.stdout)
        self.assertIn("Not in the build: /app.js", done.stdout)

    def test_an_app_that_shows_nothing_and_says_nothing_is_named(self):
        done = self.done["empty"]
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn("The app showed no text", done.stdout)

    def test_a_crash_is_named(self):
        done = self.done["crash"]
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn("orders is not defined", done.stdout)

    def test_a_loading_line_is_not_taken_for_the_screen(self):
        for name in ("loading", "waited for"):
            with self.subTest(name):
                self.assertIn("small-target", self.done[name].stdout)
                self.assertNotIn("Loading", self.done[name].stdout)

    def test_a_screen_that_changed_before_the_picture_is_not_a_pass(self):
        done = self.done["changed"]
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn("It first said: Loading your orders…", done.stdout)
        self.assertIn("--wait", done.stdout)
        for name in ("late", "route", "sizes", "growing"):          # a screen that only adds something is still the same one
            with self.subTest(name):
                self.assertEqual(self.done[name].returncode, 0, self.done[name].stdout)
                self.assertNotIn("first said", self.done[name].stdout)

    def test_an_app_that_draws_on_a_canvas_is_named(self):
        done = self.done["canvas"]
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn("draws on a canvas, as Flutter does", done.stdout)

    def test_inner_route_opens_the_app(self):
        done = self.done["route"]
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("/orders/14", done.stdout)

    def test_dark_reaches_the_app(self):
        self.assertIn("dark: true", self.done["route"].stdout)
        self.assertIn("dark: false", self.done["late"].stdout)

    def test_dark_reaches_a_separate_style_sheet(self):
        self.assertIn("low-contrast", self.done["css"].stdout)

    def test_taps_wait_for_the_screen(self):
        done = self.done["tap"]
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("After tapping #add", done.stdout)
        self.assertNotIn("Nothing to tap", done.stdout)

    def test_a_tap_that_finds_nothing_is_not_a_pass(self):
        """After a redesign the button may have another name. The picture would show the screen before the tap."""
        for name in ("gone", "gone, audited", "bad selector"):
            done = self.done[name]
            with self.subTest(name):
                self.assertEqual(done.returncode, 3, done.stdout)
                self.assertEqual(done.stdout.count("Nothing to tap at #"), 1, done.stdout)
                self.assertTrue((self.folder / name / "shot.png").is_file())

    def test_an_app_that_stops_halfway_is_said_without_an_audit(self):
        self.assertIn("orders is not defined", self.done["half"].stdout)
        self.assertEqual(self.done["narrow"].stdout.splitlines(), [str(self.folder / "narrow/shot.png")])       # nothing wrong, nothing said

    def test_the_apps_own_policy_does_not_stop_the_check(self):
        self.assertEqual(self.done["policy"].returncode, 0, self.done["policy"].stdout)

    def test_the_theme_of_this_computer_does_not_reach_the_app(self):
        """A frame follows the color scheme of the page around it, which stands in for a computer set to dark."""
        asks = APP.replace('"(prefers-color-scheme: dark)"', '"(prefers-color-scheme" + ": dark)"')      # as an app may put it together
        self.assertNotEqual(asks, APP)
        dist = build(self.folder / "dark computer" / "dist", asks, '<link rel="stylesheet" href="/app.css">', FOLLOWS)
        frames = frames_for([("app", "")], ((390, 844),))
        for dark in (False, True):
            page = sheet(frames, "/", [started(self, dist, dark=dark)], "iframe{color-scheme:dark}")
            said = describe(frames, render(find_browser(), page, (560, 944), 1, None)[0])[0]
            with self.subTest(dark=dark):
                self.assertIn(f"dark: {str(dark).lower()}", said)
                self.assertEqual("low-contrast" in said, dark, said)

    def test_a_sealed_file_still_loads(self):
        """The tool answers the color scheme question inside the files, so a checksum in the page no longer fits them."""
        self.assertIn("low-contrast", self.done["sealed"].stdout)

    def test_nothing_leaves_the_machine_unless_allowed(self):
        other = started(self, build(self.folder / "other"))
        host = f"localhost:{other.server_port}"
        app = f"fetch('http://{host}/app.js', {{mode: 'no-cors'}}).catch(function () {{}});" + APP
        dist = build(self.folder / "calls" / "dist", app)
        done = capture(dist, self.folder / "calls/shot.png")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn(f"Not loaded: {host}", done.stdout)
        self.assertEqual(other.asked, [])
        capture(dist, self.folder / "calls/shot.png", "--network", "--force")
        self.assertEqual(other.asked, ["/app.js"])


if __name__ == "__main__":
    unittest.main()
