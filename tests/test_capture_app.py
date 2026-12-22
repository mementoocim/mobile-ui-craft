"""Run from the skill directory with: python -m unittest tests.test_capture_app"""
from concurrent.futures import ThreadPoolExecutor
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
from capture_app import serve  # noqa: E402
from preview_sizes import find_browser  # noqa: E402

PAGE = """<!doctype html><html><head><title>Orders</title>{head}</head>
<body style="margin:0"><noscript>You need JavaScript.</noscript><div id="root"></div>
<script src="/app.js"></script></body></html>"""
# The screen arrives late, names its own route and theme, and has one button that is too small.
APP = """setTimeout(function () {
  var dark = matchMedia("(prefers-color-scheme: dark)").matches;
  document.getElementById("root").innerHTML = "<h1>Orders</h1><p style='font-size:9px'>" + location.pathname +
    " dark: " + dark + "</p><button id='add' style='width:20px;height:20px;padding:0'>+</button>";
  document.getElementById("add").onclick = function () { document.querySelector("h1").textContent = "Order added"; };
}, 600);"""


CSS = """p{color:#fff}@media (prefers-color-scheme: dark){body{background:#fff}}
@media not (prefers-color-scheme: dark){body{background:#000}}"""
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


def started(test, folder):
    server = serve(folder, {"frame": "frame-1"})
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
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        connection.request("GET", path, headers=headers)
        answer = connection.getresponse()
        return answer.status, answer.getheader("Content-Type"), answer.read().decode("utf-8")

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
        "sizes": ({}, "/", ["--sizes", "390x844,430x932"]),
        "narrow": ({}, "/", ["--sizes", "240x480"]),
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

    def test_a_crash_is_named(self):
        done = self.done["crash"]
        self.assertEqual(done.returncode, 3, done.stdout)
        self.assertIn("orders is not defined", done.stdout)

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

    def test_the_apps_own_policy_does_not_stop_the_check(self):
        self.assertEqual(self.done["policy"].returncode, 0, self.done["policy"].stdout)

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
