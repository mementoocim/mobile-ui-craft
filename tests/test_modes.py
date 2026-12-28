"""Keep the guides complete, short and true to the tools. Python standard library only."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import check  # noqa: E402
import close_up  # noqa: E402
import color_balance  # noqa: E402
from design_tokens import contrast, export, from_oklch, load, problems, theme, to_oklch  # noqa: E402
import first_screen  # noqa: E402
from kit_check import LEAST, contract  # noqa: E402
import preview_sizes  # noqa: E402
import style_census  # noqa: E402
from test_close_up import pixels  # noqa: E402
from token_files import GOOD, saved  # noqa: E402

MODES = {"Premium Design": "the steps below", "UI Kit Builder": "references/ui-kit.md", "Design System": "references/design-system.md",
         "Redesign": "references/redesign.md", "Design Audit": "references/audit.md"}


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


class Notes(unittest.TestCase):
    """The layout note is a form to fill in, and first_screen.py holds the screen to the words quoted in it."""
    GUIDE = read("references/work-screens.md")
    NOTE = re.search(r"(?s)<!-- Layout note\n.*?\n-->", GUIDE).group()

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
        self.assertRegex(self.GUIDE, r"first_screen\.py` ends with an error while")
        self.assertIn("Change the screen, not the note", self.GUIDE)
        self.assertIn("Only the wording of a quotation may follow the screen", self.GUIDE)

    def test_only_a_moment_that_can_do_harm_needs_a_note(self):
        """Every warehouse trial wrote one, squeezed all it promised into the first view and came last."""
        section = self.GUIDE.split("## Promise what stays in view")[1].split("```")[0]
        self.assertRegex(section, r"Most work screens need no note\.[^\n]*dose[^\n]*does harm")

    def test_an_open_question_is_promised_with_its_answers(self):
        """A note that quoted only the total and one button got a screen that hid both answers behind an arrow."""
        self.assertRegex(self.NOTE, r"Next step: [^\n]*each answer to the open question")
        self.assertRegex(self.NOTE, r"Waiting: [^\n]*each case still open, its figures and its action or answers")


class Steps(unittest.TestCase):
    """The way from a request to a finished screen: see real apps, draw more than one answer, judge the picture."""
    STEPS = {int(number): text for number, text in re.findall(r"(?ms)^## (\d)\. (.*?)(?=^## |\Z)", read("SKILL.md"))}

    def test_the_steps_stand_in_order(self):
        titles = [text.split("\n")[0].lower() for _, text in sorted(self.STEPS.items())]
        order = [next(i for i, title in enumerate(titles) if word in title)
                 for word in ("moment", "real apps", "three directions", "build", "compare", "holds", "hand off")]
        self.assertEqual(order, list(range(7)))

    def test_directions_are_whole_screens_that_differ_in_more_than_paint(self):
        self.assertRegex(self.STEPS[3], r"(?s)three whole first screens.*what leads and how the space is divided.*moves and acts.*as a brand")
        self.assertIn("If one sentence could describe two of them, replace one", self.STEPS[3])

    def test_what_was_drawn_is_judged_beside_real_apps(self):
        """Directions and the finished screens hang between the chosen references, and the judge is the picture."""
        for step in (3, 5):
            with self.subTest(step=step):
                self.assertRegex(self.STEPS[step], r'screens\.py" beside refs [\d ]+--mine [^\n]*--capture')

    def test_someone_who_did_not_make_it_says_what_they_do_not_understand(self):
        """All eight judges faulted a mark that its designer had never questioned."""
        self.assertRegex(self.STEPS[5], r"(?s)second agent.*only who the person is and what they want to do")
        self.assertRegex(self.STEPS[5], r"what would you tap first")
        self.assertRegex(self.STEPS[5], r"do you not understand")
        self.assertRegex(self.STEPS[5], r"Change the thing or take it out")

    def test_finishing_does_not_cost_the_draft_its_force(self):
        """Of twelve finished screens blind judges found eleven more useful than the draft, and ten a weaker picture."""
        self.assertRegex(self.STEPS[5], r"beside refs [\d ]+(--mine \S+ ){3}--capture")
        self.assertIn("What did the draft have that the finished screen lost?", self.STEPS[5])
        self.assertIn("nothing comes into the first view unless something else leaves it", self.STEPS[5])

    def test_the_second_reader_sees_what_was_mended(self):
        """In nine of ten sessions it had named the very fault that judges later held against the design, and one of the ten asked it again.
        As the last sentence of a paragraph this was done by one session of three. So it is a part of its own, like the first look and the second."""
        self.assertRegex(self.STEPS[5], r"(?s)\n\*\*First .*\n\*\*Then .*Change the thing or take it out.*\n\*\*Last, back to that agent\.\*\* [^\n]*new picture[^\n]*still stand\? [^\n]*Then stop\.\n")
        self.assertRegex(self.STEPS[5], r"(?m)^3\. .*the rest of the app\?$")

    def test_a_mockup_uses_what_the_browser_has(self):
        """Judges read the code of twenty mockups. The faults named most were sheets and choices made by hand and one value typed into two screens."""
        for own in ("`<button>`", "`<input>`", "`<dialog>`"):
            self.assertIn(own, self.STEPS[4])
        self.assertIn("share their parts and their data", self.STEPS[4])

    def test_the_first_view_ends_on_purpose(self):
        """A tip control under the bar to pay, and a question whose answer the bar covered, cost two designs their looks."""
        self.assertRegex(read("references/craft.md"), r"The first view, down to a pinned bar[^.]*, ends on a whole part[^.]*never inside a control")

    def test_the_rounds_end(self):
        self.assertRegex(self.STEPS[5].split("\n")[0], r"twice")
        self.assertRegex(self.STEPS[5], r"Then stop")

    def test_the_check_is_the_last_word_on_faults_and_silent_on_looks(self):
        self.assertRegex(self.STEPS[6], r'check\.py" [^\n]*--tap [^\n]*--capture')
        self.assertIn("run it again after the last change", self.STEPS[6])
        self.assertIn("No check may redesign the screen", self.STEPS[6])

    def test_the_craft_page_gives_decisions_and_no_values_of_a_style(self):
        craft = read("references/craft.md")
        self.assertIn("references/craft.md", self.STEPS[3])
        self.assertNotRegex(craft, r"#[0-9A-Fa-f]{6}\b|\d+ percent (?:ground|accent)|cubic-bezier|box-shadow")
        self.assertRegex(craft, r"(?s)should not look related.*Signs of a generated screen")


class Bars(unittest.TestCase):
    """The clock row and the home bar of a mockup are copied from one file, not drawn anew each time."""
    FILE = read("assets/phone-bars.html")

    def page(self, phone, ink, ground):
        """A screen with one pair of bars, put together the way the file says."""
        style = re.search(r"(?s)<style>.*?</style>", self.FILE).group()
        pair = "".join(re.findall(r"(?m)^<svg.*$", self.FILE.split(f"<!-- {phone}.")[1].split("<!--")[0]))
        return (f'<!doctype html><!-- Layout note\nTogether:\n  Facts: "7:52", "Tonight" --><html lang="en"><meta name="viewport" content="width=device-width">'
                f"<title>Home</title>{style}<style>:root{{--bars:{ink}}}body{{margin:0;padding:64px 20px;background:{ground};color:{ink};"
                f"font:16px/1.5 sans-serif}}</style>{pair.replace('TIME', '7:52')}<h1>Tonight</h1><p>Two seats left</p></html>")

    def test_the_skill_sends_agents_to_the_file(self):
        self.assertIn("<skill>/assets/phone-bars.html", read("SKILL.md"))
        self.assertEqual(self.FILE.count(">TIME</text>"), 2)      # one clock for each phone, and no time that somebody could forget to change

    @unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
    def test_they_pass_the_check_and_keep_their_size_when_text_grows(self):
        for phone, ink, ground, clock in (("iPhone", "#000", "#fff", 17), ("Android", "#fff", "#10131a", 14)):
            with self.subTest(phone=phone), tempfile.TemporaryDirectory() as folder:
                page = Path(folder) / "home.html"
                page.write_text(self.page(phone, ink, ground), encoding="utf-8")
                said = ask([str(ROOT / "scripts/check.py"), str(page)])
                self.assertIn("No faults", said)
                self.assertNotIn("Worth a look", said)
                usual, _, large = first_screen.measure(first_screen.sheet(page.read_text(encoding="utf-8")))
                sizes = [{word: size for word, _, size in one["together"]} for one in (usual, large)]
                self.assertEqual([one["7:52"] for one in sizes], [clock, clock])
                self.assertGreater(sizes[1]["Tonight"], sizes[0]["Tonight"])

    @unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
    def test_a_list_fades_out_under_the_home_bar(self):
        """Four of six judges blamed a dish whose name the home bar struck through."""
        self.assertRegex(self.FILE.split("<style>")[0], r"set --edge to the color of the page")
        list_ = '<i style="position:absolute;left:0;top:0;width:60px;height:640px;background:#000"></i>'
        for phone in ("iPhone", "Android"):
            for edge, ink in (("", (0, 0, 0)), ("<style>:root{--edge:#fff}</style>", (255, 255, 255))):
                with self.subTest(phone=phone, edge=edge), tempfile.TemporaryDirectory() as folder:
                    page, shot = Path(folder) / "home.html", Path(folder) / "shot.png"
                    page.write_text(self.page(phone, "#000", "#fff") + edge + list_, encoding="utf-8")
                    ask([str(ROOT / "scripts/close_up.py"), str(shot), str(page), "--size", "320x640"])
                    x, y = close_up.places(1, (320, 640))[0]["large"]
                    rows = pixels(shot)
                    self.assertEqual((rows[y + 2 * 600][x + 60], rows[y + 2 * 636][x + 60]), ((0, 0, 0), ink))


class Guides(unittest.TestCase):
    def test_every_guide_stays_short(self):
        sizes = {p.name: len(p.read_bytes()) for p in (ROOT / "references").glob("*.md")}
        self.assertTrue(sizes)
        self.assertLessEqual(max(sizes.values()), 10000, sizes)

    def test_what_every_new_screen_reads_stays_short(self):
        """Version 2 made an agent read 60 to 83 KB before it drew. The rest opens only when a task needs it."""
        self.assertLess(sum(len((ROOT / name).read_bytes()) for name in ("SKILL.md", "references/craft.md")), 15000)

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
    """What the first screen's tool reports about the parts is asked for in the guide for work screens."""
    TABLE = read("references/work-screens.md").split("## Make the parts work")[-1].split("\n## ")[0]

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
        for guide in ("color.md", "ui-kit.md"):
            with self.subTest(guide=guide):
                self.assertRegex(read("references/" + guide), r"[Uu]navailable[^.\n]*words at 4\.5 to 1")

    def test_the_switch_for_light_and_dark_is_not_a_part_of_the_app(self):
        self.assertIn("beside the phone", read("references/color.md").split("## Mix the dark theme")[1].split("\n## ")[0])

    def test_only_screens_for_work_are_sent_to_the_parts(self):
        line = next(line for line in read("SKILL.md").splitlines() if "references/work-screens.md" in line)
        self.assertRegex(line, r"A tool people work in, such as stock, invoices")
        self.assertNotIn("Make the parts work", read("references/design.md"))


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
        step = read("references/ui-kit.md").split("## Check it")[1]
        self.assertRegex(step, r'scripts/check\.py" kit\.html [^\n]*--dark')
        self.assertIn("text at 1.5×", [view for view, *_ in check.views()])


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
        self.assertIn("share one layout", read("references/design-system.md"))


class DesignFile(unittest.TestCase):
    """DESIGN.md is all that a new session, in whatever tool, has of the ones before it."""
    HEADINGS = ["Decisions", "Overview", "Colors", "Typography", "Layout", "Elevation & Depth", "Shapes", "Motion & Micro-interaction",
                "Voice & Content Strategy", "Components", "Do's and Don'ts"]

    def test_what_the_user_decides_is_kept_in_the_same_turn(self):
        """“This is the one, I like it a lot” was neither kept nor answered with an offer to keep it."""
        self.assertRegex(read("SKILL.md").split("## 7. Hand off")[1],
                         r"approved, picked or ruled out[^\n]*\[`DESIGN\.md`\]\(references/design-file\.md\) before you answer")

    def test_the_headings_of_the_open_format_stand_in_its_order_behind_the_decisions(self):
        table = read("references/design-file.md").split("| Heading | Answers |")[1].split("\n\n")[0]
        self.assertEqual(re.findall(r"(?m)^\| ([^|-][^|]*) \|", table), self.HEADINGS)

    def test_only_a_theme_in_the_app_excuses_the_file_from_the_values(self):
        """Three files of three said that the values stay in the mockups. Three new sessions had to guess the colors."""
        values = read("references/design-file.md").split("## Values")[1]
        self.assertRegex(values, r"(?m)^- \*\*The app has a theme or a token file\.\*\*[^\n]*leave the values there")
        self.assertRegex(values, r"(?m)^- \*\*There are only mockups\.\*\*[^\n]*values on top of the page")

    def test_the_sample_values_can_be_read_in_light_and_dark(self):
        sample = re.findall(r"(?ms)^```yaml\n---\n(.*?)^---\n```", read("references/design-file.md"))[0]
        self.assertEqual(re.findall(r"(?m)^(\w+):", sample), ["version", "name", "colors", "typography", "rounded", "spacing", "motion"])
        roles = re.findall(r"(?m)^\| ((?:`\w+`(?:, )?)+) \|", read("references/design-system.md").split("## Roles")[1])
        known = {name for cell in roles for name in re.findall(r"\w+", cell)}
        for theme_name, inside in re.findall(r"(?m)^  (light|dark): \{(.+)\}$", sample):
            colors = dict(re.findall(r'(\w+): "(#[0-9A-F]{6})"', inside))
            with self.subTest(theme=theme_name):
                self.assertLessEqual({"ground", "ink", "inkSoft", "accent", "onAccent"}, set(colors))
                self.assertLessEqual(set(colors), known)
                for text, ground in (("ink", "ground"), ("inkSoft", "ground"), ("onAccent", "accent")):
                    self.assertGreaterEqual(contrast(colors[text], colors[ground]), 4.5, text)

    def test_a_size_is_written_the_way_other_tools_read_it(self):
        """The format's own checker refused `clamp(34px, 11.5vw, 46px)`, `50%` and `0` in two files of four."""
        values = read("references/design-file.md").split("## Values")[1]
        self.assertRegex(values, r"every size in `px`, `rem` or `em`, not as a percentage or a formula")
        for size in re.findall(r"(?:fontSize|letterSpacing|panel|edge|row): ([^,}]+)", values):
            self.assertRegex(size, r"^-?\d+(\.\d+)?(px|rem|em)$")


class Colors(unittest.TestCase):
    """How many colors and how loud is the direction's decision. The guide and the tools make them readable."""

    def test_the_color_guide_is_reached_from_where_colors_are_chosen(self):
        for guide in ("craft.md", "identity.md", "design-system.md"):
            with self.subTest(guide=guide):
                self.assertIn("(color.md", read("references/" + guide))

    def test_no_guide_orders_one_kind_of_palette(self):
        """The rule of a white ground with one accent made every product look like the last one."""
        loud = next(line for line in read("references/craft.md").splitlines() if line.startswith("- **How loud.**"))
        self.assertRegex(loud, r"Quiet ground with one accent is one answer. So are .*dark room.*field of color.*several colors")
        self.assertIn("decided by the [direction](craft.md#choose-the-art-direction)", read("references/color.md"))
        self.assertNotRegex(read("SKILL.md") + read("references/craft.md") + read("references/color.md"), r"60 percent|about 60|60-30-10|up to 25")

    def test_the_tool_compares_and_gives_no_order(self):
        loud = [color_balance.Area("#1F7A43", 48), color_balance.Area("#FC7C4C", 22), color_balance.Area("#1D4ED8", 9), color_balance.Area("#C4DAC0", 21)]
        said = "\n".join(color_balance.describe("home", loud))
        self.assertIn("Strong color covers 79%", said)
        self.assertIn("40 screens of widely used apps", said)
        self.assertNotRegex(said, r"[Kk]eep it|under \d+%: |should|must")

    def test_a_fact_does_not_look_like_a_button(self):
        self.assertRegex(read("references/color.md"), r"solid and the size of a button can be tapped")

    def test_the_letters_of_a_sign_depend_on_the_sign(self):
        """One row for every kind of sign gave the same family to half the apps."""
        rows = re.findall(r"(?m)^\| ([^|]+) \| ([^|]+) \|$", read("references/fonts.md").split("## Candidates")[1].split("\n## ")[0])
        signs = {families: how for how, families in rows if "sign" in how}
        self.assertGreaterEqual(len(signs), 3, signs)
        self.assertEqual([how for families, how in signs.items() if "Overpass" in families], ["On road signs"])

    def test_the_check_names_the_contrast_that_words_and_edges_need(self):
        step = read("references/color.md").split("## Check it")[1]
        self.assertRegex(step, r"4\.5 to 1.*3 to 1")
        self.assertIn('design_tokens.py" check', step)

    def test_the_lightness_named_for_an_edge_and_for_the_dark_accent_is_enough(self):
        guide = read("references/color.md")
        light, dark = [[int(n) for n in re.findall(r"\d+", cell)] for cell in re.search(r"(?m)^\| `control`[^|]*\|([^|]*)\|([^|]*)\|", guide).groups()]
        gray = lambda step, hue=30: from_oklch(step / 100, 0.005, hue)
        for steps, grounds in ((light, (97, 99, 100)), (dark, (15, 18, 22, 24))):
            for step, ground in ((s, g) for s in steps for g in grounds):
                with self.subTest(edge=step, ground=ground):
                    self.assertGreaterEqual(contrast(gray(step), gray(ground)), 3)
        least = int(re.search(r"at lightness (\d+) or more", guide.split("## Mix the dark theme")[1])[1])
        for accent in ("#1368E9", "#008148", "#007979", "#DB1A2B", "#FB6C2B", "#FCCF28", "#7038E5", "#DB0F75"):
            l, chroma, hue = to_oklch(accent)
            shown = from_oklch(max(l, least / 100), 0.9 * chroma, hue)
            for ground in (15, 18, 22, 24):
                with self.subTest(accent=accent, ground=ground):
                    self.assertGreaterEqual(contrast(shown, gray(ground, hue)), 4.5)

    def test_the_sample_tokens_have_a_ground_and_an_accent_that_differ(self):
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
                self.assertRegex(read("SKILL.md"), rf"\*\*{mode}\*\*[^\n]*{re.escape(guide)}")

    def test_the_order_of_authority_is_in_the_skill(self):
        self.assertRegex(read("SKILL.md"), r"what the user said, the app's own brand, `DESIGN\.md`, theme and components, the platform's conventions, then your judgment")
        self.assertRegex(read("SKILL.md"), r"Working functions, exact data and readable text are never traded for looks")

    def test_a_fix_does_not_look_for_real_apps_or_new_directions(self):
        self.assertRegex(read("SKILL.md"), r"A fix or one more screen starts at step 4 and follows the screens around it")

    def test_a_score_is_given_only_when_the_user_asks(self):
        self.assertRegex(read("references/audit.md"), r"When the user asks for a score, give one from 0 to 10 for use and one for looks")

    def test_what_stops_a_release_is_named_whatever_the_rest_looks_like(self):
        self.assertRegex(read("references/audit.md"), r"These stop a release[^\n]*cannot be finished[^\n]*cut, split or covered[^\n]*fails contrast[^\n]*lost a function, a record or an approval step")


class Redesigns(unittest.TestCase):
    def test_before_comes_before_the_first_edit(self):
        steps = re.findall(r"(?m)^## (.+)$", read("references/redesign.md"))
        order = [next(i for i, step in enumerate(steps) if word in step.lower()) for word in ("before", "stay", "build", "after")]
        self.assertEqual(order, sorted(order))


if __name__ == "__main__":
    unittest.main()
