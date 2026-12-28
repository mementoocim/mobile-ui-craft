"""Run from the skill directory with: python -m unittest tests.test_check"""
import contextlib
import io
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from before_after import png_size  # noqa: E402
import check  # noqa: E402
import preview_sizes  # noqa: E402

BROWSER = unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
SHELL = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<style>body{{margin:0;font:16px sans-serif;color:#111;background:#fff}}button{{min-height:48px;min-width:48px}}{css}</style>
</head><body><p>An app has time to load, so a page with hardly a word on it is given three seconds. This sentence is here to spare the tests that wait.</p>{body}</body></html>"""
BAR = "nav{position:fixed;bottom:0;left:0;right:0;height:60px;background:#fff}"
LONG = "<p>One line</p><div style='height:1200px'></div><p style='margin:0'>Last row</p>"

# What someone cannot read, reach or use. Each page has one of these.
FAULTS = {
    "sideways-scroll": ("<div style='width:500px;height:20px'></div><p>Wide</p>", ""),
    "small-target": ("<button>x</button><p>Tap</p>", "button{min-width:0;min-height:0;width:20px;height:20px;padding:0}"),
    "low-contrast": ("<p style='color:oklch(75% 0.02 80)'>Quiet label</p>", ""),
    "tiny-text": ("<p style='font-size:9px'>Fine print</p>", ""),
    "no-name": ("<button><svg width='24' height='24'></svg></button><p>Tap</p>", ""),
    "other-name": ("<button aria-label='See all armchairs'>See all 4</button><p>Tap</p>", ""),
    "unheard": ("<div role='img' aria-label='A kingfisher'><button>Remove photo</button></div><p>Tap</p>", ""),
    "number": ("<p class='n'>Ligaya Marikit de los Reyes ₱1,406.00</p>", ".n{width:170px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}"),
    "cut-off": ("<div style='height:20px;overflow:hidden'><p style='margin:0;line-height:60px'>Half gone</p></div>", ""),
    "broken-word": ("<p style='width:70px;overflow-wrap:anywhere'>Amoxicillin</p>", ""),
    "spills-out": ("<div style='width:60px;background:#ddd;white-space:nowrap'>Much wider text</div>", ""),
    "collision": ("<div style='display:flex'><div style='width:40px;white-space:nowrap'>Marketplace</div><div>Messages</div></div>", ""),
    "covered": (LONG + "<nav>Bar</nav>", BAR),
    "script-error": ("<p>Hi</p><script>nothing.here()</script>", ""),
    "not-loaded": ("<p>Hi</p><img src='gone.jpg' alt=''>", ""),
}
# Two kinds of the same fault, each where an earlier check looked away.
AXIS = ("<div aria-hidden='true' style='position:relative;height:30px'><span style='position:absolute;left:90px'>Today</span>"
        "<span style='position:absolute;left:120px'>Payday 28 Oct</span></div>")
CHART = ("<svg width='300' height='40' role='img' aria-label='Sales'><text x='10' y='20'>January</text><text x='40' y='20'>February</text></svg>")
# Decisions a designer may take. They are named, and the page still holds.
CHOICES = {
    "emoji": ("<p>Good morning \U0001F44B</p>", "", "Emoji"),
    "target": ("<button aria-label='Close'>x</button><p>Tap</p>", "button{min-width:0;min-height:0;width:36px;height:36px;padding:0}", "44"),
    "dots": ("<p class='n'>A very long name of a very long shop on a very long street</p>",
             ".n{overflow:hidden;white-space:nowrap;text-overflow:ellipsis}", "three dots"),
    "bars": (LONG + "<div style='height:460px'></div><nav>Bar</nav>", BAR.replace("60px", "360px"), "of the height"),
    "plain": ("<div onclick='1' style='padding:16px'>Skip this step</div><p>Tap</p>", "", "plain text"),
    "left out": ("<p>Total</p><p class='more'>Kahapon ₱918.50</p>", "@media(max-width:360px){.more{display:none}}",
                 "On the phone, but not on small phone: Kahapon ₱918.50"),
    "apart": ("<div style='display:flex'><b>₱1,406</b><span>.00</span></div><p>Total</p>", "", "screen reader"),
    "longer words": ("<button aria-label='Thursday 13 May, 5 stops'><b>Thu</b> <i>13</i></button><p>Tap</p>", "", "Spoken in longer words than shown, which other audits count as a fault: “Thu 13”"),
    "sliced": ("<div style='height:700px'></div><p style='position:absolute;top:771px;margin:0;font:20px/24px sans-serif'>About an inch left on top</p>"
               "<div style='height:600px'></div><nav>Bar</nav>", BAR, "An edge or a bar runs through: About an inch left on top"),
}
# What earlier checks called a fault and nobody would.
QUIET = {
    "see-through cover": (LONG + "<div class='glow'></div>", ".glow{position:fixed;inset:auto 0 0;height:90px;background:linear-gradient(transparent,transparent)}"),
    "header of a list of its own": ("<div class='list'><h2>Today</h2>" + "".join(f"<p>Row {n}</p>" for n in range(30)) + "</div>",
                                    ".list{height:300px;overflow:auto}h2{position:sticky;top:0;margin:0;background:#fff;height:220px}"),
    "letters filled with a gradient": ("<h1>Aurora</h1>", "h1{background:linear-gradient(90deg,#035,#a03);-webkit-background-clip:text;-webkit-text-fill-color:transparent}"),
    "letters drawn as an outline": ("<h1>Which bird?</h1>", "h1{font:900 60px/1 sans-serif;-webkit-text-fill-color:#fff;-webkit-text-stroke:4px #111;paint-order:stroke fill}"),
    "spoken names that hold what the control shows": (
        "<button aria-label='Thu 13, 5 stops'><b>Thu</b><i>13</i></button><button aria-label='Close'>×</button><button aria-label='Pay 1,406.00 pesos'>PAY ₱1,406.00</button>"
        "<button aria-label='Search by date'>Search by date (YYYY-MM-DD)</button><button aria-label='Account of Bea'>B</button><button aria-label='白いシャツをカートに入れる'>カートに入れる</button>"
        "<button aria-label='Back'><span class='icon'>arrow_back</span></button><button aria-label='Bag, 2 pieces'><span>Bag</span><span class='only'>Open what you put in</span></button>"
        "<p id='what'>Order 12</p><button aria-labelledby='verb what'><span id='verb'>Open</span></button>",
        ".icon{font-family:'Material Symbols Outlined',sans-serif}.only{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}"),
    "a control beside a picture, and one that nothing can reach": (
        "<div role='img' aria-label='A kingfisher'><i>Photo</i></div><button>Remove photo</button><div role='button' tabindex='0' style='padding:16px'>Open <button tabindex='-1'>More</button></div>", ""),
    "a link in a sentence": ("<p>By going on you accept the <a href='#a'>terms</a> of this shop.</p>", ""),
    "a large word close to the next line": ("<h1>Bea</h1><p style='margin:0'>on lates till Thursday</p>", "h1{font:900 110px/.8 sans-serif;margin:0}"),
    "a notice about a page that fits its own text": ("<p id='f'>Fits</p><script>new ResizeObserver(function(){f.style.height=f.offsetHeight%99+1+'px'}).observe(f)</script>", ""),
    "a keypad": ("".join(f"<button style='all:unset;width:90px;height:64px'>{n}</button>" for n in range(1, 10)), ""),
    "the head of a table that only a screen reader reads": (
        "<table><thead><tr><th><button style='width:60px;height:20px;min-height:0'>Lagay</button></th></tr></thead><tr><td>Tubo</td></tr></table>",
        "thead{position:absolute;left:300px;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}"),
    "two lines of words on a picture at the end": (
        LONG.replace("<p style='margin:0'>Last row</p>", "<div class='tile'><i></i><p><span>Chicken inasal, one hundred and eighty-nine. Seven</span></p></div>"),
        ".tile{position:relative;height:300px}.tile i{position:absolute;inset:0;background:#333}.tile p{position:absolute;bottom:0;left:16px;width:300px;color:#fff}"),
    "a number as large as a picture": ("<div class='lane'><b aria-hidden='true'>9</b></div>",
                                       ".lane{height:80px;overflow:hidden;background:#a33}.lane b{font:900 190px/1 sans-serif;color:#fff}"),
    "a row that passes under a bar with a gradient": (
        "<div class='air'></div><p style='margin:0'>Ada paid for dinner</p><div style='height:1200px'></div><nav><b>Activity</b></nav>",
        ".air{height:400px}nav{position:fixed;left:0;right:0;bottom:0;height:320px;background:linear-gradient(#fff,#fff)}"),
    "the dark layer of a closed sheet": (LONG + "<div class='dim'></div>", ".dim{position:fixed;inset:0;background:#000;opacity:0;pointer-events:none}"),
    "the phone's own clock, which lets taps through, above a header that stays": (
        "<b>7:52</b><header>Inbox</header>" + LONG,
        "body{padding-top:50px}b{position:fixed;z-index:9;top:12px;left:35px;pointer-events:none}header{position:sticky;top:0;padding:47px 20px 9px;background:#fff}"),
    "a clock": ("<p>It is <span id='t'></span> now</p><script>t.textContent='9:'+(10+innerWidth%7)+' '</script>", ""),
}


@BROWSER
class Check(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def page(self, body, css="", name="home.html"):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(SHELL.format(css=css, body=body), encoding="utf-8")
        return path

    def run_tool(self, *words):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), mock.patch.object(sys, "argv", ["check.py", *map(str, words)]):
            try:
                code = check.main()
            except SystemExit as end:
                code = end.code
        return code, out.getvalue(), err.getvalue()

    def parts(self, said):
        """What was said about each page: {name: (faults, worth a look)}."""
        found = {}
        for name, text in re.findall(r"(?ms)^(\S[^\n]*?\.html)  (.*?)(?=^\S|\Z)", said):
            faults, _, look = text.partition("Worth a look")
            found[name] = (faults if faults.startswith("FAULTS") else "", look)
        return found

    def test_a_page_that_holds(self):
        shot = self.dir / "check.png"
        code, said, wrong = self.run_tool(self.page("<h1>Today</h1><p>Three things left</p><button>Start</button>"), "--capture", shot)
        self.assertEqual((code, wrong), (0, ""), said)
        self.assertIn("No faults", said)
        self.assertIn("says nothing about how it looks", said)
        self.assertEqual(png_size(shot)[0], 24 + 320 + 2 * 390 + 2 * 16)

    def test_a_picture_holds_no_more_than_two_screens(self):
        shot = self.dir / "check.png"
        code, said, _ = self.run_tool(*(self.page(f"<p>Screen {n}</p>", name=f"{n}.html") for n in range(3)), "--capture", shot)
        self.assertEqual(code, 0, said)
        self.assertEqual([line for line in said.splitlines() if line.endswith(".png")], [str(shot), str(self.dir / "check-2.png")])
        self.assertGreater(png_size(shot)[1], 1.8 * png_size(self.dir / "check-2.png")[1])

    def test_what_someone_cannot_use_is_a_fault(self):
        code, said, wrong = self.run_tool(*(self.page(body, css, f"{name}.html") for name, (body, css) in FAULTS.items()))
        self.assertEqual((code, wrong), (1, ""), said)
        found = self.parts(said)
        for name in FAULTS:
            with self.subTest(name):
                self.assertRegex(found[f"{name}.html"][0], rf"(?m)^  {name} ")
                self.assertEqual(len(found[f"{name}.html"][0].strip().splitlines()), 2, said)

    def test_words_that_run_into_each_other_in_a_chart(self):
        code, said, _ = self.run_tool(self.page(AXIS, name="axis.html"), self.page(CHART, name="chart.html"))
        self.assertEqual(code, 1)
        self.assertRegex(said, r"collision +span “Today” runs into “Payday 28 Oct” \(every view\)")
        self.assertRegex(said, r"collision +text “January” runs into “February” \(every view\)")

    def test_words_that_let_a_tap_through_are_looked_at_too(self):
        """The browser leaves them out when it is asked what lies at a point."""
        for kind, (body, css) in {"covered": FAULTS["covered"], "low-contrast": FAULTS["low-contrast"], "collision": FAULTS["collision"]}.items():
            with self.subTest(kind):
                code, said, _ = self.run_tool(self.page(body, css + "p,div{pointer-events:none}"))
                self.assertEqual(code, 1, said)
                self.assertRegex(said, rf"(?m)^  {kind} ")

    def test_an_outline_counts_when_it_can_be_seen(self):
        for line, code in (("4px #111", 0), ("4px #ddd", 1), (".3px #111", 1)):
            with self.subTest(line):
                self.assertEqual(self.run_tool(self.page("<h1>Which bird?</h1>", f"h1{{font:900 60px/1 sans-serif;-webkit-text-fill-color:#fff;-webkit-text-stroke:{line}}}"))[0], code)

    def test_what_a_screen_reader_says_and_leaves_out(self):
        """Who steers by voice says the words that are on the control. A part with the role of a picture is read as one piece."""
        code, said, _ = self.run_tool(self.page(
            "<button aria-label='See all armchairs'>See all 4</button><a href='#s' aria-label='See all sofas'>See all 7</a>"
            "<div class='card' role='button' tabindex='0'>Low Maintenance <button>Save</button></div>"
            "<div class='sheet' aria-hidden='true'><button>Take out</button></div>", "a,.card{display:block;padding:16px}"))
        self.assertEqual(code, 1, said)
        self.assertRegex(said, r"(?m)^  other-name +button “See all armchairs” shows “See all 4”, a “See all sofas” shows “See all 7” and the spoken name leaves that out \(every view\)$")
        self.assertRegex(said, r"(?m)^  unheard +button “Save” stands in div\.card, which a screen reader reads as one piece \(every view\)$")
        self.assertRegex(said, r"(?m)^  unheard +button “Take out” stands in div\.sheet, which is hidden from screen readers \(every view\)$")

    def test_a_layer_that_takes_no_tap_makes_no_target(self):
        body, css = FAULTS["small-target"]
        for taps, kinds in (("auto", []), ("none", ["small-target"])):
            code, said, _ = self.run_tool(self.page(body, css + f"button{{position:relative;margin:20px}}button::after{{content:'';position:absolute;inset:-14px;pointer-events:{taps}}}"))
            self.assertEqual((code, re.findall(r"(?m)^  (small-target) ", said)), (len(kinds), kinds), said)

    def test_a_choice_is_named_and_is_no_fault(self):
        code, said, wrong = self.run_tool(*(self.page(body, css, f"{name}.html") for name, (body, css, _) in CHOICES.items()))
        self.assertEqual((code, wrong), (0, ""), said)
        found = self.parts(said)
        for name, (_, _, words) in CHOICES.items():
            with self.subTest(name):
                self.assertIn(words, found[f"{name}.html"][1])

    def test_false_alarms_of_earlier_checks_stay_quiet(self):
        code, said, wrong = self.run_tool(*(self.page(body, css, f"{number}.html") for number, (body, css) in enumerate(QUIET.values())))
        self.assertEqual((code, wrong), (0, ""), said)
        self.assertNotIn("FAULTS", said)
        self.assertNotIn("Bars keep much", self.parts(said)[f"{list(QUIET).index('the dark layer of a closed sheet')}.html"][1])

    def test_a_fault_is_named_once_with_the_views_it_is_in(self):
        code, said, _ = self.run_tool(self.page(
            "<p style='color:#aaa'>Quiet label</p><p class='one'>Prescription</p>", ".one{width:120px;overflow-wrap:anywhere}"))
        self.assertEqual(code, 1)
        self.assertEqual(said.count("Quiet label"), 1)
        self.assertRegex(said, r"low-contrast .*Quiet label.*\(every view\)")
        self.assertRegex(said, r"broken-word .*\(text at 1\.5×\)")

    def test_equal_faults_share_a_line(self):
        rows = "".join(f"<p style='color:#aaa'>Shop number {n}</p>" for n in range(6))
        code, said, _ = self.run_tool(self.page(rows))
        self.assertEqual((code, said.count("low-contrast")), (1, 1), said)
        self.assertRegex(said, r"low-contrast +p “Shop number 0” 2\.32:1, p “Shop number 1” 2\.32:1, .* and 2 more needs 4\.5:1 \(every view\)")

    def test_a_fault_behind_many_harmless_findings_is_not_lost(self):
        """A page lists its findings in the order they stand on it. Chips of 36 px, then the close button nobody can hit."""
        short = ".n{width:170px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}"
        pages = {
            "small-target": ("".join(f"<button class='chip'>Filter {n}</button> " for n in range(8)) + "<button class='x' aria-label='Close'>x</button>",
                             "button{min-width:0;min-height:0;height:36px;width:80px;padding:0}.x{width:14px;height:14px}"),
            "number": ("".join(f"<p class='n'>Shop number {n} on a very long street</p>" for n in range(8)) + "<p class='n'>Ligaya Marikit de los Reyes ₱1,406.00</p>", short),
            "tiny-text": ("".join(f"<p style='font-size:10.5px'>Label {n}</p>" for n in range(8)) + "<p style='font-size:7px'>Two tablets</p>", "")}
        code, said, _ = self.run_tool(*(self.page(body, css, f"{name}.html") for name, (body, css) in pages.items()))
        self.assertEqual(code, 1, said)
        for name, (faults, look) in self.parts(said).items():
            with self.subTest(name):
                self.assertRegex(faults, rf"(?m)^  {name[:-5]} .*(Close|Ligaya|Two tablets)")
                self.assertRegex(look, r"and \d more")

    def test_after_a_tap(self):
        page = self.page("<button id='go'>Go on</button><p id='r'></p><script>go.onclick=function(){r.innerHTML=\"<span style='color:#bbb'>Saved</span>\"}</script>")
        code, said, _ = self.run_tool(page, "--tap", "#go")
        self.assertEqual(code, 1)
        self.assertRegex(said, r"low-contrast .*Saved.*\(after #go\)")
        code, said, _ = self.run_tool(page, "--tap", "#nowhere")
        self.assertEqual(code, 3)
        self.assertIn("Nothing to tap at #nowhere", said)

    def test_a_tap_goes_to_the_page_that_has_it(self):
        """Two screens are checked at once, and the button to try is often on the second."""
        other = self.page("<p>Six rows</p>", name="list.html")
        page = self.page("<button data-do='take'>Take</button><p id='r'></p><script>document.querySelector('[data-do]').onclick=function(){r.innerHTML=\"<i style='color:#bbb'>Taken</i>\"}</script>")
        code, said, _ = self.run_tool(other, page, "--tap", "[data-do='take']")
        self.assertEqual(code, 1, said)
        self.assertRegex(said, r"(?m)^list\.html  No faults")
        self.assertRegex(said, r"low-contrast .*Taken.*\(after \[data-do='take'\]\)")
        code, said, _ = self.run_tool(other, page, "--tap", "#gone")
        self.assertEqual(code, 3)
        self.assertEqual(said.count("Nothing to tap at #gone"), 1, said)

    def test_a_tap_that_opens_the_next_page(self):
        """The main button of a mockup is often a link to its second screen. The taps that are left go on there."""
        self.page("<p style='color:#bbb'>Owed since May</p><button id='paid'>Paid</button><p id='r'></p>"
                  "<script>paid.onclick=function(){r.innerHTML=\"<i style='color:#bbb'>Settled</i>\"}</script>", name="detail.html")
        page = self.page("<a id='go' href='detail.html' style='display:block;padding:16px'>Open the order</a>")
        code, said, wrong = self.run_tool(page, "--tap", "#go", "--tap", "#paid")
        self.assertEqual((code, wrong), (1, ""), said)
        self.assertRegex(said, r"low-contrast .*Owed since May.*\(after #go, after #paid\)")
        self.assertRegex(said, r"low-contrast .*Settled.*\(after #paid\)")
        self.assertNotIn("Nothing to tap", said)

    def test_a_tap_that_leads_nowhere_names_the_page(self):
        for name in ("home.html", "index.html"):        # an index.html in the folder is not the page that was asked for
            with self.subTest(name):
                code, said, wrong = self.run_tool(self.page("<a id='go' href='detail.html?id=12' style='display:block;padding:16px'>Open the order</a>", name=name), "--tap", "#go")
                self.assertEqual((code, wrong), (1, ""), said)
                self.assertRegex(said, r"(?m)^  not-loaded +/detail\.html is not there \(after #go\)$")

    def test_what_lies_behind_an_open_sheet_is_not_covered(self):
        """It comes back when the sheet closes. A bar that a tap brings and that stays is another thing."""
        for name, mark, kinds in (("a dialog", "<dialog id='s'><h2>Take out</h2><button>12 sacks</button></dialog>", []),
                                  ("a part that says it is one", "<div id='s' role='dialog' aria-modal='true' hidden><h2>Take out</h2><button>12 sacks</button></div>", []),
                                  ("a bar", "<div id='s' hidden><h2>View bag</h2><button>12 sacks</button></div>", ["covered"])):
            with self.subTest(name):
                code, said, _ = self.run_tool(self.page(
                    f"<button id='go'>Go on</button>{LONG}{mark}<script>go.onclick=function(){{s.showModal?s.showModal():s.hidden=false}}</script>",
                    "#s{position:fixed;inset:auto 0 0;height:300px;width:auto;max-width:none;margin:0;border:0;padding:0;background:#fff}"), "--tap", "#go")
                self.assertEqual((code, re.findall(r"(?m)^  (\S+) ", said)), (len(kinds), kinds), said)

    def test_a_page_with_a_dark_version_is_checked_in_dark_too(self):
        css = "p{color:#222}@media (prefers-color-scheme:dark){body{background:#1a1a1a}}"
        code, said, _ = self.run_tool(self.page("<p>Follows the phone</p>", css))
        self.assertEqual(code, 1)
        self.assertRegex(said, r"low-contrast .*\(dark\)")

    def test_the_views_that_were_looked_at_are_named(self):
        """Dark was left out for a linked style sheet and for every build, and nothing said so."""
        dark, usual = "@media (prefers-color-scheme: dark){body{background:#1a1a1a;color:#eee}}", "small phone, phone, text at 1.5×"
        for name in ("app.css", "dist/a/app.css"):
            (self.dir / name).parent.mkdir(parents=True, exist_ok=True)
            (self.dir / name).write_text(dark, encoding="utf-8")
        for body, more in (("<p>Hi</p>", ""), ("<link rel='stylesheet' href='app.css?v=2'><p>Hi</p>", ", dark")):
            self.assertIn(f"home.html  No faults in {usual}{more}\n", self.run_tool(self.page(body))[1])
        for body, words, seen, left in (("<p>Hi</p>", (), "", True), ("<p>Hi</p>", ("--dark",), ", dark", False),
                                        ("<link rel='stylesheet' href='/a/app.css'><p>Hi</p>", (), ", dark", False)):
            self.page(body, name="dist/index.html")
            code, said, _ = self.run_tool(self.dir / "dist", "--route", "orders", *words)
            self.assertIn(f"/orders  No faults in {usual}{seen}\n", said)
            self.assertEqual("Dark was not looked at. Add --dark if the app has it." in said, left, said)

    def test_files_next_to_the_page_and_one_folder_up_are_found(self):
        page = self.page("<p>Hi</p><img src='pics/a.svg' alt=''><img src='../shared/b.svg' alt=''>", name="app å/home.html")
        for name in ("app å/pics/a.svg", "shared/b.svg"):
            (self.dir / name).parent.mkdir(exist_ok=True)
            (self.dir / name).write_text('<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"/>', encoding="utf-8")
        code, said, _ = self.run_tool(page)
        self.assertEqual(code, 0, said)

    def test_an_exported_app_by_its_routes(self):
        self.page("<p id='r'></p><script>r.textContent='You are at '+location.pathname+'. '+'Rows. '.repeat(30)</script>", name="dist/index.html")
        code, said, _ = self.run_tool(self.dir / "dist", "--route", "/orders", "--route", "/orders/12", "--capture", self.dir / "check.png")
        self.assertEqual(code, 0, said)
        self.assertRegex(said, r"(?m)^/orders  No faults")
        self.assertRegex(said, r"(?m)^/orders/12  No faults")

    def test_what_a_build_lacks_is_told_apart_from_what_the_network_would_bring(self):
        self.page("<p>Hi</p><img src='/gone.png' alt=''><img src='https://photos.example/a.jpg' alt=''>", name="dist/index.html")
        _, said, _ = self.run_tool(self.dir / "dist", "--route", "orders")
        self.assertIn("    Not in the build: /gone.png\n", said)
        self.assertIn("    Not loaded, because the app is shown offline: photos.example\n", said)

    def test_a_page_that_shows_nothing_is_not_a_pass(self):
        page = self.dir / "drawn.html"
        page.write_text("<!doctype html><canvas width='300' height='300'></canvas>", encoding="utf-8")
        code, said, _ = self.run_tool(page)
        self.assertEqual(code, 3)
        self.assertIn("NOT CHECKED in small phone, phone, text at 1.5×. It draws on a canvas", said)

    def test_a_view_that_shows_nothing_does_not_hide_the_faults_of_the_others(self):
        code, said, _ = self.run_tool(self.page("<p style='color:#bbb'>Take two tablets</p><script>if(innerWidth<360)document.body.innerHTML='<canvas></canvas>'</script>"))
        self.assertEqual(code, 3)
        self.assertIn("home.html  NOT CHECKED in small phone. It draws on a canvas", said)
        self.assertRegex(said, r"(?m)^  low-contrast +.*Take two tablets.*\(phone, text at 1\.5×\)$")

    def test_a_route_that_git_bash_has_rewritten(self):
        """On Windows it hands over C:/Program Files/Git/orders for /orders, and an app shows its page for unknown addresses."""
        self.page("<p>Hi</p>", name="dist/index.html")
        code, _, wrong = self.run_tool(self.dir / "dist", "--route", "C:/Program Files/Git/orders")
        self.assertEqual(code, 2)
        self.assertIn("Write it without the first slash, such as orders", wrong)

    def test_wrong_input(self):
        page = self.page("<p>Hi</p>")
        for words in ((), (self.dir / "gone.html",), (self.dir,), (page, self.dir), (page, "--route", "/a"), (page, "--capture", self.dir / "a.jpg"),
                      (page, "--text-scale", "9")):
            self.assertEqual(self.run_tool(*words)[0], 2, words)

    def test_without_a_browser_nothing_is_called_checked(self):
        with mock.patch.object(preview_sizes, "find_browser", lambda: None):
            code, said, wrong = self.run_tool(self.page("<p>Hi</p>"))
        self.assertEqual(code, 3)
        self.assertIn("NOT CHECKED", wrong)


if __name__ == "__main__":
    unittest.main()
