"""Run from the skill directory with: python -m unittest tests.test_first_screen"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import first_screen  # noqa: E402
import preview_sizes  # noqa: E402

PAGE = """<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>
body{margin:0;background:#fff;color:#111;font:17px/24px sans-serif}button,a{font:inherit;color:inherit;background:none;border:0;padding:0}
.box{border:1px solid #111;display:block;height:48px;width:200px}.bar{position:fixed;left:0;right:0;bottom:0;height:80px;background:#eee}
</style></head><body>%s</body></html>"""


PAGES = {
    "below": '<div style="height:650px">Top</div><button class="box">Call the driver</button>',
    "pinned": '<div style="height:650px">Top</div><div class="bar"><button class="box">Call the driver</button></div>',
    "under a bar": '<div style="height:580px">Top</div><p style="margin:0">Your stop, 6:03</p><div class="bar">Go</div>',
    "many lines": "".join(f"<p style='margin:0'>Line {i}</p>" for i in range(1, 25)),
    "one line": '<div style="height:650px">Top</div><p>Bus 4 <b>6:14</b> <span>at the corner</span></p><p>Dante</p>',
    "lets taps through": '<div style="position:relative;height:300px"><span style="pointer-events:none">Row E</span>'
                         '<i style="position:absolute;inset:0;pointer-events:none;background:linear-gradient(#fff3,#0000)"></i></div>',
    "half covered": '<div style="height:400px">Top</div><button aria-label="Seats" style="display:block;border:1px solid;'
                    'width:300px;height:320px"></button><div class="bar">Hold E7</div>',
    "plain": """<button>8:45 The Far Acre</button> <button style="background:#fefefe">Faint surface</button>
        <button style="border:1px solid #111">Edge</button> <button style="background:#ddd">Surface</button>
        <button style="text-decoration:underline">Underlined</button> <button style="border-bottom:1px solid #ccc">Line</button>
        <button style="box-shadow:0 1px 3px #0005">Shadow</button> <button>Drawn arrow <svg width="9" height="9"><path d="M1 1 8 5 1 8"/></svg></button>
        <button>Typed arrow ›</button> <button disabled>Unavailable</button>""",
    "all in view": '<button class="box">Go</button>',
    "cut": '<div style="height:752px">Top</div><p style="margin:0">Your stop, 6:03</p><div class="bar">Go</div>',
    "tails cut": '<div style="height:744px">Top</div><p style="margin:0">Your stop, 6:03</p><div class="bar">Go</div>',
    "fades out": '<div style="height:764px;overflow:auto;-webkit-mask-image:linear-gradient(#000 80%,#0000);mask-image:linear-gradient(#000 80%,#0000)">'
                 '<div style="height:752px">Top</div><p style="margin:0">Your stop, 6:03</p></div>',
    "broken": '<script>throw new Error("no data")</script>',
}
FOUND = {}


def setUpModule():
    """Look at every page once, a few at a time. Each one takes the browser some seconds."""
    if preview_sizes.find_browser():
        sheets = [first_screen.sheet(PAGE % body) for body in PAGES.values()]
        with ThreadPoolExecutor(4) as pool:
            FOUND.update(zip(PAGES, pool.map(first_screen.measure, sheets)))


class Arguments(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "home.html"

    def run_tool(self, *args, **env):
        return subprocess.run([sys.executable, str(ROOT / "scripts/first_screen.py"), *map(str, args)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", env={**os.environ, **env})

    def test_no_browser_is_not_a_pass(self):
        self.path.write_text(PAGE % "Hello", encoding="utf-8")
        done = self.run_tool(self.path, MOBILE_UI_CRAFT_BROWSER="no-such-browser")
        self.assertEqual(done.returncode, 3)
        self.assertIn("NOT CHECKED", done.stderr)

    def test_a_missing_page_is_wrong_input(self):
        self.assertEqual(self.run_tool(self.path).returncode, 2)

    @unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
    def test_a_page_that_draws_nothing_is_not_checked(self):
        self.path.write_text(PAGE % PAGES["broken"], encoding="utf-8")
        done = self.run_tool(self.path)
        self.assertEqual(done.returncode, 3)
        self.assertIn("NOT CHECKED. Uncaught Error: no data", done.stdout)


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Lost(unittest.TestCase):
    def lost(self, name):
        """What the small phone and the larger text lose, each as (controls, texts)."""
        usual, *others = FOUND[name]
        return [first_screen.lost(usual, other) for other in others]

    def test_a_control_below_the_fold_of_a_small_phone(self):
        self.assertEqual(self.lost("below"), [(["Call the driver"], []), ([], [])])

    def test_a_pinned_control_stays(self):
        self.assertEqual(self.lost("pinned"), [([], []), ([], [])])

    def test_words_under_a_pinned_bar_are_not_seen(self):
        self.assertEqual(self.lost("under a bar")[0], ([], ["Your stop, 6:03"]))

    def test_words_that_larger_text_pushes_away(self):
        small, large = self.lost("many lines")
        self.assertEqual(small[1], [])
        self.assertEqual(large[1][-1], "Line 24")

    def test_words_of_one_line_are_named_together(self):
        self.assertEqual(self.lost("one line")[0][1], ["Bus 4 6:14 at the corner", "Dante"])

    def test_words_that_let_taps_through_are_seen(self):
        self.assertEqual(FOUND["lets taps through"][0]["texts"], ["Row E"])


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Said(unittest.TestCase):
    def test_a_half_covered_part_comes_with_its_share(self):
        self.assertRegex(first_screen.describe(FOUND["half covered"])[0], r"320 × 640 loses\n  control  Seats, [45]\d% in view")

    def test_nothing_lost_is_said_plainly(self):
        self.assertEqual(first_screen.describe(FOUND["all in view"])[0].count("keeps everything"), 2)

    def test_a_line_cut_lengthwise_by_a_bar(self):
        self.assertEqual([case["cut"] for case in FOUND["cut"]], [["Your stop, 6:03"], [], ["Your stop, 6:03"]])
        self.assertIn("Cut lengthwise by an edge or a bar\n  390 × 844     Your stop, 6:03\n  Text at 1.5×  Your stop, 6:03",
                      first_screen.describe(FOUND["cut"])[0])

    def test_a_line_that_only_loses_its_tails_or_fades_out_is_not_cut(self):
        self.assertEqual([FOUND[name][0]["cut"] for name in ("tails cut", "fades out")], [[], []])

    def test_controls_that_are_only_words(self):
        self.assertEqual(FOUND["plain"][0]["plain"], ["8:45 The Far Acre", "Faint surface"])
        self.assertIn("looks like plain text\n  control  8:45 The Far Acre", first_screen.describe(FOUND["plain"])[0])


if __name__ == "__main__":
    unittest.main()
