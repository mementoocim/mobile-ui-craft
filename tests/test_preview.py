"""Run from the skill directory with: python -m unittest discover -s tests"""
import base64
import contextlib
import html
import importlib
import io
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import preview_sizes  # noqa: E402
from test_close_up import pixels  # noqa: E402

BROWSER = preview_sizes.find_browser()
SHELL = """<!doctype html><html><head><meta name="viewport" content="width=device-width">
<style>body{{margin:0;font:16px sans-serif;color:#111;background:#fff}}button{{min-height:48px;min-width:48px}}{css}</style>
</head><body>{body}</body></html>"""


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def page(self, body, css="", name="home.html"):
        path = self.dir / name
        path.write_text(SHELL.format(css=css, body=body), encoding="utf-8")
        return path

    def run_viewer(self, *args):
        out = self.dir / f"out-{len(list(self.dir.iterdir()))}.html"
        done = subprocess.run([sys.executable, str(ROOT / "scripts/preview_sizes.py"), str(args[0]), str(out), *map(str, args[1:])],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace"), out


class Preview(Fixture):
    def test_three_sizes_and_doctype_is_kept(self):
        code, _, _, out = self.run_viewer(self.page("<p>Hi</p>"))
        page = out.read_text(encoding="utf-8")
        self.assertEqual(code, 0)
        for size in ("320 × 640", "390 × 844", "430 × 932"):
            self.assertIn(size, page)
        self.assertEqual(page.count('srcdoc="&lt;!doctype html&gt;'), 3)

    def test_compare_uses_one_size(self):
        first, second = self.page("<p>A</p>", name="map.html"), self.page("<p>B</p>", name="table.html")
        _, _, _, out = self.run_viewer(first, "--compare", second)
        page = out.read_text(encoding="utf-8")
        self.assertIn("01 · map", page)
        self.assertIn("02 · table", page)
        self.assertEqual(page.count('width="390" height="844"'), 2)

    def test_refuses_to_overwrite_and_rejects_bad_input(self):
        page = self.page("<p>Hi</p>")
        done = subprocess.run([sys.executable, str(ROOT / "scripts/preview_sizes.py"), str(page), str(page)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(done.returncode, 2)
        self.assertEqual(self.run_viewer(page, "--sizes", "wide")[0], 2)
        self.assertEqual(self.run_viewer(self.dir / "missing.html")[0], 2)

    def test_the_theme_of_this_computer_does_not_reach_the_picture(self):
        """On a dark computer every page that asks for the theme was photographed dark."""
        source = SHELL.format(body="<script>matchMedia('( Prefers-Color-Scheme : light )')</script>", css=(
            ":root{color-scheme:light dark}p{color:light-dark(#111,#eee)}@media (prefers-color-scheme:dark){body{background:#222}}"
            "@media not all and (prefers-color-scheme: light){b{color:red}}")).replace(
            "<head>", '<head><meta name="color-scheme" content="dark light">')
        for dark, yes, no in ((False, "light", "dark"), (True, "dark", "light")):
            with self.subTest(dark=dark):
                copy = preview_sizes.instrument(source, "frame-1", dark=dark)
                self.assertNotRegex(copy, r"(?i)prefers-color-scheme|light\s+dark|dark\s+light")
                self.assertIn(f"@media {preview_sizes.ANSWERS[dark]}{{body", copy)
                self.assertIn(f"@media not all and {preview_sizes.ANSWERS[not dark]}{{b", copy)
                self.assertIn(f":root{{color-scheme:{yes}}}p", copy)
                self.assertIn(f'content="{yes}"', copy)
        always = SHELL.format(body="", css=":root{color-scheme:dark}")
        self.assertIn(":root{color-scheme:dark}", preview_sizes.instrument(always, "frame-1"))

    def test_unchecked_frame_is_never_a_pass(self):
        text, missing = preview_sizes.describe([("390 × 844", 390, 844, "", ())], {})
        self.assertEqual(missing, 1)
        self.assertIn("NOT CHECKED", text)


@unittest.skipUnless(BROWSER, "No Chrome, Chromium or Edge installed")
class Beside(Fixture):
    """These sheets hold copies of a page, and a copy can load nothing. What lay next to the page was left out without a word."""
    def setUp(self):
        super().setUp()
        for name, text in (("app å/css/app.css", '@font-face{font-family:A;src:url("../fonts/a.woff2") format("woff2")}.hero{background:url(../img/b.png)}'),
                           ("app å/app.js", "document.title='</script' + ' runs'"), ("app å/img/a b.png", "PICTURE"), ("app å/img/b.png", "GROUND"), ("app å/fonts/a.woff2", "FONT"),
                           ("app å/img/c.webp", "SMALL"), ("shared/d.svg", "<svg/>")):
            path = self.dir / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.path = self.dir / "app å/home.html"
        self.path.write_text("""<!doctype html><link rel="stylesheet" href="css/app.css?v=2"><script src="app.js" defer></script>
<img src="img/a%20b.png?v=3" alt=""><img src='img/a b.png' srcset="img/b.png 1x, img/c.webp 2x"><img src=/img/b.png><img src="../shared/d.svg#mark">
<script>rows = [{photo: "img/c.webp"}]</script><img src="img/gone.png"><img src="https://x.example/img/b.png"><img src="data:image/png;base64,AAAA"><p>img/b.png""", encoding="utf-8")

    def test_files_next_to_a_page_are_put_into_it(self):
        data = {name: f"data:{kind};base64,{base64.b64encode(text).decode()}" for name, kind, text in (
            ("a", "image/png", b"PICTURE"), ("b", "image/png", b"GROUND"), ("c", "image/webp", b"SMALL"), ("d", "image/svg+xml", b"<svg/>"), ("font", "font/woff2", b"FONT"))}
        page = preview_sizes.whole(self.path)
        for part in (f'src:url("{data["font"]}") format("woff2")', f'.hero{{background:url({data["b"]})}}</style>', "document.title='<\\/script' + ' runs'",
                     f'<img src="{data["a"]}" alt="">', f"<img src='{data['a']}' srcset=\"{data['b']} 1x, {data['c']} 2x\">", f'<img src={data["b"]}>',
                     f'<img src="{data["d"]}#mark">', f'photo: "{data["c"]}"',
                     'src="img/gone.png"', 'src="https://x.example/img/b.png"', 'src="data:image/png;base64,AAAA"', "<p>img/b.png"):
            self.assertIn(part, page)
        self.assertNotIn("app.css", page)
        self.assertGreater(page.index("document.title"), page.index("<p>img/b.png"), "a script that waits for the page comes after it")

    def test_a_style_sheet_for_the_dark_or_for_print_stays_one(self):
        (self.dir / "app å/css/dark.css").write_text("body{background:#000}", encoding="utf-8")
        self.path.write_text("""<!doctype html><link rel="stylesheet" href="css/dark.css" media="(prefers-color-scheme: dark)">
<link media=print rel=stylesheet href=css/dark.css><link rel="alternate stylesheet" href="css/dark.css" title="Night"><p>Hi""", encoding="utf-8")
        page = preview_sizes.whole(self.path)
        self.assertIn('<style media="(prefers-color-scheme: dark)">body{background:#000}</style>', page)
        self.assertIn("<style media=print>body{background:#000}</style>", page)
        self.assertEqual(page.count("background:#000"), 2, "an alternate style sheet is off until someone picks it")
        self.assertNotIn("prefers-color-scheme", preview_sizes.one_theme(page, False))

    def test_every_tool_that_shows_copies_puts_them_in(self):
        for tool, words in (("preview_sizes", [self.path, self.dir / "a.html", "--audit"]), ("close_up", [self.dir / "a.png", self.path]), ("first_screen", [self.path]),
                            ("before_after", [self.dir / "b.html", "--pair", "Home", self.path, self.path, "--capture", self.dir / "b.png"]),
                            ("color_balance", [self.path]), ("style_census", [self.path])):
            with self.subTest(tool):
                shown, module = [], importlib.import_module(tool)

                def render(_, page, *more):
                    shown.append(html.unescape(html.unescape(page)))
                    raise OSError("seen enough")
                with mock.patch.object(preview_sizes, "render", render), mock.patch.object(preview_sizes, "find_browser", lambda: "browser"), \
                        mock.patch.object(sys, "argv", [tool + ".py", *map(str, words)]), contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()), contextlib.suppress(SystemExit):
                    module.main()
                self.assertIn(base64.b64encode(b"PICTURE").decode(), shown[0])


class Audit(Fixture):
    def audit(self, body, css="", *args):
        code, out, err, _ = self.run_viewer(self.page(body, css), "--sizes", "390x844", "--audit", *args)
        self.assertEqual(code, 0, err)
        return out

    def test_clean_screen_is_quiet(self):
        out = self.audit(
            "<main><h1>Today</h1><p>Three things left</p><button>Start</button><div style='height:900px'></div><p>End</p></main><nav><button>Home</button></nav>",
            "main{padding:16px 16px 80px}nav{position:fixed;bottom:0;left:0;right:0;background:#fff}")
        self.assertIn("nothing flagged", out)

    def test_each_fault_is_reported(self):
        faults = {
            "sideways-scroll": ("<div style='width:500px;height:20px'></div>", ""),
            "small-target": ("<button>x</button>", "button{min-width:0;min-height:0;width:20px;height:20px;padding:0}"),
            "low-contrast": ("<p style='color:#aaa'>Quiet label</p>", ""),
            "tiny-text": ("<p style='font-size:9px'>Fine print</p>", ""),
            "no-name": ("<button><svg width='24' height='24'></svg></button>", ""),
            "other-name": ("<button aria-label='See all armchairs'>See all 4</button>", ""),
            "unheard": ("<div role='img' aria-label='A kingfisher'><button>Remove photo</button></div>", ""),
            "emoji": ("<p>Good morning \U0001F44B</p>", ""),
            "truncated": ("<p style='width:60px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis'>A very long name</p>", ""),
            "cut-off": ("<div style='height:20px;overflow:hidden'><p style='margin:0;line-height:60px'>Half gone</p></div>", ""),
            "broken-word": ("<p style='width:70px;overflow-wrap:anywhere'>Amoxicillin</p>", ""),
            "spills-out": ("<div style='width:60px;background:#ddd;white-space:nowrap'>Much wider text</div>", ""),
            "collision": ("<div style='display:flex'><div style='width:40px;white-space:nowrap'>Marketplace</div><div>Messages</div></div>", ""),
            "covered": ("<div style='height:1200px'></div><p style='margin:0'>Last row</p><nav>Bar</nav>",
                        "nav{position:fixed;bottom:0;left:0;right:0;height:60px;background:#fff}"),
            "script-error": ("<script>localStorage.getItem('x')</script>", ""),
        }
        # One browser launch. Each fault gets its own frame.
        pages = [self.page(body, css, name=kind + ".html") for kind, (body, css) in faults.items()]
        code, out, err, _ = self.run_viewer(pages[0], "--audit", "--compare", *pages[1:])
        self.assertEqual(code, 0, err)
        sections = dict(re.findall(r"^\d+ · ([\w-]+): (.*(?:\n .*)*)", out, re.M))
        self.assertEqual(set(sections), set(faults))
        for kind in faults:
            with self.subTest(kind):
                self.assertIn(f"\n {kind}:", sections[kind])

    def test_waits_for_layout_that_runs_on_the_next_frame(self):
        out = self.audit("<p id='n' style='width:90px;overflow-wrap:anywhere;margin:0'>Amoxicillin</p>"
                         "<script>new ResizeObserver(function(){requestAnimationFrame(function(){"
                         "document.getElementById('n').style.width='auto'})}).observe(document.getElementById('n'))</script>",
                         "", "--text-scale", "1.5")
        self.assertIn("nothing flagged", out)

    def test_an_ellipsis_is_reported_once(self):
        out = self.audit("<p style='overflow:hidden;white-space:nowrap;text-overflow:ellipsis'><bdi>" + "Long preview " * 9 + "</bdi></p>")
        self.assertIn(" truncated:", out)
        self.assertNotIn("cut-off", out)

    def test_padding_from_a_pseudo_element_counts_as_target(self):
        out = self.audit("<div style='padding:60px'><button aria-label='Close'>×</button></div>",
                         "button{all:unset;position:relative;width:24px;height:24px;display:block}button::after{content:'';position:absolute;inset:-12px}")
        self.assertNotIn("small-target", out)

    def test_text_behind_an_opaque_sheet_is_not_a_collision(self):
        out = self.audit("<p style='position:absolute;top:20px;left:20px;margin:0'>Under sheet</p>"
                         "<div style='position:absolute;top:0;left:0;right:0;height:90px;background:#fff'><p style='margin:20px'>On the sheet</p></div>")
        self.assertNotIn("collision", out)

    def test_hidden_and_moving_content_is_not_misread(self):
        out = self.audit("<details><summary style='padding:14px'>Past sessions</summary><p>Row</p><p>Row</p></details><div style='height:1200px'></div>"
                         "<details><summary style='padding:14px'>More</summary><p>Hidden row</p></details><div style='height:70px'></div>"
                         "<b style='writing-mode:vertical-rl'>Vertical spine title</b><p class='in'>Fading in</p><nav>Bar</nav>",
                         "nav{position:fixed;bottom:0;left:0;right:0;height:60px;background:#fff}"
                         "@keyframes f{from{opacity:.1}}.in{animation:f 60s;padding-bottom:80px}")
        self.assertIn("nothing flagged", out)

    def test_force_replaces_output_but_never_an_input(self):
        page, shot, out = self.page("<p>Hi</p>"), self.dir / "s.png", self.dir / "o.html"
        run = lambda target, *extra: subprocess.run(
            [sys.executable, str(ROOT / "scripts/preview_sizes.py"), str(page), str(target), "--sizes", "390x844", "--capture", str(shot), *extra],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE).returncode
        self.assertEqual([run(out), run(out), run(out, "--force"), run(page, "--force")], [0, 2, 0, 2])

    def test_tap_shows_the_next_state(self):
        out = self.audit("<button id='go' onclick=\"this.nextSibling.textContent='Saved '+String.fromCodePoint(0x1F389)\">Save</button><p></p>",
                         "", "--tap", "#go", "--tap", "#gone")
        self.assertIn("Start: nothing flagged", out)
        self.assertRegex(out, r"After tapping #go: 1 to look at\s+emoji")
        self.assertIn("Nothing to tap at #gone", out)

    def test_large_text_and_dark_mode(self):
        body = "<div class='tabs'><span>Marketplace</span><span>Messages</span><span>Profile</span><span>Saved</span></div>"
        css = ".tabs{display:flex}.tabs span{flex:1;min-width:0;text-align:center}"
        self.assertIn("nothing flagged", self.audit(body, css))
        self.assertIn("collision", self.audit(body, css, "--text-scale", "1.5"))
        self.assertIn("low-contrast", self.audit("<p>Hello there</p>", "@media (prefers-color-scheme: dark){body{background:#222}}", "--dark"))
        both = ":root{color-scheme:light dark}body{background:light-dark(#fff,#222)}"
        self.assertIn("nothing flagged", self.audit("<p>Hello there</p>", both))
        self.assertIn("low-contrast", self.audit("<p>Hello there</p>", both, "--dark"))

    def test_a_computer_set_to_dark_gives_the_same_picture(self):
        """A frame without a sandbox follows the color scheme of the page around it, as every frame follows a dark computer."""
        source = SHELL.format(body="<p>Hello there</p>", css=(
            ":root{color-scheme:light dark}p{color:light-dark(#111,#222)}@media (prefers-color-scheme: dark){body{background:#222}}"))
        size = ((390, 844),)
        for dark, kinds in ((False, []), (True, ["low-contrast"])):
            page = preview_sizes.comparison([("home", source)], size, dark=dark).replace('sandbox="allow-scripts"', 'style="color-scheme:dark"')
            report = preview_sizes.render(BROWSER, page, (560, 980), 1, None)[0]["frame-1"]
            with self.subTest(dark=dark):
                self.assertEqual([one["kind"] for one in report["findings"]], kinds)

    def test_letters_have_no_colored_edges(self):
        """A phone smooths them in gray. Windows does it in color, and that then stands in the picture that is judged."""
        fonts, shot = self.dir / "fonts.conf", self.dir / "shot.png"
        edit = '<edit name="rgba" mode="assign"><const>rgb</const></edit>'         # asks Linux for what Windows does by itself
        fonts.write_text('<fontconfig><include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
                         f'<match target="pattern">{edit}</match><match target="font">{edit}</match></fontconfig>', encoding="utf-8")
        with mock.patch.dict(os.environ, {"FONTCONFIG_FILE": str(fonts)}):
            preview_sizes.render(BROWSER, '<!doctype html><body style="background:#fff;color:#000">Black words', (300, 120), 0, shot)
        seen = [one for row in pixels(shot) for one in row]
        self.assertLess(min(seen), (60, 60, 60))        # the words are there
        self.assertEqual(max(max(one) - min(one) for one in seen), 0)

    def test_capture_writes_the_whole_comparison(self):
        shot = self.dir / "shot.png"
        code, _, err, _ = self.run_viewer(self.page("<p>Hi</p>"), "--capture", shot)
        self.assertEqual(code, 0, err)
        width, height = struct.unpack(">II", shot.read_bytes()[16:24])
        self.assertGreater(width, 320 + 390 + 430)
        self.assertGreater(height, 932)


if __name__ == "__main__":
    unittest.main()
