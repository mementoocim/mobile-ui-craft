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
    "half pinned": '<div class="bar" style="height:40%">Go</div>' + "<p>Row</p>" * 60,
    "inner list": '<div style="display:flex;flex-direction:column;height:100vh"><h1 style="margin:0;height:64px">Orders</h1>'
                  '<div style="flex:1;overflow:auto;scroll-behavior:smooth">' + "<p>Row</p>" * 60 + '</div><div style="height:64px">Go</div></div>',
    "header that sticks later": '<div style="height:60px">9:41</div><h1 style="position:sticky;top:0;margin:0;height:84px;background:#eee">Orders</h1>'
                                + "<p>Row</p>" * 60,
    "dropped": """<style>@media (max-width:360px){.wide{display:none}}</style><p class="wide">Tuesday, December 22</p>
        <p>3 of 9 counted<span class="wide">, plumbing and electrical</span></p><button class="box"><span class="wide">Scan</span> +</button>
        <p>Dana <b>Whitfield</b></p><p id="hint">Type what you count</p><div style="height:700px">Shelf 3B</div><p>Last period ₱48,215.40</p>
        <script>addEventListener("resize",function(){var big=parseFloat(getComputedStyle(document.body).fontSize)>20;
        document.getElementById("hint").hidden=big;if(big)document.querySelector("b").outerHTML="<i>Whit</i><i>field</i>"})</script>""",
    "amounts": """<style>.apart{display:inline-flex}.apart i{width:2em;text-align:right}</style>
        <p>Net pay <b>₱44,350<small>.34</small></b></p><p>Gas station <span class="apart"><span>−₱3,250</span><i>.00</i></span></p>
        <p>Kran <span class="apart"><span>1.250</span><i>,50 €</i></span></p><p>Reading <span class="apart"><span>4</span><i>.5 m³</i></span></p>
        <p class="apart"><span>Seat 12</span><span>.</span></p><div>Row 3</div><div>.25 mm</div><div>4:40</div><div>12</div>""",
    "labelled amounts": """<style>.apart{display:inline-flex}.twin{position:absolute;clip-path:inset(50%)}</style>
        <p>Twin <span class="apart" aria-hidden="true"><span>₱1,006</span><i>.00</i></span><span class="twin">₱1,006.00</span></p>
        <p>Image <span class="apart" role="img" aria-label="₱1,007.00"><span>₱1,007</span><i>.00</i></span></p>
        <button aria-label="Pay ₱1,500.00"><span class="apart">Pay ₱1,500<i>.00</i></span></button>
        <button><span class="apart">Send ₱1,600<i>.00</i></span></button>
        <p>A plain part keeps no label <span class="apart" aria-label="₱1,700.00"><span>₱1,700</span><i>.00</i></span></p>""",
    "broken": '<script>throw new Error("no data")</script>',
    "loose marks": """<style>p{margin:0;height:56px;display:flex;gap:6px}.edge{justify-content:space-between}.grid{display:grid;grid-template-columns:1fr 1fr}
        .tags{display:flex;flex-wrap:wrap;gap:8px}.tags b{padding:2px 6px}.arrow{width:7px;height:7px;border:solid;border-width:2px 2px 0 0}</style>%s""" % (
        "".join(f"<p>{name} <svg width=9 height=9><path d='M1 1 8 5 1 8'/></svg></p>" for name in ("Portland cement, 40 kg", "Common nails", "GI wire"))
        + "".join(f"<p>{name} <i class=arrow></i></p>" for name in ("Juan", "Josefina Lacanilao", "Rodel P."))
        + "".join(f"<p>{name} <span>+</span></p>" for name in ("Washed sand", "Hollow block, 4 inch", "Teflon tape", "Teflon tape"))
        + "".join(f"<p class=edge>{name} <span>›</span></p>" for name in ("Portland cement, 40 kg", "Common nails", "GI wire"))
        + "<div class=grid>" + "".join(f"<p>{name} <span>✓</span></p>" for name in ("Steel", "Steel", "Paint", "Steel", "Paint", "Steel")) + "</div>"
        + "<div class=tags>" + "".join(f"<b>{name} <i>×</i></b>" for name in ("Cement", "Nails and wire", "Steel", "Paint", "Plumbing", "Electrical")) + "</div>"),
    "opens scrolled": '<div style="height:100vh;overflow:auto"><h1 style="margin:0">Sale 3307</h1><div style="height:900px">Rows</div></div>'
                      '<script>setTimeout(function(){document.querySelector("div").scrollTop=78},200)</script>',
}
NOTE = """<!-- Layout note
Moment: a clerk with a "queue" of three
Together: each in the screen's own words
  Next step: "Take payment", "₱1,406.00"
  May come first: "Add an item", “Find an item”
  Open: "46 of 52" and "give a  reason", "2 pc", "4 bags"
  Way out: "Void sale", "406.00"
Shape: rows, not "tiles"
Pressure: the "catalog" moves below
-->"""
PROMISED = """<p style="margin:0">Pipe <b>46</b> <span>of</span> <b>52</b>, 12 pcs</p><input placeholder="Find an item"><input value="4 bags">
    <div style="height:560px"><dialog>Void sale</dialog></div><button class="box">Add an item</button>
    <p style="margin-top:900px">Give a reason</p><div class="bar"><button class="box">Take payment</button><b>₱1,406<small>.00</small></b></div>"""
KEPT = """<!-- Layout note
Together: "Go"
-->"""
SILENT = "<!-- Layout note\nTogether: the total and the way to pay\nShape: rows -->"
SMALL = """<!-- Layout note
Together: "140 on record", "₱1,020.00", "₱5.00", "Teflon tape", "Save count", "Skip"
-->"""
FAINT = """<p>Teflon tape</p><p>₱1,020<small style="font-size:10px">.00</small></p>
    <p><small style="font-size:10px">₱</small>5<small style="font-size:10px">.00</small></p><p style="font-size:13px">140 on record</p>
    <button class="box" style="font-size:14px">Save count</button><button class="box" aria-label="Skip" style="font-size:9px">x</button>"""
FOUND = {}


def noted(note, body):
    """A mockup as the skill asks for it: the layout note right after the doctype."""
    return (PAGE % body).replace("<!doctype html>", "<!doctype html>\n" + note, 1)


def setUpModule():
    """Look at every page once, a few at a time. Each one takes the browser some seconds."""
    if preview_sizes.find_browser():
        pages = {name: PAGE % body for name, body in PAGES.items()}
        pages.update({"promised": noted(NOTE, PROMISED), "kept": noted(KEPT, PAGES["all in view"]), "silent": noted(SILENT, PAGES["all in view"]),
                      "small": noted(SMALL, FAINT)})
        sheets = [first_screen.sheet(page) for page in pages.values()]
        with ThreadPoolExecutor(4) as pool:
            FOUND.update(zip(pages, pool.map(first_screen.measure, sheets)))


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
    def test_the_exit_code_says_whether_the_note_holds(self):
        for note, code in ((KEPT, 0), (KEPT.replace("Go", "Undo"), 1), (SILENT, 1), ("", 0)):
            with self.subTest(note=note):
                self.path.write_text(noted(note, PAGES["all in view"]), encoding="utf-8")
                self.assertEqual(self.run_tool(self.path).returncode, code)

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
class Dropped(unittest.TestCase):
    def dropped(self, name):
        """What the small phone and the larger text no longer have anywhere on the page."""
        usual, *others = FOUND[name]
        return [first_screen.dropped(usual, other) for other in others]

    def test_words_that_are_nowhere_on_the_page_any_more(self):
        self.assertEqual(self.dropped("dropped"), [["Tuesday, December 22", "plumbing and electrical", "Scan"], ["Type what you count"]])

    def test_words_that_only_moved_below_are_not_dropped(self):
        for name in ("below", "under a bar", "many lines", "one line", "inner list"):
            with self.subTest(page=name):
                self.assertEqual(self.dropped(name), [[], []])


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Together(unittest.TestCase):
    """The words in quotation marks under Together are what this moment cannot do without."""

    def test_each_word_is_in_view_below_or_nowhere(self):
        usual, small, large = [{words: state for words, state, _ in case["together"]} for case in FOUND["promised"]]
        self.assertEqual(usual, {"Take payment": "in view", "₱1,406.00": "in view", "Add an item": "in view", "Find an item": "in view",
                                 "46 of 52": "in view", "give a reason": "below", "2 pc": "nowhere", "4 bags": "in view",
                                 "Void sale": "nowhere", "406.00": "nowhere"})
        self.assertEqual(small["Add an item"], "below")
        self.assertEqual({word: state for word, state in small.items() if word != "Add an item"},
                         {word: state for word, state in usual.items() if word != "Add an item"})
        self.assertEqual(large["46 of 52"], "in view")

    def test_words_that_count_are_not_set_in_the_supporting_size(self):
        """An amount with a small sign and small cents, and a control that is named but not written, are fine."""
        self.assertEqual([(words, size) for words, _, size in FOUND["small"][0]["together"]],
                         [("140 on record", 13), ("₱1,020.00", 17), ("₱5.00", 17), ("Teflon tape", 17), ("Save count", 14), ("Skip", None)])
        text, _ = first_screen.describe(FOUND["small"])
        self.assertIn("Under 15 px, though the note counts on it\n  13 px         140 on record\n  14 px         Save count\n", text)
        self.assertFalse(first_screen.promise(FOUND["small"])[1])
        self.assertNotIn("Under", first_screen.describe(FOUND["kept"])[0])

    def test_a_note_without_quotes_and_a_page_without_a_note(self):
        self.assertEqual([case["together"] for case in FOUND["silent"]], [[], [], []])
        self.assertEqual([case["together"] for case in FOUND["all in view"]], [None, None, None])

    def test_what_is_missing_is_said_first(self):
        said = first_screen.describe(FOUND["promised"])[0]
        self.assertTrue(said.startswith("The layout note keeps 10 words and figures in view together. Out of view\n"
                                        "  390 × 844     give a reason\n  320 × 640     Add an item\n  320 × 640     give a reason\n"), said)
        self.assertIn("\nNowhere on the page. Correct the page or the note\n  2 pc\n  Void sale\n  406.00\n", said)
        self.assertIn("in view together in all three cases: 1 word or figure", first_screen.describe(FOUND["kept"])[0])
        self.assertIn("quotes nothing under Together", first_screen.describe(FOUND["silent"])[0])
        self.assertIn("No layout note", first_screen.describe(FOUND["all in view"])[0])


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Pinned(unittest.TestCase):
    def test_the_height_that_stays_while_the_rest_scrolls(self):
        for name, shares in {"half pinned": (40, 40, 40), "inner list": (15, 20, 15), "header that sticks later": (10, 13, 10)}.items():
            for case, share in zip(FOUND[name], shares):
                with self.subTest(page=name):
                    self.assertAlmostEqual(case["pinned"], share, delta=1)

    def test_a_page_that_does_not_scroll_has_no_share(self):
        self.assertEqual([case["pinned"] for case in FOUND["many lines"]], [None, None, 0])

    def test_measuring_leaves_the_first_screen_as_it_was(self):
        self.assertEqual(FOUND["inner list"][0]["texts"][:3], ["Orders", "Row", "Row"])


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Said(unittest.TestCase):
    def test_too_much_pinned_is_said_with_the_limit(self):
        said = first_screen.describe(FOUND["half pinned"])[0]
        self.assertIn("Pinned parts take 40% of the height on 390 × 844, 40% on 320 × 640, 40% with text at 1.5×\n  Too much. At most 33, 40 and 40%",
                      said)
        fine = first_screen.describe(FOUND["inner list"])[0]
        self.assertIn("Pinned parts take 15% of the height on 390 × 844", fine)
        self.assertNotIn("Too much", fine)
        self.assertNotIn("Pinned", first_screen.describe(FOUND["all in view"])[0])

    def test_what_left_the_page_is_said_apart_from_what_moved_below(self):
        self.assertIn("Gone from the page, unless a tap opens it\n  320 × 640     Tuesday, December 22\n  320 × 640     plumbing and electrical\n"
                      "  320 × 640     Scan\n  Text at 1.5×  Type what you count",
                      first_screen.describe(FOUND["dropped"])[0])
        self.assertNotIn("Gone", first_screen.describe(FOUND["below"])[0])

    def test_a_page_that_opens_scrolled_is_named(self):
        self.assertEqual([case["opens"] for case in FOUND["opens scrolled"]][:2], [78, 78])
        self.assertIn("Opens scrolled down, 78 px on 390 × 844, 78 px on 320 × 640, ", first_screen.describe(FOUND["opens scrolled"])[0])
        self.assertNotIn("Opens", first_screen.describe(FOUND["many lines"])[0])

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

    def test_an_amount_in_two_boxes_is_read_out_as_two(self):
        self.assertEqual(FOUND["amounts"][0]["apart"], ["−₱3,250 | .00", "1.250 | ,50 €", "4 | .5 m³"])
        self.assertIn("Read out in two parts. Keep an amount in one run of text\n  amount   −₱3,250 | .00", first_screen.describe(FOUND["amounts"])[0])
        self.assertNotIn("two parts", first_screen.describe(FOUND["all in view"])[0])

    def test_an_amount_that_is_read_out_whole_is_left_alone(self):
        """A label or a hidden twin says it in one piece. A label on a part without a role is not read."""
        self.assertEqual(FOUND["labelled amounts"][0]["apart"], ["₱1,600 | .00", "₱1,700 | .00"])

    def test_a_mark_that_wanders_down_a_list(self):
        """An arrow behind each name stands somewhere else in every row. One at the edge, in a grid or on a tag does not wander."""
        self.assertEqual(FOUND["loose marks"][0]["loose"], [["an arrow or icon", "Portland cement, 40 kg", 3, 3], ["an arrow or icon", "Juan", 3, 3],
                                                             ["+", "Washed sand", 3, 4]])
        self.assertIn("Marks that stand somewhere else in each row. Put them on one line at the edge\n"
                      "  an arrow or icon at 3 places in 3 rows, from Portland cement, 40 kg\n  an arrow or icon at 3 places in 3 rows, from Juan\n  + at 3 places in 4 rows, from Washed sand",
                      first_screen.describe(FOUND["loose marks"])[0])
        self.assertNotIn("somewhere else", first_screen.describe(FOUND["plain"])[0])

    def test_controls_that_are_only_words(self):
        self.assertEqual(FOUND["plain"][0]["plain"], ["8:45 The Far Acre", "Faint surface"])
        self.assertIn("looks like plain text\n  control  8:45 The Far Acre", first_screen.describe(FOUND["plain"])[0])


if __name__ == "__main__":
    unittest.main()
