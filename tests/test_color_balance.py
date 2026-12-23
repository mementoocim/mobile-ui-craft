"""Run from the skill directory with: python -m unittest tests.test_color_balance"""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import color_balance  # noqa: E402
import preview_sizes  # noqa: E402
from tests.test_close_up import pixels  # noqa: E402

# Bands across the whole width: (color, percent of the height).
TINTED = (("#C4DAC0", 50), ("#FFFFFF", 45), ("#FC7C4C", 5))
QUIET = (("#FFFFFF", 70), ("#F2F2F3", 20), ("#1C1B1A", 5), ("#FC7C4C", 5))


def page(bands, dark=()):
    def rules(rows):
        return "".join(f"i:nth-of-type({n}){{background:{color};height:{share}vh}}" for n, (color, share) in enumerate(rows, 1))
    night = f"@media (prefers-color-scheme: dark){{{rules(dark)}}}" if dark else ""
    return (f"<!doctype html><html><head><title>Home</title><style>body{{margin:0}}i{{display:block}}{rules(bands)}{night}</style></head>"
            f"<body>{'<i></i>' * len(bands)}</body></html>")


def picture(path, bands, width=60, height=200):
    """A real PNG with the same bands."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join((b"\0" + bytes.fromhex(color[1:]) * width) * round(height * share / 100) for color, share in bands)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
    return path


def found(*areas):
    """What the browser would report for these colors, in percent."""
    return color_balance.merge([[int(color[1:], 16), share * 100] for color, share in areas], 10000)


class Classes(unittest.TestCase):
    def test_white_gray_and_black_may_lean_a_little_toward_a_hue(self):
        for color in ("#FFFFFF", "#F4F4F5", "#FCFBF9", "#8A8A8E", "#1B1C1F", "#000000"):
            self.assertEqual(color_balance.Area(color, 50).kind, "neutral", color)

    def test_a_tint_over_the_screen_and_a_navy_night_are_soft_colors(self):
        for color in ("#C4DAC0", "#ADD5DC", "#F6E7C8", "#0F172A", "#134632", "#0E3A36"):
            self.assertEqual(color_balance.Area(color, 50).kind, "soft", color)

    def test_a_brand_orange_or_a_system_blue_is_strong(self):
        for color in ("#FC7C4C", "#B13E03", "#007AFF", "#00B14F"):
            self.assertEqual(color_balance.Area(color, 50).kind, "strong", color)

    def test_a_full_teal_is_strong_although_a_screen_cannot_show_more_of_it(self):
        for color in ("#007979", "#00695C"):
            self.assertEqual(color_balance.Area(color, 50).kind, "strong", color)

    def test_names_say_what_a_person_would_call_it(self):
        for color, name in (("#FFFFFF", "white"), ("#F7F7F8", "near white"), ("#141414", "near black"), ("#FC7C4C", "orange"),
                            ("#C4DAC0", "soft green"), ("#134632", "deep green"), ("#007AFF", "blue"), ("#D92D20", "red"), ("#FFC107", "yellow")):
            self.assertEqual(color_balance.Area(color, 50).name, name, color)


class Areas(unittest.TestCase):
    def test_shades_that_look_the_same_are_one_area(self):
        areas = found(("#FFFFFF", 40), ("#FEFEFE", 20), ("#FC7C4C", 5), ("#FB7D4E", 1))
        self.assertEqual([(area.color, round(area.share)) for area in areas], [("#FFFFFF", 60), ("#FC7C4C", 6)])

    def test_a_card_on_its_ground_stays_a_second_area(self):
        self.assertEqual(len(found(("#FFFFFF", 50), ("#F2F2F3", 40))), 2)

    def test_the_many_small_colors_of_a_photo_are_no_area(self):
        photo = [(f"#{(n * 71) % 256:02X}{(n * 113) % 256:02X}{(n * 37) % 256:02X}", 0.2) for n in range(1, 41)]
        self.assertEqual([area.color for area in found(("#FFFFFF", 90), *photo)], ["#FFFFFF"])

    def test_a_small_strong_spot_still_counts(self):
        self.assertEqual([area.color for area in found(("#FFFFFF", 95), ("#D92D20", 0.4), ("#EDEDED", 0.4))], ["#FFFFFF", "#D92D20"])


class Findings(unittest.TestCase):
    def say(self, *areas):
        return "\n".join(color_balance.describe("home", found(*areas)))

    def test_a_tint_over_the_screen_is_named_with_its_share(self):
        said = self.say(("#C4DAC0", 45), ("#F7FDF6", 38), ("#FC7C4C", 5))
        self.assertIn("soft color 45%", said)
        self.assertIn("Soft color covers 45%", said)
        self.assertIn("#C4DAC0", said.split("Soft color covers")[1])

    def test_white_with_one_accent_has_nothing_to_fix(self):
        said = self.say(("#FFFFFF", 66), ("#F2F2F3", 18), ("#1C1B1A", 6), ("#FC7C4C", 5), ("#B13E03", 1), ("#DDF3E4", 2))
        self.assertNotIn("covers", said)
        self.assertNotIn("full strength", said)
        self.assertIn("neutral 90%, soft color 2%, strong color 6%", said)

    def test_strong_color_over_a_quarter_of_the_screen_is_too_much(self):
        self.assertIn("Strong color covers 28%", self.say(("#FFFFFF", 60), ("#1F7A43", 28)))
        self.assertNotIn("Strong color covers", self.say(("#FFFFFF", 70), ("#1F7A43", 24)))

    def test_a_third_hue_at_full_strength_is_named(self):
        self.assertNotIn("full strength", self.say(("#FFFFFF", 80), ("#FC7C4C", 4), ("#1F7A43", 1)))
        self.assertNotIn("full strength", self.say(("#FFFFFF", 80), ("#007AFF", 4), ("#2A3FD0", 1), ("#1F7A43", 1)))     # two blues are one
        said = self.say(("#FFFFFF", 80), ("#FC7C4C", 4), ("#1F7A43", 1), ("#1D4ED8", 1))
        self.assertIn("3 colors at full strength: orange 4%, green 1%, blue 1%", said)

    def test_a_screen_that_is_only_a_picture_says_so(self):
        self.assertIn("picture", "\n".join(color_balance.describe("map", [])))


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def html(self, name, text):
        (self.dir / name).write_text(text, encoding="utf-8")
        return self.dir / name

    def run_tool(self, *args, **env):
        return subprocess.run([sys.executable, str(ROOT / "scripts/color_balance.py"), *map(str, args)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", env={**os.environ, **env})


class Arguments(Fixture):
    def test_never_replaces_a_screen_or_an_earlier_picture(self):
        shot = picture(self.dir / "shot.png", QUIET)
        before = shot.read_bytes()
        self.assertEqual(self.run_tool(shot, "--capture", shot, "--force").returncode, 2)
        self.assertEqual(self.run_tool(self.html("home.html", page(QUIET)), "--capture", shot).returncode, 2)
        self.assertEqual(shot.read_bytes(), before)

    def test_no_browser_is_not_a_pass(self):
        done = self.run_tool(picture(self.dir / "shot.png", QUIET), MOBILE_UI_CRAFT_BROWSER="no-such-browser")
        self.assertEqual(done.returncode, 3)
        self.assertIn("NOT CHECKED", done.stderr)

    def test_other_files_are_refused(self):
        self.assertEqual(self.run_tool(self.html("notes.txt", "x")).returncode, 2)


@unittest.skipUnless(preview_sizes.find_browser(), "needs Chrome, Chromium or Edge")
class Rendered(Fixture):
    def test_a_page_and_a_screenshot_of_any_app_are_counted_alike(self):
        done = self.run_tool(self.html("home.html", page(TINTED)), picture(self.dir / "app.png", QUIET))
        self.assertEqual(done.returncode, 0, done.stderr)
        first, second = done.stdout.split("app.png")
        for text in ("50%  #C4DAC0  soft green", "45%  #FFFFFF  white", "5%  #FC7C4C  orange", "Soft color covers 50%"):
            self.assertIn(text, first)
        self.assertIn("neutral 95%, soft color 0%, strong color 5%", second)
        self.assertNotIn("covers", second)

    def test_the_page_finds_the_size_of_the_phone_when_it_loads(self):
        turn = '<script>if (innerWidth < 300) document.body.innerHTML = "<p>Turn your phone</p>"</script></body>'
        self.assertIn("50%  #C4DAC0", self.run_tool(self.html("home.html", page(TINTED).replace("</body>", turn))).stdout)

    def test_the_dark_version_is_its_own_count(self):
        done = self.run_tool(self.html("home.html", page(QUIET, dark=(("#141414", 80), ("#1E1E1F", 10), ("#F2F2F3", 5), ("#FF9A73", 5)))), "--dark")
        self.assertIn("80%  #141414  near black", done.stdout)

    def test_the_picture_shows_each_screen_in_gray_and_for_color_blind_eyes(self):
        shot = self.dir / "colors.png"
        done = self.run_tool(picture(self.dir / "app.png", (("#D92D20", 50), ("#2E7D32", 50)), 390, 844), "--capture", shot)
        self.assertEqual(done.returncode, 0, done.stderr)
        rows = pixels(shot)
        views = [[rows[y][x] for y in (200, 700)] for x in color_balance.columns(390)]
        self.assertEqual(views[0], [(0xD9, 0x2D, 0x20), (0x2E, 0x7D, 0x32)])
        for color in views[1]:
            self.assertLess(max(color) - min(color), 3)
        for color in views[2]:                              # red and green both turn into an olive tone
            self.assertGreater(min(color[0], color[1]), color[2])

    def test_a_page_whose_own_code_fails_is_named(self):
        done = self.run_tool(self.html("home.html", page(QUIET).replace("</body>", "<script>missing()</script></body>")))
        self.assertIn("missing is not defined", done.stdout)

    def test_a_page_that_draws_nothing_is_not_a_white_screen(self):
        for body in ("", '<div id="app"></div><script>throw new Error("no data")</script>'):
            with self.subTest(body=body):
                done = self.run_tool(self.html("home.html", f"<!doctype html><title>Home</title>{body}"))
                self.assertEqual(done.returncode, 3)
                self.assertIn("home.html: NOT CHECKED. One color covers it all, #FFFFFF", done.stdout)

    def test_a_broken_picture_is_not_a_pass(self):
        bad = self.dir / "bad.png"
        bad.write_bytes(b"\x89PNG\r\n\x1a\nnothing")
        done = self.run_tool(bad, picture(self.dir / "app.png", QUIET))
        self.assertEqual(done.returncode, 3)
        self.assertIn("bad.png: NOT CHECKED", done.stdout)
        self.assertIn("neutral 95%", done.stdout)


if __name__ == "__main__":
    unittest.main()
