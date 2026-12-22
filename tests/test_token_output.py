"""Run from the skill directory with: python -m unittest tests.test_token_output"""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from design_tokens import TokenError, document, export, load, problems, ramp  # noqa: E402
import preview_sizes  # noqa: E402
import style_census  # noqa: E402
from token_files import GOOD, changed, color, saved  # noqa: E402

ROLES = ("ground", "raised", "line", "ink", "inkSoft", "accent", "onAccent", "success", "warning", "danger")
TARGETS = ("css", "ts", "dart", "swift", "kotlin")


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.file = saved(cls.dir, GOOD)
        cls.tokens = load(cls.file)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_tool(self, *args):
        return subprocess.run([sys.executable, str(ROOT / "scripts/design_tokens.py"), *map(str, args)],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")


class Ramp(Fixture):
    def test_quiet_ramp_keeps_the_hue(self):
        self.assertEqual(ramp("#0B6E4F", 0.012)["97"], "#EEF8F3")
        self.assertEqual(ramp("#0B6E4F", 0.012)["36"], "#383F3B")

    def test_ramp_needs_a_color(self):
        self.assertEqual(self.run_tool("ramp").returncode, 2)
        done = self.run_tool("ramp", "greenish")
        self.assertEqual(done.returncode, 2)
        self.assertNotIn("Traceback", done.stderr)
        self.assertIn("#EEF8F3", self.run_tool("ramp", "#0B6E4F", "--chroma", "0.012").stdout)


class Export(Fixture):
    def test_every_role_reaches_every_target(self):
        for target in TARGETS:
            text = export(self.tokens, target)
            flat = text.replace("-", "").lower()
            with self.subTest(target):
                self.assertIn("Generated from", text.splitlines()[0])
                for role in ROLES:
                    self.assertIn(role.lower(), flat)
                # Screens use roles, so raw palette names stay in the token file.
                self.assertNotIn("palette", flat)

    def test_color_notation(self):
        self.assertIn("ground: '#F5FFFA'", export(self.tokens, "ts"))
        self.assertIn("Color(0xFFF5FFFA)", export(self.tokens, "dart"))
        self.assertIn("Color(0xFFF5FFFA)", export(self.tokens, "kotlin"))
        self.assertIn("--color-ink-soft: #4C5A53;", export(self.tokens, "css"))

    def test_transparency_goes_where_each_platform_wants_it(self):
        tokens = load(saved(self.dir, changed("color.light.line", color("#11223344")), "clear.json"))
        self.assertIn("#11223344", export(tokens, "css"))
        self.assertIn("0x44112233", export(tokens, "dart"))
        self.assertIn("0x44112233", export(tokens, "kotlin"))

    def test_react_native_line_height_is_absolute(self):     # 22 px at 1.2
        self.assertIn("lineHeight: 26", export(self.tokens, "ts"))

    def test_in_between_weights_become_ones_the_platform_accepts(self):
        # React Native, Flutter and SwiftUI only take hundreds. 650 made React Native's own types refuse the file.
        tokens = load(saved(self.dir, changed("type.title.$value.fontWeight", 650), "between.json"))
        self.assertIn("fontWeight: '700'", export(tokens, "ts"))
        self.assertIn("FontWeight.w700", export(tokens, "dart"))
        self.assertIn(".weight(.bold)", export(tokens, "swift"))
        self.assertIn("FontWeight(650)", export(tokens, "kotlin"))
        self.assertIn("650 22px", export(tokens, "css"))

    def test_nothing_is_left_out_silently(self):
        tree = changed("weight.strong", {"$type": "fontWeight", "$value": 650})
        tree["edge"] = {"card": {"$type": "border", "$value": {"color": "#000000", "style": "solid",
                                                              "width": {"value": 1, "unit": "px"}}}}
        tokens = load(saved(self.dir, tree, "loose.json"))
        weights = {"css": "--weight-strong: 650;", "ts": "strong: '700'", "dart": "strong = FontWeight.w700;",
                   "swift": "strong = Font.Weight.bold", "kotlin": "strong = FontWeight(650)"}
        for target in TARGETS:
            with self.subTest(target):
                self.assertIn(weights[target], export(tokens, target))
                self.assertIn("Not exported: edge.card (border)", export(tokens, target))

    def test_both_themes_are_in_every_target(self):
        for target in TARGETS:
            with self.subTest(target):
                self.assertIn("0F1613", export(self.tokens, target))     # the dark ground

    def test_names_that_are_not_words_in_code(self):
        tokens = load(saved(self.dir, changed("space.2xl", {"$value": {"value": 32, "unit": "px"}}), "odd.json"))
        self.assertIn("'2xl': 32", export(tokens, "ts"))
        self.assertIn("--space-2xl: 32px;", export(tokens, "css"))
        for target in ("dart", "swift", "kotlin"):
            self.assertNotRegex(export(tokens, target), r"[ .]2xl\b")

    def test_a_role_of_the_product_gets_a_name_that_code_accepts(self):
        tree = changed("color.light.status.paid", color("#1E7A45"))
        tree["color"]["dark"]["status"] = {"paid": color("#6FD08F")}
        for name in ("light", "dark"):
            tree["color"][name].update({"chart-1": color("#8A5200"), "On hold": color("#B3261E")})
        tokens = load(saved(self.dir, tree, "own.json"))
        self.assertEqual(problems(tokens), [])
        written = {"css": r"--color-([^:]+):", "ts": r"(?m)^    ([^:]+): '#", "dart": r"final Color ([^;]+);",
                   "swift": r"static let ([^=]+) = Color\(light", "kotlin": r"val ([^:]+): Color,"}
        for target, pattern in written.items():
            names = re.findall(pattern, export(tokens, target))
            with self.subTest(target):
                self.assertLessEqual({"chart1", "status-paid", "on-hold"} if target == "css" else {"chart1", "statusPaid", "onHold"}, set(names))
                self.assertEqual([name for name in names if not re.fullmatch(r"[a-z][\w-]*" if target == "css" else r"[a-z]\w*", name)], [])

    def test_two_roles_with_one_name_in_code_are_named(self):
        tree = changed("color.light.status.paid", color("#1E7A45"))
        tree["color"]["light"]["statusPaid"] = color("#0B6E4F")
        done = self.run_tool("export", saved(self.dir, tree, "twins.json"), "--to", "ts")
        self.assertEqual(done.returncode, 2, done.stdout)
        self.assertIn("color.light.status.paid and color.light.statusPaid", done.stderr)

    def test_a_file_someone_wrote_is_not_replaced(self):
        out = self.dir / "theme.ts"
        run = lambda *more: self.run_tool("export", self.file, "--to", "ts", "--out", out, *more).returncode
        self.assertEqual([run(), run()], [0, 0])                 # its own earlier output may be replaced
        out.write_text("export const mine = 1;\n")
        self.assertEqual(run(), 2)
        self.assertIn("mine", out.read_text())
        self.assertEqual(run("--force"), 0)


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Halves(Fixture):
    """The sheet of a UI kit shows both themes on one page, each half marked with data-theme."""

    PAGE = """<!doctype html><html{}><head><style>{}
section{{padding:16px;background:var(--color-ground);color:var(--color-ink)}}</style></head><body>
<section data-theme="light">Light <input aria-label="Amount"></section>
<section data-theme="dark">Dark <input aria-label="Amount"></section></body></html>"""

    def test_each_half_is_drawn_in_its_own_colors(self):
        want = {part: {self.tokens[f"color.{name}.{part}"].value.lower() for name in ("light", "dark")} for part in ("ink", "ground")}
        pages = []
        # An app's own switch stands on the html element.
        for name, root in (("phone", ""), ("light", ' data-theme="light"'), ("dark", ' data-theme="dark"')):
            pages.append(self.dir / f"{name}.html")
            pages[-1].write_text(self.PAGE.format(root, export(self.tokens, "css")), encoding="utf-8")
        for dark in (False, True):
            for name, report in style_census.measure(pages, dark=dark).items():
                with self.subTest(switch=name, dark_phone=dark):
                    self.assertEqual(set(report["ink"]), want["ink"])
                    fields = set(report["surfaces"]) - want["ground"]
                    self.assertEqual(set(report["surfaces"]) - fields, want["ground"])
                    self.assertIn("#ffffff", fields)            # the browser's own light field, and its dark one
                    self.assertEqual(len(fields), 2, fields)


class Document(Fixture):
    PROSE = "# Palay\n\nHand-written rules.\n"

    def test_document_keeps_the_prose_and_is_repeatable(self):
        once = document(self.tokens, self.PROSE)
        self.assertTrue(once.endswith(self.PROSE))
        self.assertEqual(document(self.tokens, once), once)
        self.assertRegex(once, r'(?m)^name: "?Palay"?$')

    def test_document_respects_a_hand_made_block(self):
        with self.assertRaises(TokenError):
            document(self.tokens, "---\nname: Mine\n---\n# Mine\n")

    def test_a_changed_token_changes_the_block_only(self):
        once = document(self.tokens, self.PROSE)
        other = document(load(saved(self.dir, changed("palette.leaf", color("#0A5C8A")), "blue.json")), once)
        self.assertNotIn("#0B6E4F", other)
        self.assertIn("#0A5C8A", other)
        self.assertEqual(re.sub(r"\A---\n.*?\n---\n", "", other, flags=re.S), re.sub(r"\A---\n.*?\n---\n", "", once, flags=re.S))

    def test_the_command_updates_the_file(self):
        path = self.dir / "DESIGN.md"
        self.assertEqual(self.run_tool("document", self.file, path).returncode, 2)      # nothing written yet
        path.write_text(self.PROSE, encoding="utf-8")
        self.assertEqual(self.run_tool("document", self.file, path).returncode, 0)
        self.assertIn("#0B6E4F", path.read_text(encoding="utf-8"))

    def test_a_document_in_another_encoding_is_named_and_kept(self):
        path, before = self.dir / "DESIGN16.md", self.PROSE.encode("utf-16")
        path.write_bytes(before)
        done = self.run_tool("document", self.file, path)
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertNotIn("Traceback", done.stderr)
        self.assertIn("DESIGN16.md is not UTF-8 text", done.stderr)
        self.assertEqual(path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
