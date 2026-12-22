"""Run from the skill directory with: python -m unittest tests.test_bench"""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))
import bench  # noqa: E402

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
                             ["SKILL.md", "agents", "references", "scripts"])
            self.assertEqual(list(run.rglob("*.key.json")), [])

    def test_a_second_version_is_added_beside_the_first(self):
        with tempfile.TemporaryDirectory() as folder:
            first = bench.prepare(self.briefs[:1], {"one": "HEAD"}, Path(folder), seed=3)
            both = bench.prepare(self.briefs[:1], {"one": "HEAD", "two": "HEAD"}, Path(folder), seed=4)
            self.assertEqual(len(both), 2)
            self.assertEqual({k: both[k] for k in first}, first)


class Sessions(unittest.TestCase):
    """`run` with a stand-in for the Claude Code command."""

    def start(self, script, minutes=1):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name)
        (out / "a1b2c3").mkdir()
        (out / "key.json").write_text(json.dumps({"a1b2c3": {"arm": "one", "brief": "x", "commit": "c"}}))
        (out / "briefs.json").write_text(json.dumps({"x": {"id": "x", "prompt": "Hi", "minutes": minutes,
                                                           "outputs": {"home": "final/home.html"}}}))
        fake = out / "claude"
        fake.write_text("#!/bin/sh\n" + script)
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        return out, self.run_quietly(out, str(fake))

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
        out, _ = self.start(f"cat > prompt.txt\necho '{done}'\n")
        usage = json.loads((out / "a1b2c3/usage.json").read_text())
        self.assertEqual((usage["output_tokens"], usage["cost_usd"], usage["stopped"]), (321, 0.5, False))
        self.assertEqual((out / "a1b2c3/answer.md").read_text().strip(), "Tapos na.")
        self.assertEqual((out / "a1b2c3/prompt.txt").read_text().strip(), "/mobile-ui-craft Hi")
        self.assertEqual(self.run_quietly(out, "/bin/false"), [])

    def test_a_session_is_stopped_at_its_limit(self):
        out, finished = self.start("sleep 30\n", minutes=0.02)
        self.assertEqual(finished, ["a1b2c3"])
        self.assertTrue(json.loads((out / "a1b2c3/usage.json").read_text())["stopped"])

    def test_a_service_error_is_not_a_result(self):
        out, finished = self.start('echo \'{"type":"result","is_error":true,"result":"overloaded"}\'\nexit 1\n')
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


if __name__ == "__main__":
    unittest.main()
