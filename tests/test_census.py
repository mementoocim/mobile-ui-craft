"""Run from the skill directory with: python -m unittest tests.test_census"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import preview_sizes  # noqa: E402
import style_census  # noqa: E402

SHELL = """<!doctype html><html><head><meta name="viewport" content="width=device-width"><style>
body{{margin:0;font:16px/24px Arial,sans-serif;color:#1a1d1b;background:#fff}}h1{{font-size:40px;line-height:44px;margin:0}}
small{{font-size:13px;color:rgba(0,0,0,.6)}}button{{font:inherit;color:inherit;border:0;border-radius:10px;background:#dfe7e2;padding:12px 20px}}
.band{{height:211px;background:#0B6E4F;color:#fff}}</style></head><body>{}</body></html>"""
HOME = SHELL.format("""<div class="band"><h1>12,400</h1></div>
<p>Three deliveries left today, and the next one is five minutes away.</p><small>Updated at 8:10</small><p><button>Start</button></p>
<p style="display:none;font-size:99px">Hidden</p><svg width="40" height="40"><text y="20" font-size="77">Art</text></svg>""")
LIST = SHELL.format("""<h2 style="font-size:18px;margin:16px">Stops</h2><p>Mercado Eatery</p><p>Dante Robles</p>
<script>if (innerWidth < 300) document.querySelector("h2").style.fontSize = "33px"</script>""")
FITS = SHELL.format("""<div style="width:300px"><b style="white-space:nowrap">₱1,248,406.00</b></div>
<script>var b = document.querySelector("b"), w = b.parentNode; new ResizeObserver(function () { b.style.fontSize = "30px"; }).observe(w)</script>""")
BROKEN = SHELL.format("""<div id="app"></div><script>document.getElementById("app").append(missing)</script>""")


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Census(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        for name, source in (("home", HOME), ("list", LIST), ("fits", FITS), ("broken", BROKEN)):
            (cls.dir / f"{name}.html").write_text(source, encoding="utf-8")
        cls.reports = style_census.measure([cls.dir / f"{name}.html" for name in ("home", "list", "fits")])
        cls.home = style_census.findings({"home": cls.reports["home"]})

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_tool(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/style_census.py"), *map(str, args)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")

    def test_counts_match_the_page(self):
        self.assertEqual(self.home["sizes"], [40.0, 16.0, 13.0])
        self.assertEqual(self.home["jump"], 2.5)
        self.assertEqual(self.home["corners"], ["10px"])
        self.assertEqual(self.home["families"], ["Arial"])

    def test_colors_are_the_ones_a_person_sees(self):
        # 60% black on white is #666666. White text sits on the band.
        self.assertEqual(set(self.home["ink"]), {"#1a1d1b", "#666666", "#ffffff"})

    def test_areas_show_the_band(self):
        self.assertAlmostEqual(dict(self.home["areas"])["#0b6e4f"], 25, delta=3)
        self.assertAlmostEqual(sum(share for _, share in self.home["areas"]), 100, delta=1)

    def test_the_page_finds_the_size_of_the_phone_when_it_loads(self):
        self.assertIsNone(self.reports["list"].get("error"))
        self.assertEqual(style_census.findings({"list": self.reports["list"]})["sizes"], [18.0, 16.0])

    def test_a_page_that_fits_its_own_text_is_counted(self):
        """The browser reports an observer that changes what it watches as an error, and the page works."""
        self.assertIsNone(self.reports["fits"].get("error"))

    def test_two_screens_are_counted_together(self):
        both = style_census.findings({name: self.reports[name] for name in ("home", "list")})
        self.assertEqual(both["sizes"], [40.0, 18.0, 16.0, 13.0])

    def test_a_screen_that_did_not_report_is_not_clean(self):
        done = self.run_tool(self.dir / "home.html", self.dir / "broken.html", "--json", self.dir / "out.json")
        self.assertEqual(done.returncode, 3)
        self.assertIn("broken: NOT CHECKED", done.stdout)
        self.assertIn("not a grade", done.stdout)
        self.assertEqual(json.loads((self.dir / "out.json").read_text(encoding="utf-8"))["findings"]["sizes"], [40.0, 16.0, 13.0])

    def test_it_never_writes_over_what_it_reads(self):
        page, tokens = self.dir / "home.html", self.dir / "tokens.json"
        tokens.write_text("{}", encoding="utf-8")
        for target, more in ((page, []), (tokens, ["--tokens", tokens])):
            was = target.read_text(encoding="utf-8")
            with self.subTest(target.name):
                done = self.run_tool(page, *more, "--json", target)
                self.assertEqual(done.returncode, 2)
                self.assertIn("--json", done.stderr)
                self.assertEqual(target.read_text(encoding="utf-8"), was)

    def test_a_silent_frame_is_not_clean(self):
        text, missing = style_census.describe({"home": None})
        self.assertEqual(missing, 1)
        self.assertIn("home: NOT CHECKED", text)


if __name__ == "__main__":
    unittest.main()
