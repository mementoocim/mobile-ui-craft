"""Keep the version 2 guides complete and short. Python standard library only."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import color_balance  # noqa: E402
from design_tokens import contrast, export, from_oklch, load, problems, ramp, theme, to_oklch  # noqa: E402
import first_screen  # noqa: E402
from kit_check import LEAST, contract  # noqa: E402
import preview_sizes  # noqa: E402
from scorecard import CRITERIA  # noqa: E402
import style_census  # noqa: E402
from token_files import GOOD, saved  # noqa: E402

LINES = ("World", "Masses", "First read", "Type", "Color", "Shape and depth", "Signature")
# The guides that were there before version 2. Every other guide keeps to the size limit.
EARLIER = {"design.md", "exploration.md", "fonts.md", "platforms.md", "verify.md"}
MODES = {"Premium Design": "look.md", "UI Kit Builder": "ui-kit.md", "Design System": "design-system.md",
         "Redesign": "redesign.md", "Design Audit": "scoring.md"}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class Notes(unittest.TestCase):
    """The layout note is a form to fill in, and first_screen.py holds the screen to the words quoted in it."""
    NOTE = re.search(r"(?s)<!-- Layout note\n.*?\n-->", read("SKILL.md")).group()

    def test_every_kind_of_need_has_its_own_line(self):
        self.assertEqual(re.findall(r"(?m)^ *([A-Z][a-z ]+): ", self.NOTE),
                         ["Moment", "Together", "Facts", "Next step", "May come first", "Waiting", "Way out", "Shape", "Pressure"])

    @unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
    def test_the_tool_reads_every_line_that_asks_for_words(self):
        words = ["Total ₱1,406.00", "Take payment", "Add an item", "46 of 52", "Undo"]
        note = re.sub("…", lambda _, left=iter(words): next(left), self.NOTE)
        page = f'<!doctype html>\n{note}\n<meta name=viewport content="width=device-width">' + "".join(f"<p>{one}</p>" for one in words)
        found = first_screen.measure(first_screen.sheet(page))[0]["together"]
        self.assertEqual([(one, state) for one, state, _ in found], [(one, "in view") for one in words])

    def test_the_screen_gives_way_and_not_the_note(self):
        step = read("SKILL.md").split("## 5.")[1].split("## 6.")[0]
        self.assertRegex(step, r"first_screen\.py` ends with an error while")
        self.assertIn("Change the screen, not the note", step)
        self.assertIn("Only the wording of a quotation may follow the screen", step)

    def test_an_open_question_is_promised_with_its_answers(self):
        """A note that quoted only the total and one button got a screen that hid both answers behind an arrow."""
        self.assertRegex(self.NOTE, r"Next step: [^\n]*each answer to the open question")
        self.assertRegex(self.NOTE, r"Waiting: [^\n]*each case still open, its figures and its action or answers")


class Look(unittest.TestCase):
    def test_look_note_has_seven_lines(self):
        note = re.search(r"```html\n<!-- Look note\n(.*?)\n-->\n```", read("references/look.md"), re.S)
        self.assertEqual(re.findall(r"(?m)^([A-Z][\w ]+): ", note.group(1)), list(LINES))
        self.assertRegex(note.group(1), r"Shape and depth: [^\n]*corner of the button, the field and the card in px, each with the edge in the World it copies")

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

    def test_the_tools_that_read_one_page_are_offered_for_html_only(self):
        """They answer an app's build with NOT CHECKED, so a guide that sends one there leaves the app uncounted."""
        for path in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")]:
            prose = re.sub(r"(?ms)^ *```.*?^ *```", "", path.read_text(encoding="utf-8"))
            for sentence in re.split(r"(?<=[.:?!])\s+", prose):
                if re.search(r"(style_census|first_screen)\.py", sentence):
                    with self.subTest(guide=path.name, sentence=sentence):
                        self.assertIn("HTML", sentence)
                        self.assertNotIn("build", sentence)

    def test_flutter_is_not_sent_to_the_web_capture(self):
        """Its web build is one canvas, so nothing in it can be tapped or measured from outside."""
        lines = (ROOT / "references/redesign.md").read_text(encoding="utf-8").splitlines()
        web, native = [next(line for line in lines if line.startswith(start)) for start in ("- **An app with a web build", "- **Native")]
        self.assertNotIn("Flutter", web)
        self.assertIn("Flutter", native)
        self.assertNotIn("Expo, Flutter", ask([str(ROOT / "scripts/capture_app.py"), "--help"]))

    def test_every_option_a_guide_shows_is_real(self):
        helps, shown = {}, 0
        for path in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")]:
            code = "\n".join(re.findall(r"(?ms)^ *```sh\n(.*?)^ *```", path.read_text(encoding="utf-8")))
            for name, rest in re.findall(r"scripts/([\w.]+\.py)\"?([^\n]*)", code):
                step = re.match(r"\s+([a-z]+)(?=\s)", rest)
                script = [str(ROOT / "scripts" / name)]
                help_ = helps.setdefault(name, ask(script + ["--help"]))
                if step and re.search(rf"\{{[^}}]*\b{step[1]}\b", help_):
                    help_ = helps.setdefault((name, step[1]), ask(script + [step[1], "--help"]))
                for option in re.findall(r"(?<=\s)--[a-z-]+", rest):
                    shown += 1
                    with self.subTest(guide=path.name, script=name, option=option):
                        self.assertRegex(help_, rf"(?<![\w-]){option}(?![\w-])")
        self.assertGreater(shown, 10)


class Parts(unittest.TestCase):
    """What the first screen's tool reports about the parts is asked for in the design guide."""
    TABLE = read("references/design.md").split("## Make the parts work")[-1].split("\n## ")[0]

    def test_every_part_that_went_wrong_has_a_row(self):
        self.assertEqual(re.findall(r"(?m)^\| ([A-Z][\w ]+) \| ", self.TABLE)[1:],
                         ["Row", "Field in use", "Number to change", "One entry after another", "Value already filled in", "Result", "Total", "One open question", "Several open questions",
                          "Choice", "Main step that cannot be done yet", "Photo or scan to check against", "Bar or chart", "Person to call", "Page"])

    def test_marks_stand_on_one_line_and_a_page_opens_at_its_top(self):
        self.assertIn("on one vertical line at the edge", self.TABLE)
        self.assertIn("Opens at its top", self.TABLE)

    def test_what_can_be_changed_or_called_looks_like_it(self):
        self.assertRegex(self.TABLE, r"\| Number to change \| In a box[^|]*all boxes equally wide")
        self.assertRegex(self.TABLE, r"\| Value already filled in \| Plain text")
        self.assertRegex(self.TABLE, r"\| Person to call \| A button with a phone sign[^|]*Outlined while another step comes first")

    def test_the_keypad_waits_for_the_next_entry(self):
        self.assertRegex(self.TABLE, r"\| One entry after another \| The keypad or camera stays open after each save[^|]*in the place of the last[^|]*an undo")

    def test_answers_stand_open(self):
        self.assertRegex(self.TABLE, r"\| One open question \| Its answers are the buttons on the shelf, in the place of the main step[^|]*says what follows the tap")
        self.assertRegex(self.TABLE, r"On a screen made for the question[^|]*the largest text[^|]*why it is open[^|]*the one thing that settles it\. In a list[^|]*on the shelf")
        self.assertRegex(self.TABLE, r"\| Several open questions \| A heading counts them\. Each stands open under its own facts[^|]*says in full what it does")
        self.assertRegex(self.TABLE, r"\| Choice \| [^|]*the likeliest is filled, and everything beside it is outlined")

    def test_a_scan_shows_the_doubtful_part(self):
        self.assertRegex(self.TABLE, r"\| Photo or scan to check against \| Only the part in question, from edge to edge, in whole lines with their printed names\. What is in doubt stands at twice the size of the text beside it, on a small phone and with larger text too, in an open frame")

    def test_the_step_that_waits_can_still_be_read(self):
        """It says what is missing, so its words need the contrast of any other sentence."""
        for guide in ("color.md", "look.md", "ui-kit.md"):
            with self.subTest(guide=guide):
                self.assertRegex(read("references/" + guide), r"[Uu]navailable[^.\n]*words at 4\.5 to 1")

    def test_the_switch_for_light_and_dark_is_not_a_part_of_the_app(self):
        self.assertIn("beside the phone", read("references/color.md").split("## Mix the dark theme")[1].split("\n## ")[0])

    def test_the_review_goes_back_to_the_parts(self):
        self.assertIn("design.md#make-the-parts-work", read("references/verify.md"))


class Limits(unittest.TestCase):
    """A limit in a guide is the one its tool prints."""

    def test_pinned_parts(self):
        self.assertEqual(first_screen.PINNED, (33, 40, 40))
        self.assertRegex(read("references/design.md"), r"a third of the height.*two fifths")

    def test_values_outside_the_tokens(self):
        for guide in ("design-system.md", "ui-kit.md"):
            with self.subTest(guide=guide):
                self.assertIn(f"under {style_census.OUTSIDE} percent", read("references/" + guide))


def ask(command):
    return subprocess.run([sys.executable, *command], stdout=subprocess.PIPE, encoding="utf-8").stdout


class Kit(unittest.TestCase):
    def test_guide_and_tool_ask_for_the_same_states(self):
        rows = re.findall(r"(?m)^\| `(\w+)` \|.*\| ([^|]+) \|$", read("references/ui-kit.md"))
        self.assertEqual({kind: tuple(states.split(", ")) for kind, states in rows}, LEAST)

    def test_the_contract_in_the_guide_can_be_read_by_the_tool(self):
        blocks = re.findall(r"(?ms)^```markdown\n(.*?)^```", read("references/ui-kit.md"))
        parts = contract(blocks[0])
        self.assertTrue(parts)
        for name, part in parts.items():
            with self.subTest(component=name):
                self.assertIn(part["kind"], LEAST)
                self.assertTrue(set(LEAST[part["kind"]]) <= set(part["states"]))

    @unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
    def test_the_dark_example_is_dark_with_the_exported_colors(self):
        example = re.findall(r"(?ms)^```html\n(.*?)^```", read("references/ui-kit.md"))[0]
        with tempfile.TemporaryDirectory() as folder:
            tokens, page = load(saved(Path(folder), GOOD)), Path(folder) / "kit.html"
            page.write_text(f"<!doctype html><style>{export(tokens, 'css')}</style>{example}<p data-theme=dark>Saved</p>", encoding="utf-8")
            report = style_census.measure([page])["kit"]
        self.assertIn(tokens["color.dark.ground"].value.lower(), report["surfaces"])
        self.assertIn(tokens["color.dark.ink"].value.lower(), report["ink"])

    def test_the_sheet_is_checked_with_larger_text(self):
        check = read("references/ui-kit.md").split("## Check it")[1]
        self.assertRegex(check, r'preview_sizes\.py" kit\.html [^\n]*--text-scale 1\.5[^\n]*--audit')


class System(unittest.TestCase):
    def test_the_first_question_is_whether_the_app_has_a_source(self):
        first = re.findall(r"(?m)^## (.+)$", read("references/design-system.md"))[0]
        self.assertIn("already", first)

    def test_the_sample_tokens_only_lack_roles(self):
        sample = re.findall(r"(?ms)^```json\n(.*?)^```", read("references/design-system.md"))[0]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tokens.json"
            path.write_text(sample, encoding="utf-8")
            found = problems(load(path))
        self.assertTrue(found)
        self.assertEqual([line for line in found if not line.endswith("is missing")], [])

    def test_every_trait_has_a_limit(self):
        traits = re.search(r"(?m)^Traits: (.+)$", read("references/identity.md"))[1]
        self.assertEqual(traits.count(", not "), 3)

    def test_the_new_guides_are_reached_from_the_ones_before(self):
        self.assertIn("design-system.md", read("references/platforms.md"))
        self.assertIn("share one layout", read("references/exploration.md"))


class Colors(unittest.TestCase):
    """White, near white or near black carries a screen, and one strong color says where to look."""

    def test_the_color_guide_is_reached_from_where_colors_are_chosen(self):
        steps = read("SKILL.md").split("\n## ")
        self.assertIn("references/color.md", next(step for step in steps if step.startswith("3.")))
        self.assertIn("color_balance.py", next(step for step in steps if step.startswith("6.")))
        for guide in ("look.md", "identity.md", "design-system.md"):
            with self.subTest(guide=guide):
                self.assertIn("(color.md", read("references/" + guide))

    def test_a_fact_does_not_look_like_a_button(self):
        for guide in ("look.md", "color.md"):
            with self.subTest(guide=guide):
                self.assertRegex(read("references/" + guide), r"solid and (button-sized|the size of a button) can be tapped")

    def test_every_starting_accent_is_strong_and_carries_readable_words(self):
        found = 0
        for row in re.findall(r"(?m)^\| .*`#[0-9A-F]{6}`.*\|$", read("references/color.md").split("## Choose the accent")[1].split("\n## ")[0]):
            for accent in re.findall(r"#[0-9A-F]{6}", row):
                words = "#FFFFFF" if row.endswith("| White |") else ramp(accent)["17"]
                with self.subTest(accent=accent, row=row):
                    self.assertEqual(color_balance.Area(accent, 1).kind, "strong")
                    self.assertGreaterEqual(contrast(accent, words), 4.5)
                found += 1
        self.assertGreater(found, 5)

    def test_a_lamp_or_a_metal_gives_no_accent(self):
        """Torches, bulbs and brass made yellow the accent of apps where nothing is yellow."""
        accent = read("references/color.md").split("## Choose the accent")[1].split("\n## ")[0]
        self.assertRegex(accent, r"color in daylight: lamps, metal and wood do not give one")
        self.assertRegex(accent, r"yellow because the thing is yellow")
        self.assertNotRegex(re.search(r"(?m)^\| Yellow \|([^|]*)\|", accent)[1], r"tools|signs")

    def test_the_letters_of_a_sign_depend_on_the_sign(self):
        """One row for every kind of sign gave the same family to half the apps."""
        rows = re.findall(r"(?m)^\| ([^|]+) \| ([^|]+) \|$", read("references/fonts.md").split("## Candidates")[1].split("\n## ")[0])
        signs = {families: how for how, families in rows if "sign" in how}
        self.assertGreaterEqual(len(signs), 3, signs)
        self.assertEqual([how for families, how in signs.items() if "Overpass" in families], ["On road signs"])

    def test_guide_and_tool_name_the_same_limits(self):
        shares = read("references/color.md").split("## The shares")[1].split("\n## ")[0]
        self.assertIn(f"up to {color_balance.STRONG_MOST}", shares)
        self.assertIn(f"under {color_balance.SOFT_MOST} percent", shares)

    def test_the_check_names_the_contrast_that_words_and_edges_need(self):
        check = read("references/color.md").split("## Check it")[1]
        self.assertRegex(check, r"4\.5 to 1.*3 to 1")
        self.assertIn('design_tokens.py" check', check)

    def test_the_lightness_named_for_an_edge_and_for_the_dark_accent_is_enough(self):
        guide = read("references/color.md")
        light, dark = [[int(n) for n in re.findall(r"\d+", cell)] for cell in re.search(r"(?m)^\| `control`[^|]*\|([^|]*)\|([^|]*)\|", guide).groups()]
        gray = lambda step, hue=30: from_oklch(step / 100, 0.005, hue)
        for steps, grounds in ((light, (97, 99, 100)), (dark, (15, 18, 22, 24))):
            for step, ground in ((s, g) for s in steps for g in grounds):
                with self.subTest(edge=step, ground=ground):
                    self.assertGreaterEqual(contrast(gray(step), gray(ground)), 3)
        least = int(re.search(r"at lightness (\d+) or more", guide.split("## Mix the dark theme")[1])[1])
        for accent in sorted(set(re.findall(r"`(#[0-9A-F]{6})`", guide.split("## Choose the accent")[1].split("\n## ")[0]))):
            l, chroma, hue = to_oklch(accent)
            shown = from_oklch(max(l, least / 100), 0.9 * chroma, hue)
            for ground in (15, 18, 22, 24):
                with self.subTest(accent=accent, ground=ground):
                    self.assertGreaterEqual(contrast(shown, gray(ground, hue)), 4.5)

    def test_the_samples_stand_on_a_neutral_ground(self):
        note = re.search(r"```text\n(World: .*?)\n```", read("references/look.md"), re.S)[1]
        self.assertRegex(note, r"(?m)^Masses: (white|near white|near black) ground")
        sample = re.findall(r"(?ms)^```json\n(.*?)^```", read("references/design-system.md"))[0]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tokens.json"
            path.write_text(sample, encoding="utf-8")
            tokens = load(path)
        for name in ("light", "dark"):
            with self.subTest(theme=name):
                self.assertEqual(color_balance.Area(theme(tokens, name)["ground"], 60).kind, "neutral")
                self.assertEqual(color_balance.Area(theme(tokens, name)["accent"], 10).kind, "strong")


class Modes(unittest.TestCase):
    def test_five_modes_lead_to_their_guides(self):
        for mode, guide in MODES.items():
            with self.subTest(mode=mode):
                self.assertRegex(read("SKILL.md"), rf"\*\*{mode}\*\*[^\n]*{guide}")

    def test_the_order_of_authority_is_in_the_skill(self):
        self.assertRegex(read("SKILL.md"), r"(?s)the user asked for.*own brand.*conventions.*layout note.*look guide.*outside")

    def test_real_apps_are_opened_for_new_work_only(self):
        line = next(line for line in read("SKILL.md").splitlines() if "references/research.md" in line)
        self.assertRegex(line, r"new app.*new flow.*Premium Design.*Redesign")

    def test_scores_are_given_only_where_they_belong(self):
        text = read("references/verify.md")
        self.assertNotIn("skip quality scores", text)
        self.assertRegex(text, r"Score only in Premium Design, Redesign, Design Audit or on request")


class Scores(unittest.TestCase):
    def test_guide_and_tool_use_the_same_criteria(self):
        rows = re.findall(r"(?m)^\| `(\w+)` \|", read("references/scoring.md"))
        self.assertEqual(rows, [name for group in CRITERIA.values() for name in group])

    def test_every_verdict_is_explained(self):
        for verdict in ("Not ready", "Works", "Strong", "Premium"):
            with self.subTest(verdict=verdict):
                self.assertRegex(read("references/scoring.md"), rf"(?m)^\| {verdict} \|")


class Redesigns(unittest.TestCase):
    def test_before_comes_before_the_first_edit(self):
        steps = re.findall(r"(?m)^## (.+)$", read("references/redesign.md"))
        order = [next(i for i, step in enumerate(steps) if word in step.lower()) for word in ("before", "stay", "build", "after")]
        self.assertEqual(order, sorted(order))


if __name__ == "__main__":
    unittest.main()
