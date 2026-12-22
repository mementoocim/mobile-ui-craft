"""Keep a design scorecard honest, name its verdict, and compare two cards.

A person or an agent looks at the pictures and gives each criterion 0 to 4. This script
never judges. It asks for evidence, and the weakest part decides the verdict, not an average.
Python 3.8+, no extra package.
"""

import argparse
import json
from pathlib import Path
import sys

import console


CRITERIA = {
    "looks": ("first_read", "composition", "type", "color", "identity", "finish"),
    "works": ("task", "states", "pressure"),
    "system": ("system",),
    "everyone": ("legible", "nonvisual"),
}
GROUPS = {"looks": "Looks", "works": "Works", "system": "Holds together", "everyone": "For everyone"}
LABELS = {
    "first_read": "First read", "composition": "Composition", "type": "Type and numbers", "color": "Color",
    "identity": "Identity", "finish": "Finish", "task": "Task", "states": "States", "pressure": "Pressure",
    "system": "System", "legible": "Legible and reachable", "nonvisual": "Understood without seeing",
}
FIELDS = ("score", "see", "where", "fix", "beside")
JUDGES = ("fresh", "self")


def blank(screen, judge):
    """An empty card. A score that stays null counts as not checked."""
    return {
        "screen": screen,
        "judge": judge,
        "pictures": [],
        "blockers": [],
        "scores": {name: {"score": None, "see": "", "where": "", "fix": "", "beside": ""} for name in LABELS},
    }


def said(value):
    return isinstance(value, str) and bool(value.strip())


def sentences(value):
    return isinstance(value, list) and all(said(item) for item in value)


def problems(card):
    """What keeps this card from being evidence, one line each."""
    found = []
    if not said(card.get("screen")):
        found.append("screen: name the screen")
    if card.get("judge") not in JUDGES:
        found.append("judge: fresh or self")
    if not sentences(card.get("pictures")) or not card["pictures"]:
        found.append("pictures: list the pictures that were looked at")
    if not sentences(card.get("blockers", [])):
        found.append("blockers: a list of sentences")
    scores = card.get("scores")
    if not isinstance(scores, dict):
        return found + ["scores: missing"]
    found += [f"{name}: not one of the twelve criteria" for name in scores if name not in LABELS]
    for name in LABELS:
        if name not in scores:
            found.append(f"{name}: missing")
            continue
        entry = scores[name]
        if not isinstance(entry, dict) or "score" not in entry:
            found.append(f"{name}: needs score, see, where, fix and beside")
            continue
        score = entry["score"]
        if score is None:
            continue
        if isinstance(score, bool) or score not in range(5) or not isinstance(score, int):
            found.append(f"{name}: a score is 0, 1, 2, 3 or 4, or null when it was not checked")
            continue
        if not said(entry.get("see")) or not said(entry.get("where")):
            found.append(f"{name}: say what is visible and where")
        if score < 3 and not said(entry.get("fix")):
            found.append(f"{name}: a score under 3 needs a fix")
        if score == 4 and not said(entry.get("beside")):
            found.append(f"{name}: a 4 needs the finished app it stands beside")
    return found


def verdict(card):
    """Return the verdict and what holds it back from the next one."""
    score = {name: entry["score"] for name, entry in card["scores"].items()}
    low = lambda names, floor: [f"{n} is {score[n]}" for n in names if score[n] is not None and score[n] < floor]
    stopped = [f"blocker: {text}" for text in card.get("blockers", [])] + low(LABELS, 2)
    if stopped:
        return "Not ready", stopped
    held = low(CRITERIA["looks"], 3) + [f"{name} was not checked" for name in LABELS if score[name] is None]
    if held:
        return "Works", held
    held = low(LABELS, 3)
    fours = [name for name in CRITERIA["looks"] if score[name] == 4]
    if len(fours) < 2:
        held.append(f"{len(fours) or 'none'} of the six looks is 4, and it needs two")
    if not {"first_read", "identity"} & set(fours):
        held.append("neither first_read nor identity is 4")
    if card["judge"] != "fresh":
        held.append("scored by its maker")
    return ("Strong", held) if held else ("Premium", [])


def shown(score):
    return "–" if score is None else str(score)


def table(card):
    """The card as text: every score with its evidence, a subtotal for each group, the verdict."""
    lines = [f"{card['screen']}, {'scored by a fresh reviewer' if card['judge'] == 'fresh' else 'self-scored'}"]
    for group, names in CRITERIA.items():
        given = [card["scores"][name]["score"] for name in names if card["scores"][name]["score"] is not None]
        lines += ["", f"{GROUPS[group]:<29}{sum(given)} of {4 * len(given)}" if given else f"{GROUPS[group]:<29}not checked"]
        for name in names:
            entry = card["scores"][name]
            if entry["score"] is None:
                lines.append(f"  {LABELS[name]:<27}–  not checked")
                continue
            lines.append(f"  {LABELS[name]:<27}{entry['score']}  {entry['see'].strip()} ({entry['where'].strip()})")
            if said(entry.get("fix")):
                lines.append(f"{'':<32}Fix: {entry['fix'].strip()}")
            if entry["score"] == 4:
                lines.append(f"{'':<32}Beside: {entry['beside'].strip()}")
    name, reasons = verdict(card)
    lines += ["", f"Verdict: {name}"] + [f"  {reason}" for reason in reasons]
    return "\n".join(lines)


def compare(before, after):
    """Both cards line by line. To choose between two versions, show the pair to someone instead."""
    (old, _), (new, _) = verdict(before), verdict(after)
    lines = [f"{before['screen']}: {old} → {new}"]
    if before["judge"] != after["judge"]:
        lines.append("One card is self-scored and the other is not, so the numbers do not compare well.")
    was, now = before.get("blockers", []), after.get("blockers", [])
    lines += [f"  Gone: {text}" for text in was if text not in now]
    lines += [f"  Blocker: {text}" for text in now]
    lines.append("")
    for name, label in LABELS.items():
        first, second = before["scores"][name]["score"], after["scores"][name]["score"]
        change = "" if None in (first, second) or first == second else f"  {second - first:+d}"
        lines.append(f"  {label:<27}{shown(first)} → {shown(second)}{change}")
    return "\n".join(lines)


def load(path):
    """Read a card, or stop with one line that names the file."""
    try:
        card = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        print(f"{path}: {error.strerror if isinstance(error, OSError) else 'not valid JSON'}", file=sys.stderr)
        sys.exit(2)
    if not isinstance(card, dict):
        print(f"{path}: not a scorecard", file=sys.stderr)
        sys.exit(2)
    return card


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = parser.add_subparsers(dest="step", required=True)
    new = steps.add_parser("new", help="Write a blank card")
    new.add_argument("card", type=Path)
    new.add_argument("--screen", required=True)
    new.add_argument("--judge", required=True, choices=JUDGES, help="fresh: someone who did not make the screen")
    check = steps.add_parser("check", help="Ask for missing evidence, then print the card and its verdict")
    check.add_argument("card", type=Path)
    both = steps.add_parser("compare", help="Show what changed between two cards")
    both.add_argument("before", type=Path)
    both.add_argument("after", type=Path)
    args = parser.parse_args()

    if args.step == "new":
        if args.card.exists():
            parser.error(f"{args.card} exists. Choose another name")
        args.card.write_text(json.dumps(blank(args.screen, args.judge), indent=1, ensure_ascii=False) + "\n",
                             encoding="utf-8")
        print(f"Wrote {args.card}")
        return 0
    paths = [args.card] if args.step == "check" else [args.before, args.after]
    cards = [load(path) for path in paths]
    missing = [f"{path.name}: {line}" if len(paths) > 1 else line for path, card in zip(paths, cards) for line in problems(card)]
    if missing:
        print("The card is not finished, so it has no verdict.\n  " + "\n  ".join(missing))
        return 1
    print(table(cards[0]) if args.step == "check" else compare(*cards))
    return 0


if __name__ == "__main__":
    sys.exit(main())
