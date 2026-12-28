"""Run from the skill directory with: python -m unittest tests.test_console"""
# When an agent runs Python on Windows, the output is a pipe in an old code page. It has no ₱, no → and no kana.
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import check_library  # noqa: E402
import find_references  # noqa: E402
import preview_sizes  # noqa: E402
from token_files import GOOD  # noqa: E402

BROWSER = unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
PAGE = """<!doctype html><meta name="viewport" content="width=device-width"><style>body{margin:0;font:16px sans-serif}
@media(max-width:360px){p.more{display:none}}</style><h1>Bayad</h1><p>Ngayon ₱5,134.00</p><p class="more">Kahapon ₱918.50</p>"""


class OldCodePage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def save(self, name, content):
        path = self.dir / name
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
        return path

    def said(self, script, *arguments):
        env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
        done = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, arguments)], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertNotIn(b"Traceback", done.stderr, done.stderr.decode("utf-8", "replace")[-300:])
        return done.stdout.decode("utf-8")

    def said_inside(self, module, *arguments):
        """The same for a tool that asks the web, with the answers put in by hand."""
        raw = io.BytesIO()
        with mock.patch.object(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252")), \
                mock.patch.object(sys, "argv", ["tool", *map(str, arguments)]):
            module.main()
            sys.stdout.flush()
            return raw.getvalue().decode("utf-8")

    @BROWSER
    def test_the_first_screen_with_a_peso_amount(self):
        self.assertIn("Kahapon ₱918.50", self.said("first_screen.py", self.save("home.html", PAGE)))

    @BROWSER
    def test_the_census_names_a_typeface(self):
        page = self.save("home.html", PAGE.replace("16px sans-serif", "16px 'ヒラギノ角ゴ', sans-serif"))
        self.assertIn("ヒラギノ角ゴ", self.said("style_census.py", page))

    @BROWSER
    def test_the_audit_of_a_page_quotes_its_words(self):
        page = self.save("home.html", PAGE.replace("<p>Ngayon", '<p style="color:#ddd">Ngayon'))
        self.assertIn("₱5,134.00", self.said("preview_sizes.py", page, self.dir / "sheet.html", "--sizes", "390x844", "--audit"))

    @BROWSER
    def test_the_audit_of_an_app_quotes_its_words(self):
        build = self.dir / "dist"
        build.mkdir()
        (build / "index.html").write_text(PAGE.replace("<p>Ngayon", '<p style="color:#ddd">Ngayon'), encoding="utf-8")
        self.assertIn("₱5,134.00", self.said("capture_app.py", build, "/", self.dir / "home.png", "--audit"))

    def test_two_cards_compared(self):
        cards = []
        for name in ("a.json", "b.json"):
            self.said("scorecard.py", "new", self.dir / name, "--screen", "Bayad", "--judge", "fresh")
            card = json.loads((self.dir / name).read_text(encoding="utf-8"))
            card["pictures"] = ["home.png"]
            for score in card["scores"].values():
                score.update(score=3, see="₱5,134.00 leads", where="top", fix="none", beside="")
            cards.append(self.save(name, card))
        self.assertIn("→", self.said("scorecard.py", "compare", *cards))

    def test_a_part_named_in_any_alphabet(self):
        contract = self.save("COMPONENTS.md", "# Kit\n\n## Halaga sa ₱\nKind: display\nStates: default, zero\n")
        sheet = self.save("kit.html", '<b data-part="Halaga sa ₱" data-state="default">₱1</b>')
        self.assertIn("Halaga sa ₱: zero is not on the sheet", self.said("kit_check.py", contract, sheet))

    def test_a_theme_file_with_a_japanese_typeface(self):
        tokens = json.loads(json.dumps(GOOD))
        tokens["type"]["kana"] = {"$type": "fontFamily", "$value": "ヒラギノ角ゴ"}
        self.assertIn("ヒラギノ角ゴ", self.said("design_tokens.py", "export", self.save("tokens.json", tokens), "--to", "css"))

    def test_a_folder_named_in_any_alphabet(self):
        page = self.save("home.html", PAGE)
        self.assertIn("₱.html", self.said("before_after.py", self.dir / "₱.html", "--pair", "Bayad", page, page))

    def test_names_from_a_store_and_a_registry(self):
        item = {"title": "在庫 ₱", "note": "4.8", "page": "https://example.com"}
        with mock.patch.object(find_references, "gather", lambda *_: ([], [])), \
                mock.patch.object(find_references, "search", lambda *_: ([], [f"{item['title']}: skipped"])):
            self.assertIn("在庫 ₱", self.said_inside(find_references, self.dir / "sheet.html", "--search", "stock"))
        with mock.patch.object(check_library, "report", lambda *_: ("在庫 → MIT", 0)):
            self.assertIn("在庫 → MIT", self.said_inside(check_library, "npm", "stock"))


if __name__ == "__main__":
    unittest.main()
