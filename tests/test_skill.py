"""Keep the skill loadable by Codex and Claude Code. Python standard library only."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOCS = [ROOT / "SKILL.md", ROOT / "README.md", *sorted((ROOT / "references").glob("*.md"))]
LINK = re.compile(r"\]\(([^)\s]+)\)|<img[^>]+src=\"([^\"]+)\"")


def slugs(path):
    found = set()
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    for title in re.findall(r"(?m)^#{1,6}\s+(.+?)\s*$", text):
        found.add(re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-"))
    return found


class Skill(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "SKILL.md").read_text(encoding="utf-8")

    def test_frontmatter_fits_both_tools(self):
        head = re.match(r"---\n(.*?)\n---\n", self.text, re.S).group(1)
        fields = dict(line.split(": ", 1) for line in head.splitlines())
        self.assertEqual(set(fields), {"name", "description"})
        self.assertRegex(fields["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(fields["description"]), 1024)
        # An unquoted YAML value breaks on these.
        self.assertNotRegex(fields["description"], r": |\s#")
        self.assertTrue(fields["description"].startswith("Use when"))

    def test_skill_stays_short(self):
        self.assertLess(len(self.text.encode("utf-8")), 10000)
        self.assertLess(len(self.text.splitlines()), 500)

    def test_modes(self):
        self.assertIn("**Autopilot is the default.**", self.text)
        self.assertIn("**Design Exploration** activates on", self.text)

    def test_local_links_and_anchors_resolve(self):
        for doc in DOCS:
            for match in LINK.finditer(doc.read_text(encoding="utf-8")):
                link = match.group(1) or match.group(2)
                if re.match(r"[a-z]+:", link):
                    continue
                name, _, anchor = link.partition("#")
                target = (doc.parent / name).resolve() if name else doc
                with self.subTest(doc=doc.name, link=link):
                    self.assertTrue(target.exists())
                    if anchor:
                        self.assertIn(anchor, slugs(target))

    def test_agent_instructions_do_not_load_images(self):
        # A sample opened before drafting becomes the layout. Screenshots belong in the README.
        for doc in DOCS:
            if doc.name != "README.md":
                self.assertNotRegex(doc.read_text(encoding="utf-8"), r"\.(png|jpe?g|webp)\)")
        self.assertEqual([p for p in (ROOT / "references").iterdir() if p.suffix != ".md"], [])

    def test_every_reference_is_reachable(self):
        body = "".join(d.read_text(encoding="utf-8") for d in DOCS if d.name != "README.md")
        for path in (ROOT / "references").glob("*.md"):
            self.assertIn(path.name, body)

    def test_codex_metadata(self):
        meta = (ROOT / "agents/openai.yaml").read_text(encoding="utf-8")
        self.assertIn("$mobile-ui-craft", meta)
        short = re.search(r'short_description: "(.+)"', meta).group(1)
        self.assertTrue(25 <= len(short) <= 64)


if __name__ == "__main__":
    unittest.main()
