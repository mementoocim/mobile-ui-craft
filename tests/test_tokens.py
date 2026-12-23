"""Run from the skill directory with: python -m unittest tests.test_tokens"""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from design_tokens import TokenError, contrast, from_oklch, load, problems, to_oklch  # noqa: E402
import preview_sizes  # noqa: E402
import style_census  # noqa: E402
from token_files import GOOD, changed, color, saved  # noqa: E402


class Fixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def read(self, tokens):
        return load(saved(self.dir, tokens))

    def refusal(self, tokens):
        with self.assertRaises(TokenError) as caught:
            self.read(tokens)
        return str(caught.exception)

    def run_tool(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/design_tokens.py"), *map(str, args)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")


class Colors(unittest.TestCase):
    def test_color_arithmetic(self):
        self.assertEqual(round(contrast("#FFFFFF", "#000000"), 2), 21.0)
        self.assertEqual(round(contrast("#767676", "#FFFFFF"), 2), 4.54)
        l, c, h = to_oklch("#0B6E4F")
        self.assertAlmostEqual(l, 0.4783, 3)
        self.assertAlmostEqual(c, 0.0975, 3)
        self.assertAlmostEqual(h, 164.85, 1)
        self.assertEqual(from_oklch(l, c, h), "#0B6E4F")

    def test_a_color_outside_the_screen_range_keeps_its_hue(self):
        made = from_oklch(0.7, 0.4, 150)
        self.assertAlmostEqual(to_oklch(made)[2], 150, delta=1)
        self.assertAlmostEqual(to_oklch(made)[0], 0.7, delta=0.01)


class Reading(Fixture):
    def test_values_are_resolved(self):
        tokens = self.read(GOOD)
        self.assertEqual(tokens["color.light.accent"].value, "#0B6E4F")
        self.assertEqual(tokens["color.light.ground"].value, "#F5FFFA")
        self.assertEqual(tokens["space.md"].value, 16)
        self.assertEqual(tokens["type.body"].value["fontSize"], 16)
        self.assertEqual(tokens["space.md"].type, "dimension")

    def test_color_objects(self):
        def value(raw):
            return self.read(changed("color.light.line", color(raw)))["color.light.line"].value
        self.assertEqual(value({"colorSpace": "srgb", "components": [1, 0, 0], "alpha": 0.5}), "#FF000080")
        self.assertEqual(value({"colorSpace": "oklch", "components": [0.47834, 0.09749, 164.85]}), "#0B6E4F")
        self.assertEqual(value({"colorSpace": "display-p3", "components": [0, 1, 0], "hex": "#00F900"}), "#00F900")
        self.assertIn("display-p3", self.refusal(changed("color.light.line", color({"colorSpace": "display-p3", "components": [0, 1, 0]}))))

    def test_reference_to_nothing(self):
        self.assertIn("color.light.ink points to {palette.gone}, which does not exist",
                      self.refusal(changed("color.light.ink", color("{palette.gone}"))))

    def test_reference_loop(self):
        looped = changed("palette.a", color("{palette.b}"))
        looped["palette"]["b"] = color("{palette.a}")
        self.assertIn("palette.a refers back to itself", self.refusal(looped))

    def test_a_value_nobody_can_read_is_named(self):
        self.assertIn("color.light.ink", self.refusal(changed("color.light.ink", color("dark green"))))
        self.assertIn("space.md", self.refusal(changed("space.md", {"$value": "16pt"})))
        self.assertIn("space.odd has no $type", self.refusal(changed("space", {"odd": {"$value": 3}})))


class Checking(Fixture):
    def test_good_file_has_no_problems(self):
        self.assertEqual(problems(self.read(GOOD)), [])

    def test_missing_roles(self):
        self.assertIn("color.dark.warning is missing. color.light has it", problems(self.read(changed("color.dark.warning", None))))
        self.assertIn("color.light.danger is missing. color.dark has it", problems(self.read(changed("color.light.danger", None))))
        light_only = changed("color.dark", None)
        del light_only["color"]["light"]["danger"]
        self.assertEqual(problems(self.read(light_only)), ["color.light.danger is missing"])

    def test_one_theme_is_enough(self):
        self.assertEqual(problems(self.read(changed("color.dark", None))), [])

    def test_weak_text_is_named_with_its_numbers(self):
        weak = changed("color.light.ground", color("#FFFFFF"))
        weak["color"]["light"]["inkSoft"] = color("#9A9A9A")
        self.assertIn("light: inkSoft on ground is 2.81, needs 4.5", problems(self.read(weak)))

    def test_a_pale_accent_needs_a_dark_shade_for_what_has_no_words(self):
        """A yellow button is known by its words. A yellow line, dot or tab name on white cannot be seen."""
        yellow = changed("color.light.accent", color("#FFC929"))
        yellow["color"]["light"]["onAccent"] = color("#1B1500")
        found = problems(self.read(yellow))
        self.assertEqual([line.split(" is ")[0] for line in found], ["light: accent on ground", "light: accent on raised"])
        self.assertIn("accentInk", " ".join(found))
        yellow["color"]["light"]["accentInk"], yellow["color"]["dark"]["accentInk"] = color("#6B4E00"), color("#FFD75E")
        self.assertEqual(problems(self.read(yellow)), [])
        yellow["color"]["light"]["accentInk"] = color("#E9C46A")
        self.assertEqual([line.split(" is ")[0] for line in problems(self.read(yellow))],
                         ["light: accentInk on ground", "light: accentInk on raised"])

    def test_a_line_around_a_pale_accent_still_counts(self):
        yellow = changed("color.light.accent", color("#FFC929"))
        yellow["color"]["light"]["onAccent"] = color("#1B1500")
        yellow["color"]["light"]["accentEdge"], yellow["color"]["dark"]["accentEdge"] = color("#1B1500"), color("#EAF3EE")
        self.assertEqual(problems(self.read(yellow)), [])
        yellow["color"]["light"]["accentEdge"] = color("#E9C46A")
        self.assertEqual([line.split(" is ")[0] for line in problems(self.read(yellow))],
                         ["light: accentEdge on ground", "light: accentEdge on raised"])

    def test_see_through_text_is_measured_as_it_looks(self):
        weak = changed("color.light.inkSoft", color("#00000066"))      # 40% black on white looks like #999999
        self.assertIn("light: inkSoft on raised is 2.84, needs 4.5", problems(self.read(weak)))

    def test_a_see_through_surface_is_measured_as_it_looks_on_the_ground(self):
        glass = changed("color.dark.raised", color("#FFFFFF14"))        # 8% white looks like #222826 on the dark ground
        self.assertEqual(problems(self.read(glass)), [])
        pale = changed("color.light.accent", color("#0B6E4F66"))        # 40% green looks like #97C5B6 on the light one
        self.assertIn("light: onAccent on accent is 1.91, needs 4.5", problems(self.read(pale)))

    def test_exit_codes(self):
        self.assertEqual(self.run_tool("check", saved(self.dir, GOOD)).returncode, 0)
        done = self.run_tool("check", saved(self.dir, changed("color.dark.warning", None)))
        self.assertEqual(done.returncode, 1)
        self.assertIn("color.dark.warning is missing", done.stdout)

    def test_command_never_shows_a_traceback(self):
        (self.dir / "half.json").write_text('{"color": ')
        for path in (saved(self.dir, changed("palette.a", color("{palette.a}"))), self.dir / "half.json", self.dir / "none.json"):
            done = self.run_tool("check", path)
            self.assertEqual(done.returncode, 2, done.stderr)
            self.assertNotIn("Traceback", done.stderr)


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Census(Fixture):
    PAGE = """<!doctype html><html><head><style>body{margin:0;padding:16px;font:400 16px/24px Archivo,sans-serif;color:#14201B;background:#F5FFFA}
    h1{font-size:22px;font-weight:700;margin:0 0 8px}p{margin:0 0 8px}button{all:unset;padding:8px 16px;border-radius:10px;background:#0B6E4F;color:#fff}
    </style></head><body><h1>Stops</h1><p>Three left today</p><p>Next one at nine</p><button>Start</button>%s</body></html>"""

    def test_census_names_values_outside_the_tokens(self):
        page = self.dir / "home.html"
        page.write_text(self.PAGE % '<p style="color:#FF0000">Late</p>', encoding="utf-8")
        reports = style_census.measure([page])
        found = style_census.findings(reports, self.read(GOOD))
        self.assertEqual(found["outside"]["color"], ["#ff0000"])
        self.assertEqual({kind for kind, values in found["outside"].items() if values}, {"color"})
        self.assertTrue(0 < found["share"] < 10, found["share"])
        self.assertIn("#ff0000", style_census.describe(reports, self.read(GOOD))[0])
        self.assertNotIn("outside", style_census.findings(reports))

    def test_strays_start_with_the_most_used_and_the_limit_is_said(self):
        page = self.dir / "home.html"
        page.write_text(self.PAGE % ('<p style="color:#FF0000">Late</p>' + '<div style="margin-bottom:3px">Row</div>' * 4), encoding="utf-8")
        text = style_census.describe(style_census.measure([page]), self.read(GOOD))[0]
        self.assertRegex(text, r"Outside the token file: \d+(\.\d)?% of uses\. Keep it under 5%")
        self.assertRegex(text, r"(?s)spacing 3, 4 uses, at div.*color #ff0000, 1 use, at p")
        page.write_text(self.PAGE % "", encoding="utf-8")
        self.assertIn("Outside the token file: 0% of uses\n", style_census.describe(style_census.measure([page]), self.read(GOOD))[0] + "\n")


if __name__ == "__main__":
    unittest.main()
