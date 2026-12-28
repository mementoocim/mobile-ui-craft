"""Run from the skill directory with: python -m unittest tests.test_bench"""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))
sys.path.insert(0, str(ROOT / "scripts"))
import bench  # noqa: E402
import preview_sizes  # noqa: E402

BRIEFS = sorted(p for p in (ROOT / "benchmarks/briefs").iterdir() if p.is_dir())
IN_GIT = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT), stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE).returncode == 0


def inputs(run):
    """Every file a session starts with, apart from the skill."""
    return {str(p.relative_to(run)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in run.rglob("*") if p.is_file() and ".claude" not in p.relative_to(run).parts}


@unittest.skipUnless(IN_GIT, "The versions come from git")
class Prepared(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.briefs = bench.load_briefs(BRIEFS)
        cls.key = bench.prepare(cls.briefs, {"one": "HEAD", "two": "HEAD"}, cls.out, seed=3)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def pair(self, brief):
        found = {entry["arm"]: self.out / run for run, entry in self.key.items() if entry["brief"] == brief}
        return found["one"], found["two"]

    def test_both_versions_get_the_same_input(self):
        for brief in self.briefs:
            old_run, new_run = self.pair(brief["id"])
            self.assertEqual(inputs(old_run), inputs(new_run))
        self.assertIn("palette.json", inputs(self.pair("small-kit")[0]))
        self.assertIn("package.json", inputs(self.pair("app-audit")[0]))

    def test_folder_names_and_prompts_do_not_give_the_version_away(self):
        for run in self.key:
            self.assertRegex(run, r"^[0-9a-f]{6}$")
        for brief in self.briefs:
            for text in (bench.prompt(brief), bench.note(brief)):
                self.assertNotRegex(text, r"(?i)\b(v1|v2|version|benchmark|compare)\b")

    def test_each_run_holds_one_skill_without_the_benchmark(self):
        for run in (self.out / name for name in self.key):
            self.assertEqual([p.name for p in (run / ".claude/skills").iterdir()], ["mobile-ui-craft"])
            self.assertEqual(sorted(p.name for p in (run / ".claude/skills/mobile-ui-craft").iterdir()),
                             ["SKILL.md", "agents", "assets", "references", "scripts"])
            self.assertEqual(list(run.rglob("*.key.json")), [])

    def test_a_second_version_is_added_beside_the_first(self):
        with tempfile.TemporaryDirectory() as folder:
            first = bench.prepare(self.briefs[:1], {"one": "HEAD"}, Path(folder), seed=3)
            both = bench.prepare(self.briefs[:1], {"one": "HEAD", "two": "HEAD"}, Path(folder), seed=4)
            self.assertEqual(len(both), 2)
            self.assertEqual({k: both[k] for k in first}, first)


@unittest.skipUnless(shutil.which("git"), "Needs git")
class Installed(unittest.TestCase):
    def test_a_version_from_before_a_folder_was_added_holds_what_it_had(self):
        """Version 2 has no assets, and it is the one that every later version is compared with."""
        with tempfile.TemporaryDirectory() as folder:
            old, run = Path(folder) / "old", Path(folder) / "run"
            (old / "scripts").mkdir(parents=True)
            for name in ("SKILL.md", "README.md", "scripts/check.py"):
                (old / name).write_text("x", encoding="utf-8")
            for step in (("init", "-q"), ("add", "."), ("-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-qm", "x")):
                subprocess.run(["git", *step], cwd=str(old), check=True)
            with mock.patch.object(bench, "ROOT", old):
                bench.install("HEAD", run)
            self.assertEqual(sorted(p.name for p in (run / ".claude/skills/mobile-ui-craft").iterdir()), ["SKILL.md", "scripts"])


KEEPS_THE_PROMPT = "import sys\nopen('prompt.txt', 'wb').write(sys.stdin.buffer.read())\n"


class Sessions(unittest.TestCase):
    """`run` with a stand-in for the Claude Code command. It is written in Python, so that every system can start it."""

    def start(self, script, minutes=1):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name)
        (out / "a1b2c3").mkdir()
        (out / "key.json").write_text(json.dumps({"a1b2c3": {"arm": "one", "brief": "x", "commit": "c"}}))
        (out / "briefs.json").write_text(json.dumps({"x": {"id": "x", "prompt": "Hi", "minutes": minutes,
                                                           "outputs": {"home": "final/home.html"}}}))
        fake = out / "claude.py"
        fake.write_text(script, encoding="utf-8")
        return out, self.run_quietly(out, (sys.executable, str(fake)))

    def run_quietly(self, out, claude):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return bench.run(out, "some-model", jobs=1, claude=claude)

    def test_each_run_is_its_own_clean_session(self):
        cmd = bench.command(Path("run"), "some-model")
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project")
        self.assertEqual(cmd[cmd.index("--effort") + 1], "high")
        for flag in ("--strict-mcp-config", "--no-session-persistence", "--model"):
            self.assertIn(flag, cmd)

    def test_a_finished_run_leaves_its_cost_and_is_not_repeated(self):
        done = '{"type":"result","is_error":false,"result":"Tapos na.","duration_ms":120000,"num_turns":4,' \
               '"total_cost_usd":0.5,"usage":{"output_tokens":321}}'
        out, _ = self.start(KEEPS_THE_PROMPT + f"print({done!r})\n")
        usage = json.loads((out / "a1b2c3/usage.json").read_text())
        self.assertEqual((usage["output_tokens"], usage["cost_usd"], usage["stopped"]), (321, 0.5, False))
        self.assertEqual((out / "a1b2c3/answer.md").read_text().strip(), "Tapos na.")
        self.assertEqual((out / "a1b2c3/prompt.txt").read_text().strip(), "/mobile-ui-craft Hi")
        self.assertEqual(self.run_quietly(out, (sys.executable, "-c", "raise SystemExit('started again')")), [])

    def test_a_session_that_waits_for_background_work_counts_every_part_and_its_helpers(self):
        first = '{"type":"result","is_error":false,"result":"Waiting.","num_turns":40,"total_cost_usd":0.9,"usage":{"output_tokens":300}%s}'
        second = '{"type":"result","is_error":false,"result":"Done.","num_turns":5,"total_cost_usd":0.9,"usage":{"output_tokens":21}%s}'
        helpers = ',"modelUsage":{"big":{"outputTokens":350},"small":{"outputTokens":40}}'
        for more, tokens in (("", 321), (helpers, 390)):
            out, _ = self.start(KEEPS_THE_PROMPT + "".join(f"print({line % more!r})\n" for line in (first, second)))
            usage = json.loads((out / "a1b2c3/usage.json").read_text())
            self.assertEqual((usage["output_tokens"], usage["turns"], usage["cost_usd"]), (tokens, 45, 0.9))
            self.assertEqual((out / "a1b2c3/answer.md").read_text().strip(), "Done.")

    def test_a_session_is_stopped_at_its_limit(self):
        out, finished = self.start("import time\ntime.sleep(30)\n", minutes=0.02)
        self.assertEqual(finished, ["a1b2c3"])
        self.assertTrue(json.loads((out / "a1b2c3/usage.json").read_text())["stopped"])

    def test_what_a_stopped_session_started_is_stopped_too(self):
        """A session leaves browsers and servers running. This one leaves a program that writes the time."""
        helper = "import pathlib, time\nwhile True:\n    pathlib.Path('beat.txt').write_text(str(time.time()))\n    time.sleep(0.05)\n"
        out, _ = self.start(f"import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', {helper!r}])\ntime.sleep(30)\n", minutes=0.05)
        beat = out / "a1b2c3/beat.txt"
        self.assertTrue(beat.is_file())
        last = beat.read_text()
        time.sleep(0.5)
        self.assertEqual(beat.read_text(), last)

    def test_a_service_error_is_not_a_result(self):
        out, finished = self.start("""print('{"type":"result","is_error":true,"result":"overloaded"}')\nraise SystemExit(1)\n""")
        self.assertEqual(finished, [])
        self.assertFalse((out / "a1b2c3/usage.json").exists())


class Records(unittest.TestCase):
    def test_sample_records_add_up(self):
        found = list(bench.totals(ROOT / "benchmarks"))
        self.assertGreater(len(found), 5)
        for where, amounts, total in found:
            self.assertEqual(round(sum(amounts), 2), total, where)

    def test_a_brief_with_wrong_sums_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            brief = Path(folder) / "shop"
            (brief / "input").mkdir(parents=True)
            (brief / "brief.json").write_text(json.dumps({
                "id": "shop", "prompt": "Hi", "outputs": {}, "task": {}, "first_tap": {}, "minutes": 1}))
            (brief / "input/sale.json").write_text('{"items": [{"amount": 10}, {"amount": 5.5}], "total": 15}')
            with self.assertRaisesRegex(SystemExit, r"sale\.json.*15\.5"):
                bench.load_briefs([brief])


PAGE = """<!doctype html><!-- made by %s --><html><head><meta name="viewport" content="width=device-width"><style>
body{margin:0;background:%s;color:#111;font:17px/24px Georgia}button{font:inherit;width:300px;height:52px;border:0;border-radius:14px;background:#0a4}
p{margin:0;height:%dpx}</style></head><body><h1>Orders</h1><p>Two are due today.</p><button>Pack the first one</button></body></html>"""


def finished(folder, runs, briefs, stopped=()):
    """A folder as `run` leaves it. A run is {name: (arm, brief, {file: text})}."""
    out = Path(folder)
    (out / "key.json").write_text(json.dumps({n: {"arm": a, "brief": b, "commit": "c"} for n, (a, b, _) in runs.items()}))
    (out / "briefs.json").write_text(json.dumps(briefs))
    for name, (_, _, files) in runs.items():
        for path, text in files.items():
            (out / name / path).parent.mkdir(parents=True, exist_ok=True)
            (out / name / path).write_text(text, encoding="utf-8")
        (out / name).mkdir(exist_ok=True)
        (out / name / "usage.json").write_text(json.dumps(
            {"minutes": 3.5, "stopped": name in stopped, "turns": 9, "output_tokens": 700, "cost_usd": 0.4}))
    return out


def brief(name, outputs, **more):
    return dict({"id": name, "prompt": f"Make the {name} screen", "outputs": outputs, "minutes": 1, "first_tap": {},
                 "task": {screen: "Pack the first order." for screen in outputs}}, **more)


@unittest.skipUnless(preview_sizes.find_browser(), "No Chrome, Chromium or Edge installed")
class Collected(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        shop = {"shop": brief("shop", {"home": "final/home.html", "cart": "final/cart.html"})}
        cls.out = finished(cls.tmp.name, {
            "a1a1a1": ("old", "shop", {"final/home.html": PAGE % ("old", "#ffffff", 30), "final/cart.html": PAGE % ("old", "#ffffff", 1200)}),
            "b2b2b2": ("new", "shop", {"final/home.html": PAGE % ("new", "#fdf6e3", 30)}),
        }, shop, stopped=("b2b2b2",))
        cls.found = bench.collect(cls.out)
        cls.blind = bench.pairs(cls.out, seed=5)
        page = (PAGE % ("new", "#ffffff", 30)).replace("Georgia", "Arial") + "<script>if (innerWidth < 300) document.body.style.height = '2000px'</script>"
        cls.other = bench.photograph(bench.page_sheet(page), bench.PHONE)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_screen_is_photographed_in_every_condition(self):
        folder = self.out / "pictures/a1a1a1/home"
        self.assertEqual({p.stem for p in folder.iterdir()}, set(bench.CASES))
        self.assertEqual(bench.before_after.png_size(folder / "small.png"), (640, 1280))
        self.assertEqual({p.stem for p in (self.out / "pictures/a1a1a1/cart").iterdir()}, set(bench.CASES) | {"whole"})

    def test_what_the_checks_found_stands_beside_the_cost(self):
        one = self.found["a1a1a1"]
        self.assertEqual((one["arm"], one["brief"], one["minutes"], one["output_tokens"]), ("old", "shop", 3.5, 700))
        self.assertEqual(set(one["audit"]["home"]), set(bench.CASES))
        self.assertEqual({trait: one["look"][trait] for trait in ("typeface", "accent", "corner")},
                         {"typeface": "Georgia", "accent": "green", "corner": "14px"})
        self.assertEqual(json.loads((self.out / "collected.json").read_text(encoding="utf-8")), self.found)

    def test_the_letters_of_the_main_typeface_are_measured(self):
        """An app can give its font any name, so the widths of its letters say which one it is."""
        old, new = (self.found[name]["look"]["letters"] for name in ("a1a1a1", "b2b2b2"))
        self.assertLessEqual(set("0123456789"), set(old))
        self.assertTrue(all(200 < width < 1100 for width in old.values()), old)
        self.assertEqual(old, new)
        self.assertNotEqual(self.other["letters"], old)

    def test_the_page_finds_the_size_of_the_phone_when_it_is_photographed(self):
        self.assertLess(self.other["height"], 900)

    def test_the_colors_of_the_first_screen_are_counted_from_its_picture(self):
        white, cream = self.found["a1a1a1"]["color"], self.found["b2b2b2"]["color"]
        self.assertEqual(set(white), {"home", "cart"})
        self.assertGreater(white["home"]["neutral"], 90)
        self.assertEqual(white["home"]["soft"], 0)
        self.assertAlmostEqual(white["home"]["strong"], 4.7, delta=0.5)      # one button of 300 by 52
        self.assertGreater(cream["home"]["soft"], 85)

    def test_a_missing_screen_is_named_with_its_reason(self):
        self.assertEqual(self.found["a1a1a1"]["missing"], {})
        self.assertEqual(self.found["b2b2b2"]["missing"], {"cart": "final/cart.html was not made. The session was stopped at its limit."})

    def test_judges_see_two_sides_and_no_version(self):
        key = json.loads((self.out / "blind-key.json").read_text())
        self.assertEqual([(e["brief"], e["screen"], {e["A"], e["B"]}) for e in key.values()], [("shop", "home", {"old", "new"})])
        folder = self.blind / next(iter(key))
        self.assertEqual({p.name for p in folder.iterdir()}, {"A", "B", "README.md"})
        self.assertEqual({p.name for p in (folder / "A").iterdir()}, {p.name for p in (folder / "B").iterdir()})
        text = (folder / "README.md").read_text(encoding="utf-8")
        self.assertIn("Make the shop screen", text)
        for name in bench.SEEN:
            self.assertIn(f"| {name} |", text)
        self.assertNotRegex(text, r"(?i)\b(old|version|skill|before|after)\b")


@unittest.skipUnless(preview_sizes.find_browser() and shutil.which("npm"), "Needs a browser and npm")
class App(unittest.TestCase):
    def test_a_changed_app_is_built_and_photographed(self):
        """The build command here copies a page, the way a web export leaves one."""
        make = "node -e \"const f=require('fs'),d=process.argv.at(-1);f.mkdirSync(d,{recursive:true});f.copyFileSync('app.html',d+'/index.html')\" --"
        package = json.dumps({"name": "x", "version": "1.0.0", "scripts": {"build:web": make}})
        app = brief("app", {}, fixture="x", task={"orders": "Pack one."}, routes={"orders": "/"})
        with tempfile.TemporaryDirectory() as folder:
            out = finished(folder, {"c3c3c3": ("old", "app", {"package.json": package, "app.html": PAGE % ("old", "#fff", 30)}),
                                    "d4d4d4": ("new", "app", {"package.json": '{"name":"x","version":"1.0.0"}'})}, {"app": app})
            found = bench.collect(out)
            self.assertEqual(set(found["c3c3c3"]["audit"]["orders"]), set(bench.CASES))
            self.assertTrue((out / "pictures/c3c3c3/orders/first.png").is_file())
            self.assertIn("The app did not build", found["d4d4d4"]["missing"]["orders"])


class Judged(unittest.TestCase):
    """Three seats for each pair, with a stand-in for the Claude Code command."""

    def test_every_seat_answers_alone_and_one_uses_the_second_model(self):
        with tempfile.TemporaryDirectory() as folder:
            out = finished(folder, {}, {"shop": brief("shop", {"home": "final/home.html"})})
            (out / "blind/0a0a/A").mkdir(parents=True)
            (out / "blind/0a0a/README.md").write_text("Look at A and B")
            (out / "blind-key.json").write_text(json.dumps({"0a0a": {"brief": "shop", "screen": "home", "A": "new", "B": "old"}}))
            fake = out / "claude.py"
            fake.write_text("import os, sys\nopen('words.txt', 'wb').write(sys.stdin.buffer.read())\n"
                            "open('flags.txt', 'w').write(' '.join(sys.argv[1:]))\n"
                            "if os.path.isdir('A'):\n    open('judgment.json', 'w').write('{\"pick\": \"A\", \"scores\": {}}')\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                picks = bench.judge(out, "first-model", "second-model", jobs=3, claude=(sys.executable, str(fake)))
            self.assertEqual({(p["pair"], p["seat"], p["pick"]) for p in picks}, {("0a0a", seat, "A") for seat in bench.SEATS})
            flags = [(out / "seats" / f"0a0a-{seat}/flags.txt").read_text() for seat in bench.SEATS]
            self.assertEqual(sorted("second-model" in f for f in flags), [False, False, True])
            words = (out / "seats/0a0a-person/words.txt").read_text()
            self.assertIn("Pack the first order.", words)
            self.assertNotRegex(words, r"(?i)\b(old|new|version)\b")


def card(**scores):
    return {name: {"score": score, "see": "x"} for name, score in scores.items()}


class Summed(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        (self.out / "blind-key.json").write_text(json.dumps({
            "0a0a": {"brief": "shop", "screen": "home", "A": "new", "B": "old"},
            "0b0b": {"brief": "shop", "screen": "cart", "A": "old", "B": "new"}}))
        (self.out / "collected.json").write_text(json.dumps({
            "a1a1a1": {"arm": "old", "brief": "shop", "minutes": 4, "output_tokens": 900, "missing": {"pay": "final/pay.html was not made."}},
            "b2b2b2": {"arm": "new", "brief": "shop", "minutes": 6, "output_tokens": 1100, "missing": {}}}))
        self.picks = [
            {"pair": "0a0a", "seat": "person", "pick": "A", "scores": {"A": card(type=3), "B": card(type=2)}},
            {"pair": "0a0a", "seat": "designer", "pick": "A", "scores": {"A": card(type=3, color=2), "B": card(type=2, color=3)}},
            {"pair": "0a0a", "seat": "small", "pick": "B", "scores": {}},
            {"pair": "0b0b", "seat": "person", "pick": "B", "scores": {"A": card(type=2), "B": card(type=4)}},
            {"pair": "0b0b", "seat": "designer", "pick": "B", "scores": {}},
            {"pair": "0b0b", "seat": "small", "pick": "B", "scores": {}}]

    def test_picks_are_counted_by_version(self):
        found = bench.summary(self.out, self.picks)
        self.assertEqual({p["screen"]: p["picks"] for p in found["pairs"]},
                         {"home": {"old": 1, "new": 2}, "cart": {"old": 0, "new": 3}, "pay": {"old": 0, "new": 3}})
        self.assertEqual(found["total"], {"old": 1, "new": 8})

    def test_one_vote_apart_is_called_close(self):
        self.assertEqual(bench.summary(self.out, self.picks)["close"], ["shop, home"])

    def test_a_screen_nobody_made_is_a_loss_with_its_reason(self):
        found = bench.summary(self.out, self.picks)
        self.assertEqual(found["lost"], [{"arm": "old", "brief": "shop", "screen": "pay", "why": "final/pay.html was not made."}])

    def test_scores_are_averaged_for_each_criterion(self):
        self.assertEqual(bench.summary(self.out, self.picks)["scores"],
                         {"type": {"old": 2.0, "new": 3.33}, "color": {"old": 3.0, "new": 2.0}})

    def test_a_missing_vote_is_named_and_not_guessed(self):
        found = bench.summary(self.out, self.picks[:-1])
        self.assertEqual(found["no_answer"], ["shop, cart: small"])
        self.assertEqual(found["total"], {"old": 1, "new": 7})

    def test_some_briefs_can_be_kept_apart(self):
        self.assertEqual(bench.summary(self.out, self.picks, only=["bank"])["pairs"], [])


class NoPair(unittest.TestCase):
    def test_a_comparison_without_a_pair_is_not_a_success(self):
        with tempfile.TemporaryDirectory() as folder:
            made = {name: {"brief": "bank", "arm": name, "audit": {"home": {}}} for name in ("none", "old", "new")}
            (Path(folder) / "collected.json").write_text(json.dumps(made), encoding="utf-8")
            (Path(folder) / "briefs.json").write_text(json.dumps({"bank": {"prompt": "A home screen"}}), encoding="utf-8")
            done = subprocess.run([sys.executable, str(ROOT / "benchmarks/bench.py"), "pairs", "--out", folder, "--seed", "1"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(done.returncode, 3)
        self.assertEqual(done.stdout, b"")
        self.assertIn(b"No pair", done.stderr)


class Alike(unittest.TestCase):
    def test_two_apps_may_share_one_trait_and_no_more(self):
        apps = {"bus": {"typeface": "Archivo", "accent": "blue", "corner": "12px"},
                "cinema": {"typeface": "archivo", "accent": "blue", "corner": "4px"},
                "crew": {"typeface": "Overpass", "accent": "red", "corner": "12px"}}
        self.assertEqual(bench.alike(apps), ["bus and cinema: typeface, accent"])

    def test_a_typeface_under_another_name_is_still_the_same(self):
        apps = {"bus": {"typeface": "Bus", "letters": {"0": 560, "1": 480, "a": 610}, "accent": "yellow", "corner": "6px"},
                "cinema": {"typeface": "Jost", "letters": {"0": 560, "1": 480, "a": 540}, "accent": "yellow", "corner": "4px"},
                "crew": {"typeface": "Overpass", "letters": {"0": 561, "1": 480, "a": 610}, "accent": "yellow", "corner": "8px"}}
        self.assertEqual(bench.alike(apps), ["bus and crew: typeface, accent"])

    def test_two_apps_without_a_color_are_alike_in_that(self):
        apps = {"bus": {"typeface": "Archivo", "accent": "none", "corner": "12px"},
                "crew": {"typeface": "Overpass", "accent": "none", "corner": "12px"}}
        self.assertEqual(bench.alike(apps), ["bus and crew: accent, corner"])


if __name__ == "__main__":
    unittest.main()
