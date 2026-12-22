"""Run from the skill directory with: python -m unittest tests.test_scorecard"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from scorecard import CRITERIA, blank, compare, problems, verdict  # noqa: E402

NAMES = [name for group in CRITERIA.values() for name in group]


def filled(everything=3, judge="fresh", blockers=(), **scores):
    """A complete card. Every criterion gets the same score unless it is named."""
    card = blank("Checkout", judge)
    card["pictures"], card["blockers"] = ["checkout-390.png"], list(blockers)
    for name in NAMES:
        score = scores.get(name, everything)
        card["scores"][name] = {
            "score": score,
            "see": "The total is 64 px on a plain field" if score is not None else "",
            "where": "top third" if score is not None else "",
            "fix": "Set it at 64 px and quiet the row under it" if score is not None and score < 3 else "",
            "beside": "Citymapper's trip screen" if score == 4 else "",
        }
    return card


class CardTests(unittest.TestCase):
    def test_a_complete_card_has_no_problems(self):
        self.assertEqual(problems(filled()), [])
        self.assertEqual(len(NAMES), 12)

    def test_evidence_is_required(self):
        card = filled()
        card["scores"]["color"]["see"] = " "
        self.assertIn("color: say what is visible and where", problems(card))

    def test_low_score_needs_a_fix(self):
        card = filled(type=2)
        card["scores"]["type"]["fix"] = ""
        self.assertIn("type: a score under 3 needs a fix", problems(card))

    def test_four_needs_a_named_app(self):
        card = filled(identity=4)
        card["scores"]["identity"]["beside"] = ""
        self.assertIn("identity: a 4 needs the finished app it stands beside", problems(card))

    def test_half_points_and_missing_criteria_are_named(self):
        card = filled(color=2.5)
        del card["scores"]["task"]
        card["scores"]["wow"] = {"score": 4}
        found = problems(card)
        self.assertIn("color: a score is 0, 1, 2, 3 or 4, or null when it was not checked", found)
        self.assertIn("task: missing", found)
        self.assertIn("wow: not one of the twelve criteria", found)

    def test_a_card_without_pictures_is_not_evidence(self):
        card = filled()
        card["pictures"] = []
        self.assertEqual(problems(card), ["pictures: list the pictures that were looked at"])


class VerdictTests(unittest.TestCase):
    def test_each_verdict_has_its_own_floor(self):
        self.assertEqual(verdict(filled(2))[0], "Works")
        self.assertEqual(verdict(filled(3, states=2, system=2))[0], "Strong")
        self.assertEqual(verdict(filled(3))[0], "Strong")
        self.assertEqual(verdict(filled(3, identity=4, color=4)), ("Premium", []))

    def test_one_weak_part_decides(self):
        name, reasons = verdict(filled(4, type=1))
        self.assertEqual(name, "Not ready")
        self.assertIn("type is 1", reasons)

    def test_blocker_beats_perfect_scores(self):
        name, reasons = verdict(filled(4, blockers=["total cut at 320 px"]))
        self.assertEqual(name, "Not ready")
        self.assertIn("total cut at 320 px", reasons[0])

    def test_self_scored_is_never_premium(self):
        name, reasons = verdict(filled(4, judge="self"))
        self.assertEqual(name, "Strong")
        self.assertIn("scored by its maker", reasons)

    def test_unseen_part_caps_the_verdict(self):
        name, reasons = verdict(filled(4, states=None))
        self.assertEqual(name, "Works")
        self.assertIn("states was not checked", reasons)

    def test_two_fours_need_the_first_read_or_the_identity(self):
        name, reasons = verdict(filled(3, color=4, finish=4))
        self.assertEqual(name, "Strong")
        self.assertIn("neither first_read nor identity is 4", reasons)

    def test_the_reasons_say_what_holds_it_back(self):
        self.assertEqual(verdict(filled(3, color=2, finish=2, task=2)), ("Works", ["color is 2", "finish is 2"]))


class CompareTests(unittest.TestCase):
    def test_compare_shows_each_change(self):
        before, after = filled(3, color=2, states=None), filled(3, type=2)
        text = compare(before, after)
        self.assertRegex(text, r"Color\s+2\s+→\s+3\s+\+1")
        self.assertRegex(text, r"Type and numbers\s+3\s+→\s+2\s+-1")
        self.assertRegex(text, r"States\s+–\s+→\s+3")
        self.assertIn("Works → Works", text)

    def test_a_new_blocker_is_shown_first(self):
        text = compare(filled(2), filled(4, blockers=["the discount line is gone"]))
        self.assertLess(text.index("the discount line is gone"), text.index("First read"))
        self.assertIn("Works → Not ready", text)


class CommandTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def run_card(self, *arguments):
        return subprocess.run([sys.executable, str(ROOT / "scripts/scorecard.py"), *map(str, arguments)],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")

    def save(self, name, card):
        path = self.folder / name
        path.write_text(json.dumps(card), encoding="utf-8")
        return path

    def test_new_card_is_blank_and_never_replaces_one(self):
        path = self.folder / "card.json"
        self.assertEqual(self.run_card("new", path, "--screen", "Checkout", "--judge", "fresh").returncode, 0)
        card = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual((card["screen"], card["judge"], list(card["scores"])), ("Checkout", "fresh", NAMES))
        again = self.run_card("new", path, "--screen", "Cart", "--judge", "self")
        self.assertEqual(again.returncode, 2)
        self.assertIn("exists", again.stdout)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["screen"], "Checkout")

    def test_check_prints_the_table_and_the_verdict(self):
        done = self.run_card("check", self.save("card.json", filled(3, color=2)))
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertRegex(done.stdout, r"Looks\s+17 of 24")
        self.assertIn("Works", done.stdout)
        self.assertIn("color is 2", done.stdout)
        self.assertIn("Set it at 64 px", done.stdout)
        self.assertRegex(done.stdout, r"Understood without seeing\s+3")

    def test_a_card_saved_by_powershell_is_read(self):
        path = self.save("card.json", filled())
        path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
        done = self.run_card("check", path)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_check_fails_on_a_score_without_evidence(self):
        card = filled()
        card["scores"]["finish"]["where"] = ""
        done = self.run_card("check", self.save("card.json", card))
        self.assertEqual(done.returncode, 1)
        self.assertIn("finish: say what is visible and where", done.stdout)
        self.assertNotIn("Strong", done.stdout)

    def test_wrong_files_get_one_plain_line(self):
        broken = self.folder / "broken.json"
        broken.write_text('{"screen": ', encoding="utf-8")
        for path in (broken, self.save("list.json", [1]), self.folder / "nothing.json"):
            done = self.run_card("check", path)
            self.assertEqual(done.returncode, 2, done.stdout)
            self.assertNotIn("Traceback", done.stdout)
            self.assertIn(path.name, done.stdout)

    def test_odd_values_are_named_not_thrown(self):
        card = filled()
        card["blockers"], card["scores"]["type"], card["judge"] = "total cut", 3, "me"
        done = self.run_card("check", self.save("card.json", card))
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertNotIn("Traceback", done.stdout)
        self.assertIn("blockers: a list of sentences", done.stdout)
        self.assertIn("type: needs score, see, where, fix and beside", done.stdout)
        self.assertIn("judge: fresh or self", done.stdout)

    def test_compare_refuses_an_unfinished_card(self):
        good, unfinished = self.save("a.json", filled()), self.save("b.json", blank("Checkout", "fresh"))
        self.assertEqual(self.run_card("compare", good, good).returncode, 0)
        done = self.run_card("compare", good, unfinished)
        self.assertEqual(done.returncode, 1)
        self.assertIn("b.json", done.stdout)


if __name__ == "__main__":
    unittest.main()
