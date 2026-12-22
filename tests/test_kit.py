"""Run from the skill directory with: python -m unittest tests.test_kit"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from kit_check import contract, gaps, shown  # noqa: E402
from token_files import GOOD  # noqa: E402

COMPONENTS = """# Components

Layers, from small to large. This part is prose and names no component.

## How the layers work

Each layer uses only the ones before it.

## Button

Starts one action.

- **Kind:** action
- **States:** default, pressed, focus, disabled, loading (the label stays, a line runs under it).

## Amount field

Kind: field
States: `default`, `focus`, `filled`, `disabled`

```text
## Not a component
Kind: control
```

## Record row

Kind: display
States: default, new
"""

SHEET = """<!doctype html><meta charset=utf-8><title>Kit</title>
<section data-theme=light>
  <p>An unclosed paragraph <img alt="">
  <button data-part="Button">Save</button>
  <button data-part="Button" data-state="pressed">Save</button>
  <button data-part="Button" data-state="focus">Save</button>
  <button data-part="Button" data-state="loading">Save</button>
  <input data-part="amount-field" data-state="default"><input data-part="amount-field" data-state="focus">
  <input data-part="amount-field" data-state="filled"><input data-part="amount-field" data-state="disabled" />
  <div data-part="Record row"><span data-part="Badge">New</span></div>
  <div data-part="Record row" data-state="new"></div>
</section>
<section data-theme=dark>
  <input data-part="Amount field" data-state="default"><input data-part="Amount field" data-state="focus">
  <input data-part="Amount field" data-state="filled"><input data-part="Amount field" data-state="disabled">
  <!-- <button data-part="Button">Only a comment</button> -->
</section>
<div data-part="Record row" data-state="pressed"></div>
"""

FULL = "## Button\n\nKind: control\nStates: default, pressed, focus, disabled\n"
FULL_SHEET = "".join(f'<div data-theme="{theme}">' + "".join(
    f'<button data-part="Button" data-state="{state}">Go</button>' for state in ("default", "pressed", "focus", "disabled"))
    + "</div>" for theme in ("light", "dark"))


class KitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.tmp.name)
        cls.found = gaps(contract(COMPONENTS), shown(SHEET))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_tool(self, components, sheet, *more):
        for name, content in (("COMPONENTS.md", components), ("kit.html", sheet)):
            (self.dir / name).write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return subprocess.run([sys.executable, str(ROOT / "scripts/kit_check.py"), "COMPONENTS.md", "kit.html", *more],
                              cwd=self.dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")

    def test_missing_state(self):
        self.assertIn("Button: disabled is not on the sheet in light", self.found)

    def test_missing_theme(self):
        self.assertIn("Button is not on the sheet in dark", self.found)

    def test_kind_sets_the_least(self):
        self.assertIn("Amount field: a field also needs error", self.found)

    def test_unlisted_part(self):
        self.assertIn("Badge is on the sheet but not in COMPONENTS.md", self.found)

    def test_unlisted_state(self):
        self.assertIn("Record row: pressed is on the sheet but not in its States line", self.found)

    def test_only_real_gaps_are_listed(self):
        # The nearest theme, input tags that never close, prose, code blocks and comments are all read right.
        self.assertEqual(len(self.found), 6, self.found)
        self.assertIn("Record row is not on the sheet in dark", self.found)

    def test_complete_kit(self):
        self.assertEqual(gaps(contract(FULL), shown(FULL_SHEET)), [])
        done = self.run_tool(FULL, FULL_SHEET)
        self.assertEqual((done.returncode, done.stderr), (0, ""))

    def test_dark_is_expected_when_the_tokens_have_it(self):
        light = FULL_SHEET.split("</div>")[0] + "</div>"
        self.assertEqual(self.run_tool(FULL, light).returncode, 0)
        (self.dir / "tokens.json").write_text(json.dumps(GOOD), encoding="utf-8")
        done = self.run_tool(FULL, light, "--tokens", "tokens.json")
        self.assertEqual(done.returncode, 1)
        self.assertIn("Button is not on the sheet in dark", done.stdout)

    def test_a_contract_that_cannot_be_used_is_named(self):
        self.assertIn("Chip: badge is not a kind. Use action, container, control, display or field",
                      gaps(contract("## Chip\nKind: badge\nStates: default\n"), shown('<i data-part="Chip"></i>')))
        self.assertIn("Chip needs a Kind line and a States line",
                      gaps(contract("## Chip\nSmall label.\n"), shown('<i data-part="Chip"></i>')))
        self.assertEqual(self.run_tool("# Components\n\nNothing yet.\n", FULL_SHEET).returncode, 2)

    def test_a_file_in_another_encoding_gets_one_plain_line(self):
        # Windows editors and PowerShell can save UTF-16.
        for name, files in (("COMPONENTS.md", (FULL.encode("utf-16"), FULL_SHEET)), ("kit.html", (FULL, FULL_SHEET.encode("utf-16")))):
            done = self.run_tool(*files)
            self.assertEqual(done.returncode, 2, done.stderr)
            self.assertNotIn("Traceback", done.stderr)
            self.assertIn(f"{name} is not UTF-8 text", done.stderr)

    def test_a_sheet_without_marks_is_not_called_complete(self):
        # A sheet that a script draws has no marks in its markup.
        done = self.run_tool(FULL, "<div id=root></div><script>draw()</script>")
        self.assertEqual(done.returncode, 3)
        self.assertIn("NOT CHECKED", done.stdout)


if __name__ == "__main__":
    unittest.main()
