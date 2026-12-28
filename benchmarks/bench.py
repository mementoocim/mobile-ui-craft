"""Run the same requests with two versions of the skill, each in its own clean session.

prepare makes one folder per run with a brief's input and one version of the skill.
run starts the sessions and notes time, tokens and cost.
collect photographs every finished screen, checks it and counts its styles.
pairs mixes the two sides, so that nobody can tell which version made which.
judge asks three seats about each pair. summary opens the key and counts.
Needs Python 3.8+, git, Claude Code and an installed Chrome.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes
import io
import json
import os
from pathlib import Path
import random
import re
import shutil
import signal
import subprocess
import sys
import tarfile
import threading
import time


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import before_after  # noqa: E402
import capture_app  # noqa: E402
import color_balance  # noqa: E402
import console  # noqa: E402
import design_tokens  # noqa: E402
import preview_sizes  # noqa: E402
import style_census  # noqa: E402

SKILL = "mobile-ui-craft"
PARTS = ("SKILL.md", "agents", "assets", "references", "scripts")
TOOLS = "Bash,Read,Write,Edit,Glob,Grep,Skill,Agent,WebSearch,WebFetch"
FIELDS = ("id", "prompt", "outputs", "task", "first_tap", "minutes")
PHONE = (390, 844)
# Every screen is looked at like this: size, text size, dark.
CASES = {"first": (PHONE, 1.0, False), "small": ((320, 640), 1.0, False), "wide": ((430, 932), 1.0, False),
         "large": (PHONE, 1.5, False), "dark": (PHONE, 1.0, True)}
# One screen fills the picture, at twice the pixels.
ALONE = ("header,figcaption{display:none!important}body{display:block!important;padding:0!important}"
         "figure{border:0!important;border-radius:0!important;overflow:visible!important}"
         "iframe{transform:scale(2);transform-origin:0 0}</style></head>")
TALLEST = 4000
# What a judge can tell from pictures. States and use without seeing are tried by hand and by the audit.
SEEN = ("first_read", "composition", "type", "color", "identity", "finish", "task", "pressure", "system", "legible")
SEATS = {
    "person": "You are the person in this moment: {task} You know this work well and you are busy. You have never seen either app.",
    "designer": "You are a visual designer with fifteen years of phone apps behind you. You are asked which of two proposals "
                "should be built. The person who will use it: {task}",
    "small": "You use a small, older phone and set the text larger because small text tires your eyes. Judge first from "
             "small.png and large.png, then from the others. What you want to do: {task}",
}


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
    """Put the parts of the skill, those it had at that commit, where a session looks for them."""
    target = workspace / ".claude/skills" / SKILL
    target.mkdir(parents=True)
    had = subprocess.run(["git", "ls-tree", "--name-only", commit], cwd=str(ROOT), check=True, stdout=subprocess.PIPE).stdout.decode().split("\n")
    tar = subprocess.run(["git", "archive", commit, *(part for part in PARTS if part in had)], cwd=str(ROOT), check=True, stdout=subprocess.PIPE).stdout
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


def program(name):
    """A command by its full path. Windows finds npm.cmd and its like in no other way."""
    return shutil.which(name) or name


def start(cmd, **options):
    """Start a program with everything it starts itself in one group, so that `stop` reaches all of it."""
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE, start_new_session=True, **options)
    if os.name == "nt":
        kernel = ctypes.WinDLL("kernel32")
        kernel.CreateJobObjectW.restype = ctypes.c_void_p
        process.group = ctypes.c_void_p(kernel.CreateJobObjectW(None, None))
        kernel.AssignProcessToJobObject(process.group, ctypes.c_void_p(int(process._handle)))
    return process


def stop(process):
    """End a program and all it started. Sessions leave browsers and servers behind, also after a normal end."""
    if os.name == "nt":
        kernel = ctypes.WinDLL("kernel32")
        kernel.TerminateJobObject(process.group, 1)
        kernel.CloseHandle(process.group)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()


def command(workspace, model, effort="high", claude=("claude",)):
    """A session that sees its own folder and nothing else: no account notes, no connectors, no plugins."""
    return [program(claude[0]), *claude[1:], "-p", "--model", model, "--effort", effort, "--output-format", "stream-json", "--verbose",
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
            subprocess.run([program("npm"), "ci", "--no-audit", "--no-fund"], cwd=str(store), check=True, stdout=subprocess.DEVNULL)
    shutil.copytree(str(store / "node_modules"), str(workspace / "node_modules"), symlinks=True, copy_function=os.link)


def cost(log):
    """The last result of a session's log, and what the whole session spent: (event, {turns, output_tokens, cost_usd}).

    A session that waits for background work reports more than once, and only `modelUsage` counts its helpers.
    """
    results, written = [], {}
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "result":
            results.append(event)
        elif event.get("type") == "assistant":
            written[event["message"].get("id")] = event["message"].get("usage", {}).get("output_tokens", 0)
    last = results[-1] if results else {}
    tokens = [model.get("outputTokens", 0) for model in (last.get("modelUsage") or {}).values()] or \
        [one.get("usage", {}).get("output_tokens", 0) for one in results] or written.values()
    return last, {"turns": sum(one.get("num_turns") or 0 for one in results) or None, "output_tokens": sum(tokens),
                  "cost_usd": last.get("total_cost_usd")}


def session(name, out, brief, cmd):
    """Run one session to its end or its limit. Return True when it counts as a result."""
    workspace, logs = out / name, out / "logs"
    logs.mkdir(exist_ok=True)
    packages(workspace, out)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_EFFORT"}
    started, stopped = time.time(), False
    with (logs / f"{name}.jsonl").open("wb") as log, (logs / f"{name}.err").open("wb") as err:
        process = start(cmd + ["--append-system-prompt", note(brief)], cwd=str(workspace), env=env, stdout=log, stderr=err)
        try:
            process.communicate(prompt(brief).encode("utf-8"), timeout=brief["minutes"] * 60)
        except subprocess.TimeoutExpired:
            stopped = True
        except BrokenPipeError:
            process.wait()
        stop(process)
    last, spent = cost(logs / f"{name}.jsonl")
    if not stopped and (not last or last.get("is_error")):
        print(f"{name}: no result. {str(last.get('result', ''))[:200]} See logs/{name}.err", file=sys.stderr)
        return False
    usage = {"minutes": round((time.time() - started) / 60, 1), "stopped": stopped, **spent}
    (workspace / "answer.md").write_text(str(last.get("result", "")) + "\n", encoding="utf-8")
    (workspace / "usage.json").write_text(json.dumps(usage, indent=1) + "\n")
    return True


def run(out, model, jobs, effort="high", claude=("claude",), only=()):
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


def page_sheet(source):
    """A sheet whose frame reports the page's height and letters, in place of the audit."""
    before, preview_sizes.AUDIT_SCRIPT = preview_sizes.AUDIT_SCRIPT, Path(__file__).with_name("page.js")
    try:
        return preview_sizes.comparison([("screen", source)], (PHONE,))
    finally:
        preview_sizes.AUDIT_SCRIPT = before


def photograph(sheet, size, picture=None):
    """Save one screen at twice the pixels. Return what its frame reports, or None when it stays silent."""
    sheet = console.late(sheet.replace("</style></head>", ALONE, 1))
    reports, _, _ = preview_sizes.render(preview_sizes.find_browser(), sheet, (2 * size[0], 2 * size[1]), 1, picture)
    return reports.get("frame-1")


def built(workspace, target):
    """Export an app's web build outside its folder. Return the reason when that fails."""
    try:
        done = subprocess.run([program("npm"), "run", "build:web", "--", "--output-dir", str(target)], cwd=str(workspace), timeout=600,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=dict(os.environ, CI="1"))
    except (OSError, subprocess.TimeoutExpired) as error:
        return str(error)
    return None if (target / "index.html").is_file() else done.stdout.decode("utf-8", "replace").strip()[-300:]


def look(reports, areas, letters):
    """The three things that make two apps feel alike: typeface, accent and the usual corner. A white ground is no trait."""
    found, strong = style_census.findings(reports), color_balance.families(areas)
    corners = [value for value in found["corners"] if value != "full"]
    return {"typeface": (found["families"] or [""])[0], "letters": letters, "accent": strong[0][0] if strong else "none",
            "corner": (corners or [""])[0]}


def token_file(workspace):
    """The run's own design tokens, when it saved some in the standard format."""
    for path in sorted(workspace.rglob("*.json")):
        if not {".claude", "node_modules"} & set(path.relative_to(workspace).parts) and "token" in path.name:
            try:
                return design_tokens.load(path)
            except (design_tokens.TokenError, ValueError, OSError):
                continue
    return None


def collect(out, jobs=4):
    """Photograph, audit and count every screen the runs made. Also saved as collected.json."""
    key = json.loads((out / "key.json").read_text())
    briefs = json.loads((out / "briefs.json").read_text(encoding="utf-8"))
    found, pages, apps = {}, {}, {}
    for name, entry in key.items():
        workspace, brief = out / name, briefs[entry["brief"]]
        if not (workspace / "usage.json").is_file():
            continue
        usage = json.loads((workspace / "usage.json").read_text())
        one = found[name] = dict(arm=entry["arm"], brief=entry["brief"], **usage, missing={}, audit={}, findings={})
        limit = " The session was stopped at its limit." if usage["stopped"] else ""
        for screen, path in brief["outputs"].items():
            if (workspace / path).is_file():
                pages[name, screen] = (workspace / path).read_text(encoding="utf-8-sig")
            else:
                one["missing"][screen] = f"{path} was not made.{limit}"
        for screen, route in brief.get("routes", {}).items():
            target = out / "builds" / name
            shutil.rmtree(str(target), ignore_errors=True)
            reason = built(workspace, target)
            if reason is None:
                apps[name, screen] = target, route
            else:
                one["missing"][screen] = f"The app did not build.{limit} {reason}"

    def picture(where, case):
        folder = out / "pictures" / where[0] / where[1]
        folder.mkdir(parents=True, exist_ok=True)
        return folder / f"{case}.png"

    def page_shot(shot):
        where, case, sheet, size = shot
        return where, case, photograph(sheet, size, picture(where, case))

    def app_shot(shot):
        where, case = shot
        (folder, route), (size, scale, dark) = apps[where], CASES[case]
        server = capture_app.serve(folder, {"frame": "frame-1", "textScale": scale, "dark": dark})
        try:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            sheet = capture_app.sheet(preview_sizes.frames_for([("app", "")], (size,)), route, [server])
            return where, case, photograph(sheet, size, picture(where, case))
        finally:
            server.shutdown()
            server.server_close()

    with ThreadPoolExecutor(jobs) as pool:
        measured = dict(zip(pages, pool.map(lambda sheet: photograph(sheet, PHONE) or {}, [page_sheet(source) for source in pages.values()])))
        tall = {where: min(report.get("height", 0), TALLEST) for where, report in measured.items()}
        shots = [(where, case, preview_sizes.comparison([("screen", source)], (size,), text_scale=scale, dark=dark), size)
                 for where, source in pages.items() for case, (size, scale, dark) in CASES.items()]
        shots += [(where, "whole", preview_sizes.comparison([("screen", source)], ((PHONE[0], tall[where]),)), (PHONE[0], tall[where]))
                  for where, source in pages.items() if tall[where] > PHONE[1] + 40]
        taken = list(pool.map(page_shot, shots)) + list(pool.map(app_shot, [(where, case) for where in apps for case in CASES]))
    for (name, screen), case, report in taken:
        if case != "whole":
            found[name]["audit"].setdefault(screen, {})[case] = None if report is None else sum(report["counts"].values())
            found[name]["findings"].setdefault(screen, {})[case] = [] if report is None else report["findings"]
    for name, one in found.items():
        first = {screen: out / "pictures" / name / screen / "first.png" for screen in one["audit"]}
        first = {screen: path for screen, path in first.items() if path.is_file()}
        areas = color_balance.measure(preview_sizes.find_browser(), first, PHONE)[0] if first else {}
        one["color"] = {screen: {kind: round(share, 1) for kind, share in color_balance.shares(seen).items()} for screen, seen in areas.items() if seen}
        files = [out / name / path for path in briefs[one["brief"]]["outputs"].values() if (out / name / path).is_file()]
        if files:
            reports, tokens = style_census.measure(files), token_file(out / name)
            letters = next((report.get("letters") for (run, _), report in measured.items() if run == name), None)
            one["look"] = look(reports, [area for seen in areas.values() for area in seen or []], letters)
            one["styles"] = {kind: value for kind, value in style_census.findings(reports, tokens).items() if kind != "outside"}
    (out / "collected.json").write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return json.loads((out / "collected.json").read_text(encoding="utf-8"))


def criteria():
    """What a judge can see in the pictures. None of it asks whether a screen follows the skill's guides."""
    text = Path(__file__).with_name("criteria.md").read_text(encoding="utf-8")
    return "\n".join(re.search(rf"^\| `{name}` (\|.*)$", text, re.M).expand(rf"| {name} \1") for name in SEEN)


def pairs(out, seed):
    """One folder for each screen that both versions made, with the sides mixed. The key stays outside."""
    found = json.loads((out / "collected.json").read_text(encoding="utf-8"))
    briefs = json.loads((out / "briefs.json").read_text(encoding="utf-8"))
    made = {}
    for name, one in sorted(found.items()):
        for screen in one["audit"]:
            made.setdefault((one["brief"], screen), {})[one["arm"]] = out / "pictures" / name / screen
    chance, key, blind = random.Random(seed), {}, out / "blind"
    shutil.rmtree(str(blind), ignore_errors=True)
    template = (Path(__file__).with_name("judge.md")).read_text(encoding="utf-8")
    for (brief, screen), sides in sorted(made.items()):
        if len(sides) != 2:
            continue
        name, order = f"{chance.randrange(16 ** 4):04x}", sorted(sides)
        chance.shuffle(order)
        key[name] = {"brief": brief, "screen": screen, "A": order[0], "B": order[1]}
        for side, arm in zip("AB", order):
            (blind / name / side).mkdir(parents=True)
            for picture in sides[arm].glob("*.png"):
                if all((other / picture.name).exists() for other in sides.values()) or picture.stem == "whole":
                    shutil.copy(str(picture), str(blind / name / side / picture.name))
        words = template.format(request=briefs[brief]["prompt"], criteria=criteria())
        (blind / name / "README.md").write_text(words, encoding="utf-8")
    (out / "blind-key.json").write_text(json.dumps(key, indent=1) + "\n")
    return blind


def judge(out, model, second, jobs=4, effort="high", claude=("claude",), minutes=15):
    """Three seats for each pair, each alone in a folder with pictures only. The last seat uses the second model."""
    key = json.loads((out / "blind-key.json").read_text())
    briefs = json.loads((out / "briefs.json").read_text(encoding="utf-8"))

    def one(work):
        name, seat = work
        folder, tasks = out / "seats" / f"{name}-{seat}", briefs[key[name]["brief"]]["task"]
        if not (folder / "judgment.json").exists():
            shutil.rmtree(str(folder), ignore_errors=True)
            shutil.copytree(str(out / "blind" / name), str(folder))
            task = tasks.get(key[name]["screen"]) or "Someone builds an app from these parts."
            words = SEATS[seat].format(task=task) + " Read README.md and do what it says."
            cmd = [program(claude[0]), *claude[1:], "-p", "--model", second if seat == "small" else model, "--effort", effort, "--setting-sources", "project",
                   "--strict-mcp-config", "--no-session-persistence", "--permission-mode", "acceptEdits", "--allowedTools", "Read Write Glob"]
            with (out / "seats" / f"{name}-{seat}.log").open("wb") as log:
                process = start(cmd, cwd=str(folder), stdout=log, stderr=log)
                try:
                    process.communicate(words.encode("utf-8"), timeout=minutes * 60)
                except subprocess.TimeoutExpired:
                    pass
                stop(process)
        try:
            return dict(json.loads((folder / "judgment.json").read_text(encoding="utf-8")), pair=name, seat=seat)
        except (OSError, ValueError):
            print(f"{name} {seat}: no answer", flush=True)
            return None

    with ThreadPoolExecutor(jobs) as pool:
        picks = [pick for pick in pool.map(one, [(name, seat) for name in key for seat in SEATS]) if pick]
    (out / "picks.json").write_text(json.dumps(picks, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return picks


def summary(out, picks, only=()):
    """Open the key: picks and scores by version. A screen a version did not make is a loss with its reason."""
    key = json.loads((out / "blind-key.json").read_text())
    found = json.loads((out / "collected.json").read_text(encoding="utf-8"))
    arms = sorted({one["arm"] for one in found.values()}, reverse=True)
    result = {"pairs": [], "total": {arm: 0 for arm in arms}, "close": [], "lost": [], "no_answer": [], "scores": {}}
    scores = {}
    for name, entry in key.items():
        if only and entry["brief"] not in only:
            continue
        votes, title = {arm: 0 for arm in arms}, f"{entry['brief']}, {entry['screen']}"
        cast = {pick["seat"]: pick for pick in picks if pick["pair"] == name}
        for seat in SEATS:
            if seat not in cast:
                result["no_answer"].append(f"{title}: {seat}")
                continue
            votes[entry[cast[seat]["pick"].strip()[0].upper()]] += 1
            for side in "AB":
                for criterion, row in cast[seat]["scores"].get(side, {}).items():
                    if isinstance(row, dict) and isinstance(row.get("score"), (int, float)):
                        scores.setdefault(criterion, {arm: [] for arm in arms})[entry[side]].append(row["score"])
        result["pairs"].append({"brief": entry["brief"], "screen": entry["screen"], "picks": votes})
        if max(votes.values()) - min(votes.values()) == 1:
            result["close"].append(title)
    for one in found.values():
        for screen, why in one["missing"].items():
            if only and one["brief"] not in only:
                continue
            result["lost"].append({"arm": one["arm"], "brief": one["brief"], "screen": screen, "why": why})
            result["pairs"].append({"brief": one["brief"], "screen": screen,
                                    "picks": {arm: 0 if arm == one["arm"] else len(SEATS) for arm in arms}})
    for pair in result["pairs"]:
        for arm, votes in pair["picks"].items():
            result["total"][arm] += votes
    result["scores"] = {criterion: {arm: round(sum(row) / len(row), 2) for arm, row in rows.items() if row}
                        for criterion, rows in scores.items()}
    return result


def shared(trait, one, other):
    """An app can give its font any name, so letters of the same widths are the same typeface too."""
    a, b = one.get("letters"), other.get("letters")
    if trait == "typeface" and a and b and a.keys() == b.keys() and all(abs(a[letter] - b[letter]) < 3 for letter in a):
        return True
    return bool(one[trait]) and str(one[trait]).lower() == str(other[trait]).lower()


def alike(apps):
    """Every two apps that share more than one of typeface, accent and corner."""
    lines, names = [], sorted(apps)
    for i, one in enumerate(names):
        for other in names[i + 1:]:
            traits = [trait for trait in ("typeface", "accent", "corner") if shared(trait, apps[one], apps[other])]
            if len(traits) > 1:
                lines.append(f"{one} and {other}: {', '.join(traits)}")
    return lines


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
    look_at = steps.add_parser("collect", help="Photograph, check and count every finished screen")
    look_at.add_argument("--out", type=Path, required=True)
    look_at.add_argument("--jobs", type=int, default=4)
    mix = steps.add_parser("pairs", help="Put both versions of each screen side by side, unnamed")
    mix.add_argument("--out", type=Path, required=True)
    mix.add_argument("--seed", type=int, required=True)
    ask = steps.add_parser("judge", help="Ask three seats about each pair")
    ask.add_argument("--out", type=Path, required=True)
    ask.add_argument("--model", required=True)
    ask.add_argument("--second", required=True, metavar="MODEL", help="Another model for one seat of the three")
    ask.add_argument("--jobs", type=int, default=4)
    tell = steps.add_parser("summary", help="Open the key and count")
    tell.add_argument("--out", type=Path, required=True)
    tell.add_argument("--only", nargs="+", default=[], metavar="BRIEF")
    args = parser.parse_args()
    if args.step == "prepare":
        key = prepare(load_briefs(args.briefs), dict(a.split("=", 1) for a in args.arm), args.out.resolve(), args.seed)
        print(f"{len(key)} runs in {args.out}")
        return 0
    out = args.out.resolve()
    if args.step == "collect":
        found = collect(out, args.jobs)
        silent = [f"{name} {screen} {case}" for name, one in found.items() for screen, cases in one["audit"].items()
                  for case, count in cases.items() if count is None]
        print(f"{len(found)} runs in {out / 'collected.json'}" + "".join(f"\nNOT CHECKED: {line}" for line in silent))
        return 3 if silent else 0
    if args.step == "pairs":
        blind = pairs(out, args.seed)
        if not json.loads((out / "blind-key.json").read_text()):
            print("No pair. A pair is one screen that exactly two versions made.", file=sys.stderr)
            return 3
        print(blind)
        return 0
    if args.step == "judge":
        picks = judge(out, args.model, args.second, args.jobs)
        return 0 if len(picks) == len(SEATS) * len(json.loads((out / "blind-key.json").read_text())) else 3
    if args.step == "summary":
        print(json.dumps(summary(out, json.loads((out / "picks.json").read_text(encoding="utf-8")), args.only), indent=1, ensure_ascii=False))
        return 0
    run(out, args.model, args.jobs, args.effort, only=args.only)
    left = [n for n in json.loads((out / "key.json").read_text()) if not (out / n / "usage.json").exists()]
    return 3 if left and not args.only else 0


if __name__ == "__main__":
    sys.exit(main())
