"""Run the same requests with two versions of the skill, each in its own clean session.

prepare makes one folder per run with a brief's input and one version of the skill.
run starts the sessions and notes time, tokens and cost.
Needs Python 3.8+, git and Claude Code on Linux or macOS.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import io
import json
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time


ROOT = Path(__file__).resolve().parents[1]
SKILL = "mobile-ui-craft"
PARTS = ("SKILL.md", "agents", "references", "scripts")
TOOLS = "Bash,Read,Write,Edit,Glob,Grep,Skill,Agent,WebSearch,WebFetch"
FIELDS = ("id", "prompt", "outputs", "task", "first_tap", "minutes")


def totals(folder):
    """Yield (where, amounts, total) for every record that has a total and a list of amounts."""
    def walk(value, where):
        if isinstance(value, dict):
            if isinstance(value.get("total"), (int, float)):
                for name, rows in value.items():
                    if isinstance(rows, list) and rows and all(isinstance(r, dict) and "amount" in r for r in rows):
                        yield f"{where} {name}", [r["amount"] for r in rows], value["total"]
            for name, inner in value.items():
                yield from walk(inner, f"{where} {name}")
        elif isinstance(value, list):
            for i, inner in enumerate(value):
                yield from walk(inner, f"{where}[{i}]")

    for path in sorted(Path(folder).rglob("*.json")):
        if "node_modules" not in path.parts and "results" not in path.parts:
            yield from walk(json.loads(path.read_text(encoding="utf-8")), path.name)


def load_briefs(folders):
    briefs = []
    for folder in map(Path, folders):
        brief = json.loads((folder / "brief.json").read_text(encoding="utf-8"))
        missing = [f for f in FIELDS if f not in brief]
        if missing:
            sys.exit(f"{folder}: brief.json lacks {', '.join(missing)}")
        for where, amounts, total in totals(folder):
            if round(sum(amounts), 2) != total:
                sys.exit(f"{folder}: {where} adds up to {round(sum(amounts), 2)}, not {total}")
        briefs.append(dict(brief, folder=str(folder.resolve())))
    return briefs


def prompt(brief):
    return f"/{SKILL} {brief['prompt']}"


def note(brief):
    """What a person sitting beside the session would say. The same for every run."""
    lines = ["Nobody can answer questions during this session, so decide and finish the work.",
             f"You have about {round(brief['minutes'] * 0.8)} minutes. Check the clock now and then."]
    if brief["outputs"]:
        lines.append("Save the finished work under these names: " + ", ".join(brief["outputs"].values()) + ". "
                     "Each HTML file must work on its own, without a network. "
                     "Other finished files go in the same folder. Keep drafts and checks out of it.")
    return " ".join(lines)


def install(commit, workspace):
    """Put the four parts of the skill, as they were at that commit, where a session looks for them."""
    target = workspace / ".claude/skills" / SKILL
    target.mkdir(parents=True)
    tar = subprocess.run(["git", "archive", commit, *PARTS], cwd=str(ROOT), check=True, stdout=subprocess.PIPE).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as files:
        if hasattr(tarfile, "data_filter"):
            files.extraction_filter = tarfile.data_filter
        files.extractall(str(target))


def prepare(briefs, arms, out, seed):
    """Add a folder for each brief and version that has none yet. Earlier runs are kept."""
    out.mkdir(parents=True, exist_ok=True)
    key_file, briefs_file = out / "key.json", out / "briefs.json"
    key = json.loads(key_file.read_text()) if key_file.exists() else {}
    known = json.loads(briefs_file.read_text(encoding="utf-8")) if briefs_file.exists() else {}
    have = {(entry["arm"], entry["brief"]) for entry in key.values()}
    names = random.Random(seed)
    for brief in briefs:
        known[brief["id"]] = brief
        for arm, ref in arms.items():
            if (arm, brief["id"]) in have:
                continue
            commit = subprocess.run(["git", "rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=str(ROOT), check=True,
                                    stdout=subprocess.PIPE).stdout.decode().strip()
            name = f"{names.randrange(16 ** 6):06x}"
            while name in key:
                name = f"{names.randrange(16 ** 6):06x}"
            workspace = out / name
            workspace.mkdir()
            folder = Path(brief["folder"])
            for source in (folder / "input", folder / brief["fixture"] if "fixture" in brief else None):
                if source and source.is_dir():
                    shutil.copytree(str(source), str(workspace), dirs_exist_ok=True,
                                    ignore=shutil.ignore_patterns("node_modules", "dist", ".expo"))
            install(commit, workspace)
            key[name] = {"arm": arm, "brief": brief["id"], "commit": commit}
    key_file.write_text(json.dumps(key, indent=1) + "\n")
    briefs_file.write_text(json.dumps(known, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return key


def command(workspace, model, effort="high", claude="claude"):
    """A session that sees its own folder and nothing else: no account notes, no connectors, no plugins."""
    return [claude, "-p", "--model", model, "--effort", effort, "--output-format", "stream-json", "--verbose",
            "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
            "--permission-mode", "acceptEdits", "--allowedTools", TOOLS]


def packages(workspace, out, lock=threading.Lock()):
    """Give an app its packages without downloading them for every run."""
    if not (workspace / "package-lock.json").is_file() or (workspace / "node_modules").exists():
        return
    store = out / "packages"
    with lock:
        if not (store / "node_modules").is_dir():
            store.mkdir(exist_ok=True)
            for name in ("package.json", "package-lock.json"):
                shutil.copy(str(workspace / name), str(store / name))
            subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=str(store), check=True, stdout=subprocess.DEVNULL)
    shutil.copytree(str(store / "node_modules"), str(workspace / "node_modules"), symlinks=True, copy_function=os.link)


def session(name, out, brief, cmd):
    """Run one session to its end or its limit. Return True when it counts as a result."""
    workspace, logs = out / name, out / "logs"
    logs.mkdir(exist_ok=True)
    packages(workspace, out)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_EFFORT"}
    started, stopped = time.time(), False
    with (logs / f"{name}.jsonl").open("wb") as log, (logs / f"{name}.err").open("wb") as err:
        process = subprocess.Popen(cmd + ["--append-system-prompt", note(brief)], cwd=str(workspace), env=env,
                                   stdin=subprocess.PIPE, stdout=log, stderr=err, start_new_session=True)
        try:
            process.communicate(prompt(brief).encode("utf-8"), timeout=brief["minutes"] * 60)
        except subprocess.TimeoutExpired:
            stopped = True
        except BrokenPipeError:
            process.wait()
        try:                    # helpers and browsers a session leaves behind
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
    last, counted = {}, {}
    for line in (logs / f"{name}.jsonl").read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "result":
            last = event
        elif event.get("type") == "assistant":
            message = event["message"]
            counted[message.get("id")] = message.get("usage", {}).get("output_tokens", 0)
    if not stopped and (not last or last.get("is_error")):
        print(f"{name}: no result. {str(last.get('result', ''))[:200]} See logs/{name}.err", file=sys.stderr)
        return False
    usage = {"minutes": round((time.time() - started) / 60, 1), "stopped": stopped, "turns": last.get("num_turns"),
             "output_tokens": last.get("usage", {}).get("output_tokens", sum(counted.values())),
             "cost_usd": last.get("total_cost_usd")}
    (workspace / "answer.md").write_text(str(last.get("result", "")) + "\n", encoding="utf-8")
    (workspace / "usage.json").write_text(json.dumps(usage, indent=1) + "\n")
    return True


def run(out, model, jobs, effort="high", claude="claude", only=()):
    """Start every run that has no result yet. Return the names of those that finished."""
    key = json.loads((out / "key.json").read_text())
    briefs = json.loads((out / "briefs.json").read_text(encoding="utf-8"))
    todo = [name for name, entry in key.items() if not (out / name / "usage.json").exists()
            and (not only or entry["brief"] in only or entry["arm"] in only)]

    def one(name):
        brief = briefs[key[name]["brief"]]
        ok = session(name, out, brief, command(out / name, model, effort, claude))
        print(f"{name} {'finished' if ok else 'FAILED'}", flush=True)
        return ok

    with ThreadPoolExecutor(jobs) as pool:
        return [name for name, ok in zip(todo, pool.map(one, todo)) if ok]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = parser.add_subparsers(dest="step", required=True)
    make = steps.add_parser("prepare", help="Make the run folders")
    make.add_argument("--briefs", type=Path, nargs="+", required=True, metavar="DIR")
    make.add_argument("--arm", action="append", required=True, metavar="NAME=GITREF")
    make.add_argument("--out", type=Path, required=True)
    make.add_argument("--seed", type=int, required=True)
    start = steps.add_parser("run", help="Start the sessions that have no result yet")
    start.add_argument("--out", type=Path, required=True)
    start.add_argument("--model", required=True)
    start.add_argument("--effort", default="high")
    start.add_argument("--jobs", type=int, default=4)
    start.add_argument("--only", nargs="+", default=[], metavar="BRIEF_OR_ARM")
    args = parser.parse_args()
    if args.step == "prepare":
        key = prepare(load_briefs(args.briefs), dict(a.split("=", 1) for a in args.arm), args.out.resolve(), args.seed)
        print(f"{len(key)} runs in {args.out}")
        return 0
    out = args.out.resolve()
    run(out, args.model, args.jobs, args.effort, only=args.only)
    left = [n for n in json.loads((out / "key.json").read_text()) if not (out / n / "usage.json").exists()]
    return 3 if left and not args.only else 0


if __name__ == "__main__":
    sys.exit(main())
