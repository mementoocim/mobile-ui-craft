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
.whole::after,.veil::after,.ground::before{content:"";position:absolute;inset:0}.veil::after,.ground::before{background:#fff}.ground::before{z-index:-1}.tile{display:inline-block;background:#eee;padding:0 6px}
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
    "large figure": '<div style="background:#fff;height:300px"><b style="display:inline-block;font:700 132px/1 sans-serif;height:.8em">18</b> sacks'
                    '<p style="margin:0;background:#fff">102 too few</p></div>',
    "large figure cut": '<div style="height:690px">Top</div><b style="display:block;font:700 132px/1 sans-serif">18</b><div class="bar">Go</div>',
    "half pinned": '<div class="bar" style="height:40%">Go</div>' + "<p>Row</p>" * 60,
    "inner list": '<div style="display:flex;flex-direction:column;height:100vh"><h1 style="margin:0;height:64px">Orders</h1>'
                  '<div style="flex:1;overflow:auto;scroll-behavior:smooth">' + "<p>Row</p>" * 60 + '</div><div style="height:64px">Go</div></div>',
    "header that sticks later": '<div style="height:60px">9:41</div><h1 style="position:sticky;top:0;margin:0;height:84px;background:#eee">Orders</h1>'
                                + "<p>Row</p>" * 60,
    "dropped": """<style>@media (max-width:360px){.wide{display:none}}</style><p class="wide">Tuesday, December 22</p>
        <p>3 of 9 counted<span class="wide">, plumbing and electrical</span></p><button class="box"><span class="wide">Scan</span> +</button>
        <p>Dana <b>Whitfield</b></p><p id="hint">Type what you count</p><div style="height:700px">Shelf 3B</div><p>Last period ₱48,215.40</p>
        <script>addEventListener("resize",function(){var hint=document.getElementById("hint"),big=parseFloat(getComputedStyle(hint).fontSize)>20;
        hint.hidden=big;if(big)document.querySelector("b").outerHTML="<i>Whit</i><i>field</i>"})</script>""",
    "asks the body": """<p id="words">Shelf 3B</p><script>addEventListener("resize",function(){
        document.getElementById("words").hidden=parseFloat(getComputedStyle(document.body).fontSize)>20})</script>""",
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
# Words as a note quotes them, each with the part of a page that says them.
SAYS = {
    "₱1,406.00": '<p><span>₱</span><input value="1,406.00"></p>',
    "138 pcs": '<p><input value="138"> pcs</p>',
    "₱2,500": "<p>₱2,500<small>.00</small></p><p>3 left</p>",
    "Search by name": '<p><label for="q">Find</label> <input id="q" placeholder="Search by name"></p>',
    "Paid by card": "<p><select><option>Cash<option selected>Paid by card</select></p>",
    "1,250円": "<p>合計1,250円</p>",
    "支払う": "<button>今すぐ支払う</button>",
    "72.40": "<p>\u200e72.40\u200e kg</p>",
    "Zwischensumme": "<p>Zwi&shy;schen&shy;summe</p>",
    'Hollow block, 4"': "<p>Hollow block, 4”</p>",
    "Fish &amp; chips": "<p>Fish &amp; chips</p>",
    "Call Amina, night vet": "<button><b>Call Amina</b><br>night vet</button>",
    "Paracetamol": '<div style="width:9em;overflow:hidden;white-space:nowrap;text-overflow:ellipsis">Paracetamol 500 mg tablet</div>',
    "Add a note": '<button aria-label="Add a note">+</button>',
    "No time out": '<div style="display:contents">No time out</div>',
    "Row 7, seat 21": '<svg viewBox="0 0 200 12" width="400" height="24" style="display:block"><text y="10" font-size="10">Row 7, seat 21</text></svg>',
    "04:27": '<div style="display:flex;gap:4px;font-size:40px;line-height:48px"><span>04</span>\n<span>:</span>\n<span>27</span></div>',
    "02:53": '<p style="font-size:20px;line-height:24px"><b class="tile">02</b>:<b class="tile">53</b></p>',
    "7,316": "<p>" + "".join(f'<i style="display:inline-block">{one}</i>' for one in "7,316") + "</p>",
    "14 Acacia Street": '<p><input style="width:200px;letter-spacing:.5em" value="482915"> <input style="width:150px" value="14 Acacia Street"></p>',
    "Order 77": '<div style="position:relative">Order 77 <a class="whole" href="#" style="background:#111;color:#fff">Open it</a></div>',
}
# Words that stand only inside other words and numbers, or where nobody can see them.
LACKS = {
    "9": "<p>9:41</p>", "6": "<p>6:14 PM</p>", "12": "<p>12.75 kg</p>", "₱17": "<p>₱17,500</p><p>3 left</p>", "138": "<p>₱138.50</p>",
    "कम": "<p>कमी</p>", "GCash": "<p><select><option>Cash<option>GCash</select></p>", "Undo": '<button><span style="display:none">Undo</span>Back</button>',
    "8 of 20": "<progress>8 of 20</progress>", "43": "<table><td>4<td>3</table>", "Teflon tape": '<p style="color:transparent">Teflon tape</p>',
    "85": '<div style="display:flex;gap:12px"><b>8</b><b>5</b></div>',
}
OVER = "position:absolute;left:0;right:0;top:0;bottom:0;"
DRAWING = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='40' height='20'%3E%3C{}/%3E%3C/svg%3E"
# Words that are on the page and out of sight.
COVERED = {
    "₱1,406.00": '<div style="position:relative"><a href="#" style="display:block;position:relative;height:130px">Order 138<b style="position:absolute;left:0;'
                 'bottom:0">₱1,406.00</b></a><i style="position:absolute;left:0;right:0;bottom:0;height:24px;background:#fff"></i></div>',
    "250 mg": '<div style="width:7.5em;overflow:hidden;white-space:nowrap;text-overflow:ellipsis">Cetirizine 250 mg tablet</div>',
    "₱12,345.00": '<div style="width:80px;overflow:hidden;white-space:nowrap">₱12,345.00</div>',
    "₱912,380.50": '<div style="position:relative;width:200px;text-align:right">₱912,380.50<button aria-label="Scan" style="position:absolute;right:0;top:-12px;'
                   'width:48px;height:48px;border-radius:50%;background:#111"></button></div>',
    "Gate 10": f'<div style="position:relative">Gate 10<i style="{OVER}background:linear-gradient(#111,#222)"></i></div>',
    "Gate 11": f'<div style="position:relative">Gate 11<i style="{OVER}background:#ffffff8c;backdrop-filter:blur(20px)"></i></div>',
    "Leave at the gate": '<div style="position:absolute;top:1400px"><textarea>Leave at the gate</textarea></div>',
    "Gate 12": f'<div style="position:relative">Gate 12<i style="{OVER}background:linear-gradient(to top in oklab,#fff calc(100% - 4px),#0000)"></i></div>',
    "Gate 13": f'<div style="position:relative">Gate 13<i class="ground" style="{OVER}z-index:1"></i></div>',
    "Gate 14": '<div class="veil" style="position:relative"><p>Gate 14</p></div>',
    "Gate 15": f"""<div style="position:relative">Gate 15<img alt="" style="{OVER}width:100%;height:100%" src="{DRAWING.format("rect width='40' height='20'")}"></div>""",
}
# Layers that hide nothing where the words stand: a closed one, a thin one, a sheen, one that is solid only at its foot, a single
# ruled line, a canvas with nothing on it and a cut-out picture.
CLEAR = "".join(f'<{one} style="position:fixed;inset:0;width:100%;height:100%;pointer-events:none;{style}"></{one}>' for one, style in (
    ("div", "background:#000;opacity:0"), ("div", "background:#000;opacity:.3"), ("div", "background:linear-gradient(#fff3,#0000)"),
    ("div", "background:linear-gradient(#0000 60%,#fff 80%)"), ("canvas", ""),
    ("div", "background:linear-gradient(90deg,#0000 calc(50% - .5px),#111 calc(50% - .5px),#111 calc(50% + .5px),#0000 calc(50% + .5px))")))
CLEAR += f"""<img alt="" style="position:fixed;inset:0;width:100%;height:100%" src="{DRAWING.format("circle cx='36' cy='16' r='3'")}">"""
# A sheet over the page. What stands above it can still be read, and nothing there can be tapped.
BEHIND = '<h1 style="margin:0">Order 138</h1><p>₱1,406.00 due</p><p style="position:absolute;bottom:40px">Leave at the gate</p>'
SHEETS = {
    "modal": BEHIND + """<dialog id="sheet" style="margin:auto 0 0;border:0;width:100%;max-width:none;height:240px;box-sizing:border-box">Pay with
        <button class="box">Cash</button></dialog><script>sheet.showModal()</script>""",
    "sleeping page": f'<main inert>{BEHIND}</main><div class="bar" style="height:240px">Pay with <button class="box">Cash</button></div>',
}
DARK = {name: SHEETS["modal"] + f"<style>dialog::backdrop{{{style}}}</style>" for name, style in
        {"dark backdrop": "background:#000c", "blurred backdrop": "backdrop-filter:blur(9px)"}.items()}
FITS = """<div id="w" style="width:300px"><b id="a" style="white-space:nowrap;font-size:72px;line-height:1.1">₱1,248,406.00</b></div>
    <script>new ResizeObserver(function () { for (var s = 72; s > 20; s--) { a.style.fontSize = s + "px"; if (a.offsetWidth <= w.clientWidth) return } }).observe(w)</script>"""
CHAT = """<div style="height:100vh;display:flex;flex-direction:column"><h1 style="font-size:20px;margin:0;padding:12px">Rita, florist</h1>
    <div id="list" style="flex:1;overflow:auto;padding:0 12px">%s<p>Running late?</p></div><div style="height:64px">Write</div></div>
    <script>list.scrollTop = list.scrollHeight</script>""" % "".join(f"<p>Message {i}, a line of the chat</p>" for i in range(30))
TURN = '<p id="say">Total</p><script>if (innerWidth < 300) say.textContent = "Turn your phone"</script>'
SIZES = """<p style="font-size:clamp(12px,4.4vw,17px)">Last dose 9:40</p><input style="font-size:13px" value="138">
    <p><b style="font-size:40px">12</b> <span style="font-size:13px">minutes away</span></p>
    <svg viewBox="0 0 1000 100" width="300" height="30"><text y="60" font-size="40">Gate 7</text></svg>
    <div style="transform:scale(.6);transform-origin:0 0">Skip the queue</div>"""
MARKS = """<!-- Layout note
Moment: two friends book together, and one says "wait"
Together: in view at once
  Facts: « Payer », „Weiter“, “Go”, 「支払う」, "3/4" pipe, 4"", "…"
  May come first: "none"
  Waiting: none
Shape: rows, not "tiles"
-->"""
UNSPACED = """<!-- Layout note
Together: “合计”和“支付”, "合計"と"支払う"
-->"""
FOUND = {}


def quoting(words):
    """A layout note that quotes these words."""
    return "<!-- Layout note\nTogether: %s\n-->" % ", ".join(f'"{one}"' for one in words)


def noted(note, body):
    """A mockup as the skill asks for it: the layout note right after the doctype."""
    return (PAGE % body).replace("<!doctype html>", "<!doctype html>\n" + note, 1)


def setUpModule():
    """Look at every page once, a few at a time. Each one takes the browser some seconds."""
    if preview_sizes.find_browser():
        pages = {name: PAGE % body for name, body in PAGES.items()}
        pages.update({"promised": noted(NOTE, PROMISED), "kept": noted(KEPT, PAGES["all in view"]), "silent": noted(SILENT, PAGES["all in view"]),
                      "small": noted(SMALL, FAINT), "says": noted(quoting(SAYS), "".join(SAYS.values())), "lacks": noted(quoting(LACKS), "".join(LACKS.values())),
                      "covered": noted(quoting(COVERED), "".join(COVERED.values())), "marks": noted(MARKS, PAGES["all in view"]),
                      "marks without spaces": noted(UNSPACED, PAGES["all in view"]), "fits": PAGE % FITS,
                      "clear": noted(quoting(["Platform 2", "Platform 9"]), '<p>Platform 2</p><p style="position:absolute;top:790px">Platform 9</p>' + CLEAR),
                      "chat": noted(quoting(["Running late?", "Write"]), CHAT), "turn": noted(quoting(["Total"]), TURN),
                      "sizes": noted(quoting(["Last dose 9:40", "138", "12 minutes away", "Gate 7", "Skip the queue"]), SIZES),
                      "note in one line": noted('<!-- Layout note. Moment: a queue. Together: "Go". Shape: "rows" -->', PAGES["all in view"])})
        pages.update({name: noted(quoting(["Order 138", "₱1,406.00 due", "Leave at the gate", "Pay with", "Cash"]), body) for name, body in {**SHEETS, **DARK}.items()})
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
        for note, code in ((KEPT, 0), (KEPT.replace("Go", "Undo"), 1), (SILENT, 1), ("", 1)):
            with self.subTest(note=note):
                self.path.write_text(noted(note, PAGES["all in view"]), encoding="utf-8")
                self.assertEqual(self.run_tool(self.path).returncode, code)

    @unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
    def test_several_pages_are_told_apart(self):
        other = self.path.with_name("detail.html")
        for page, note in ((self.path, KEPT), (other, KEPT.replace("Go", "Undo"))):
            page.write_text(noted(note, PAGES["all in view"]), encoding="utf-8")
        done = self.run_tool(self.path, other)
        self.assertEqual(done.returncode, 1)
        self.assertRegex(done.stdout, r"(?s)^home\.html\n.*\ndetail\.html\n.*Undo")
        self.assertNotIn("home.html", self.run_tool(self.path).stdout)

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

    def test_the_text_grows_as_it_does_in_the_preview_tool(self):
        """Every part grows and the body keeps its size, so a page that asks the body fits itself in neither."""
        self.assertEqual(self.dropped("asks the body"), [[], []])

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

    def states(self, name, case=0):
        return {words: state for words, state, _ in FOUND[name][case]["together"]}

    def test_words_are_found_however_the_page_sets_them(self):
        """Beside a field, in a field, over two lines, on a button that has only a mark, in writing without spaces, with signs nobody sees."""
        self.assertEqual(self.states("says"), {words.replace("&amp;", "&"): "in view" for words in SAYS})

    def test_a_part_of_a_word_or_number_and_words_nobody_sees_are_not_the_words(self):
        self.assertEqual(self.states("lacks"), dict.fromkeys(LACKS, "nowhere"))

    def test_every_letter_has_to_be_in_sight(self):
        """The box of a link is no proof for the words in it, and an amount without its last digits is another amount."""
        self.assertEqual(self.states("covered"), dict.fromkeys(COVERED, "below"))

    def test_a_layer_hides_only_where_it_is_solid(self):
        self.assertEqual([self.states("clear", case)["Platform 2"] for case in range(3)], ["in view"] * 3)
        self.assertEqual(self.states("clear")["Platform 9"], "below")

    def test_words_behind_an_open_sheet_are_seen_where_it_ends(self):
        for name in SHEETS:
            for case in range(3):
                with self.subTest(sheet=name, case=case):
                    self.assertEqual(self.states(name, case), {"Order 138": "in view", "₱1,406.00 due": "in view", "Leave at the gate": "below",
                                                               "Pay with": "in view", "Cash": "in view"})

    def test_words_behind_a_dark_or_blurred_backdrop_are_not_seen(self):
        for name in DARK:
            with self.subTest(sheet=name):
                self.assertEqual(self.states(name, 0), {"Order 138": "below", "₱1,406.00 due": "below", "Leave at the gate": "below",
                                                        "Pay with": "in view", "Cash": "in view"})

    def test_a_list_that_stands_at_its_newest_line_keeps_it(self):
        self.assertEqual([self.states("chat", case) for case in range(3)], [{"Running late?": "in view", "Write": "in view"}] * 3)
        self.assertNotIn("Opens", first_screen.describe(FOUND["chat"])[0])

    def test_the_page_finds_the_size_of_the_phone_when_it_loads(self):
        self.assertEqual([self.states("turn", case) for case in range(3)], [{"Total": "in view"}] * 3)

    def test_the_size_that_is_drawn_counts_on_both_phones(self):
        """In a field, in a drawing and in a part that is scaled. A small unit beside a large figure is fine."""
        self.assertEqual([{words: size for words, _, size in case["together"]} for case in FOUND["sizes"][:2]],
                         [{"Last dose 9:40": 17, "138": 13, "12 minutes away": 40, "Gate 7": 12, "Skip the queue": 10.2},
                          {"Last dose 9:40": 14.1, "138": 13, "12 minutes away": 40, "Gate 7": 12, "Skip the queue": 10.2}])
        self.assertIn("  14.1 px       Last dose 9:40, on 320 × 640\n  13 px         138\n  12 px         Gate 7\n  10.2 px       Skip the queue\n",
                      first_screen.describe(FOUND["sizes"])[0])

    def test_what_counts_as_a_quotation(self):
        """Any language's marks, with an inch mark inside, only under Together. "none" and an empty form line promise nothing."""
        self.assertEqual([words for words, _, _ in FOUND["marks"][0]["together"]], ["Payer", "Weiter", "Go", "支払う", '3/4" pipe, 4"'])
        self.assertEqual([words for words, _, _ in FOUND["note in one line"][0]["together"]], ["Go"])

    def test_quotations_in_writing_without_spaces(self):
        self.assertEqual([words for words, _, _ in FOUND["marks without spaces"][0]["together"]], ["合计", "支付", "合計", "支払う"])

    def test_words_that_only_one_case_lacks_come_with_the_case(self):
        cases = [dict(FOUND["kept"][0], together=[["Go", state, 17]]) for state in ("in view", "nowhere", "in view")]
        self.assertIn("\n  Go, on 320 × 640\n", first_screen.describe(cases)[0])

    def test_a_note_without_quotes_and_a_page_without_a_note(self):
        self.assertEqual([case["together"] for case in FOUND["silent"]], [[], [], []])
        self.assertEqual([case["together"] for case in FOUND["all in view"]], [None, None, None])

    def test_what_is_missing_is_said_first(self):
        said = first_screen.describe(FOUND["promised"])[0]
        self.assertTrue(said.startswith("The layout note keeps 10 words and figures in view together. Out of view\n"
                                        "  390 × 844     give a reason\n  320 × 640     Add an item\n  320 × 640     give a reason\n"), said)
        self.assertIn("\nNowhere on the page in these words. Put them there, or quote what the screen says\n  2 pc\n  Void sale\n  406.00\n", said)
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

    def test_a_page_that_fits_its_own_text_is_checked(self):
        """The browser reports an observer that changes what it watches as an error, and the page works."""
        self.assertEqual([first_screen.drawn(case) for case in FOUND["fits"]], [True] * 3, FOUND["fits"][0].get("error"))

    def test_nothing_lost_is_said_plainly(self):
        self.assertEqual(first_screen.describe(FOUND["all in view"])[0].count("keeps everything"), 2)

    def test_a_line_cut_lengthwise_by_a_bar(self):
        self.assertEqual([case["cut"] for case in FOUND["cut"]], [["Your stop, 6:03"], [], ["Your stop, 6:03"]])
        self.assertIn("Cut lengthwise by an edge or a bar\n  390 × 844     Your stop, 6:03\n  Text at 1.5×  Your stop, 6:03",
                      first_screen.describe(FOUND["cut"])[0])

    def test_a_large_figure_is_cut_where_its_digits_are(self):
        """The box of large type reaches far above and below the digits, so designers trim it. That cuts nothing."""
        self.assertEqual([FOUND[name][0]["cut"] for name in ("large figure", "large figure cut")], [[], ["18"]])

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
