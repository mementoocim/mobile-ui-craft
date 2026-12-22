"""Keep the version 2 guides complete and short. Python standard library only."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LINES = ("World", "Masses", "First read", "Type", "Color", "Shape and depth", "Signature")
# The guides that were there before version 2. Every other guide keeps to the size limit.
EARLIER = {"design.md", "exploration.md", "fonts.md", "platforms.md", "sources.md", "verify.md"}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class Look(unittest.TestCase):
    def test_look_note_has_seven_lines(self):
        note = re.search(r"```html\n<!-- Look note\n(.*?)\n-->\n```", read("references/look.md"), re.S)
        self.assertEqual(re.findall(r"(?m)^([A-Z][\w ]+): ", note.group(1)), list(LINES))

    def test_worked_example_fills_every_line(self):
        example = re.search(r"```text\n(World: .*?)\n```", read("references/look.md"), re.S)
        self.assertEqual(re.findall(r"(?m)^([A-Z][\w ]+): ", example.group(1)), list(LINES))

    def test_the_look_is_settled_before_the_build_and_finished_after_the_renders(self):
        steps = re.findall(r"(?m)^## \d\. (.+)$", read("SKILL.md"))
        order = [next(i for i, step in enumerate(steps) if word in step.lower())
                 for word in ("structure", "look before", "build", "pressure", "finish", "hand off")]
        self.assertEqual(order, sorted(order))
        self.assertIn("references/look.md#finish", read("SKILL.md"))

    def test_every_concept_gets_its_own_look(self):
        self.assertIn("look.md", read("references/exploration.md"))


class Guides(unittest.TestCase):
    def test_new_guides_stay_short(self):
        sizes = {p.name: len(p.read_bytes()) for p in (ROOT / "references").glob("*.md") if p.name not in EARLIER}
        self.assertTrue(sizes)
        self.assertLessEqual(max(sizes.values()), 10000, sizes)

    def test_agents_are_not_sent_to_benchmarks(self):
        files = [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md"), *(ROOT / "scripts").iterdir()]
        core = "\n".join(p.read_text(encoding="utf-8") for p in files if p.is_file())
        self.assertNotIn("benchmarks/", core)

    def test_every_script_a_guide_names_exists(self):
        for path in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")]:
            for name in set(re.findall(r"scripts/([\w.]+\.(?:py|js))", path.read_text(encoding="utf-8"))):
                with self.subTest(guide=path.name, script=name):
                    self.assertTrue((ROOT / "scripts" / name).is_file())


if __name__ == "__main__":
    unittest.main()
