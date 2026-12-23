"""Count the type sizes, colors, corners and spacing that a set of HTML screens really uses.

The numbers are counts, not a grade. They show drift between screens and values nobody chose.
Runs an installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys

import console
import design_tokens
import preview_sizes


SCRIPT = Path(__file__).with_name("style_census.js")
KINDS = ("sizes", "weights", "families", "ink", "surfaces", "corners", "shadows", "spacing")
OUTSIDE = 5      # percent of all uses. From here on the token file misses something these screens rely on


def measure(files, size=(390, 844), dark=False):
    """Return one report for each file, by name. A frame that stayed silent is None."""
    names = [path.stem if [p.stem for p in files].count(path.stem) == 1 else str(path) for path in files]
    previews = [(name, path.read_text(encoding="utf-8-sig")) for name, path in zip(names, files)]
    before, preview_sizes.AUDIT_SCRIPT = preview_sizes.AUDIT_SCRIPT, SCRIPT
    try:
        page = preview_sizes.comparison(previews, (size,), dark=dark)
    finally:
        preview_sizes.AUDIT_SCRIPT = before
    window = (len(files) * (size[0] + 42) + 60, size[1] + 136)
    reports, _, _ = preview_sizes.render(preview_sizes.find_browser(), console.late(page), window, len(files), None)
    return {name: reports.get(f"frame-{i}") for i, name in enumerate(names, 1)}


def drawn(report):
    """True when the screen really showed something and its own code did not fail."""
    return bool(report and report.get("letters") and not report.get("error"))


def chosen(tokens):
    """The values a token file allows, by kind. A kind the file does not cover is left out."""
    allowed = {kind: set() for kind in ("color", "size", "weight", "family", "corner", "spacing")}
    colors = {t.value for t in tokens.values() if t.type == "color"}
    solid = {c for c in colors if len(c) == 7}
    # A partly transparent token shows up on the screen as its mix with what lies under it.
    allowed["color"] = solid | {design_tokens.over(c, under) for c in colors - solid for under in solid}
    for name, token in tokens.items():
        if token.type == "typography":
            allowed["size"].add(token.value.get("fontSize"))
            allowed["weight"].add(token.value.get("fontWeight"))
            allowed["family"].update(token.value.get("fontFamily", []))
        elif token.type == "fontWeight":
            allowed["weight"].add(token.value)
        elif token.type == "fontFamily":
            allowed["family"].update(token.value)
        elif token.type == "dimension":
            for kind, words in (("corner", "radius|round|corner"), ("spacing", "spac|gap|inset"), ("size", "font|text|type")):
                if re.search(words, name, re.I):
                    allowed[kind].add(token.value)
                    break
    return {kind: values - {None} for kind, values in allowed.items() if values - {None}}


def is_chosen(kind, value, allowed):
    if kind == "color":
        want = design_tokens.channels(value)
        return any(all(abs(a - b) < 1.5 / 255 for a, b in zip(want, design_tokens.channels(c))) for c in allowed)
    if kind == "family":
        return value.lower() in {name.lower() for name in allowed}
    if kind == "corner" and value == "full":      # a circle, whatever its size
        return True
    return any(abs(float(str(value).replace("px", "")) - v) < 0.05 for v in allowed)


def outside(reports, tokens):
    """Values that are not in the tokens, by kind, their share of all uses in percent, and how often and where each is used."""
    allowed, uses, strays = chosen(tokens), 0, {}
    found = {kind: Counter() for kind in allowed}
    kinds = {"sizes": "size", "weights": "weight", "families": "family", "ink": "color", "surfaces": "color",
             "corners": "corner", "spacing": "spacing"}
    for name, report in reports.items():
        for source, kind in kinds.items():
            if kind not in allowed or not drawn(report):
                continue
            for value, row in report[source].items():
                uses += row["uses"]
                if not is_chosen(kind, value, allowed[kind]):
                    found[kind][value] += row["uses"]
                    strays.setdefault((kind, value), f"{row['where']} on {name}")
    share = round(100 * sum(sum(c.values()) for c in found.values()) / uses, 1) if uses else 0
    ranked = sorted(((found[kind][value], kind, value, where) for (kind, value), where in strays.items()), key=lambda one: -one[0])
    return {kind: [value for value, _ in c.most_common()] for kind, c in found.items()}, share, ranked


def findings(reports, tokens=None):
    """Merge the screens. Lists run from most used to least, except sizes and weights (large to small) and spacing."""
    shown = [r for r in reports.values() if drawn(r)]
    total = {kind: Counter() for kind in KINDS}
    for report in shown:
        for kind in KINDS:
            for value, row in report[kind].items():
                total[kind][value] += row["count"]
    found = {kind: [value for value, _ in total[kind].most_common()] for kind in KINDS}
    for kind in ("sizes", "weights"):
        found[kind] = sorted(map(float, found[kind]), reverse=True)
    found["spacing"] = sorted(map(float, found["spacing"]))
    usual = float(total["sizes"].most_common(1)[0][0]) if shown else 0
    found["jump"] = round(found["sizes"][0] / usual, 2) if usual else 0
    areas = Counter()
    for report in shown:
        for color, share in report["areas"].items():
            areas[color] += share / len(shown)
    found["areas"] = [(color, round(share, 1)) for color, share in areas.most_common()]
    if tokens is not None:
        found["outside"], found["share"], _ = outside(reports, tokens)
    return found


def describe(reports, tokens=None):
    """Plain text, and how many screens could not be counted."""
    lines, found = [], findings(reports)
    silent = {name: r for name, r in reports.items() if not drawn(r)}
    for name, report in silent.items():
        why = "The screen did not report back." if not report else report.get("error") or "Nothing was drawn."
        lines.append(f"{name}: NOT CHECKED. {why}")
    if len(silent) < len(reports):
        def row(label, values, more=""):
            shown = ", ".join(str(int(v) if isinstance(v, float) and v.is_integer() else v) for v in values[:12])
            lines.append(f"{label:<13}{len(values):>3}   {shown}{', …' if len(values) > 12 else ''}{more}")
        lines.append(f"{len(reports) - len(silent)} screens counted. These are counts, not a grade.")
        row("Text sizes", found["sizes"], f"   (largest is {found['jump']:g} times the usual size)")
        row("Weights", found["weights"])
        row("Typefaces", found["families"])
        row("Text colors", found["ink"])
        row("Surfaces", found["surfaces"])
        row("First screen", [f"{color} {share:g}%" for color, share in found["areas"] if share >= 1])
        row("Corners", found["corners"])
        row("Shadows", found["shadows"][:3])
        row("Spacing", found["spacing"])
        once = [f"{kind[:-1] if kind.endswith('s') else kind} {value} at {row_['where']} on {name}"
                for name, report in reports.items() if drawn(report)
                for kind in ("sizes", "ink", "corners") for value, row_ in report[kind].items()
                if sum(value in r[kind] for r in reports.values() if drawn(r)) == 1 and len(reports) - len(silent) > 1]
        if once:
            lines += ["Used on one screen only:"] + [f"  {line}" for line in once[:16]]
            lines += [f"  … and {len(once) - 16} more. --json lists them all."] if len(once) > 16 else []
        if tokens is not None:
            kinds, share, strays = outside(reports, tokens)
            lines.append(f"Outside the token file: {share:g}% of uses" + (f". Keep it under {OUTSIDE}%: a value that "
                         "repeats gets a token, the rest move to the nearest one" if share >= OUTSIDE else ""))
            lines += [f"  {kind} {value}, {uses} use{'s' * (uses > 1)}, at {where}" for uses, kind, value, where in strays]
            left = [kind for kind in ("color", "size", "weight", "family", "corner", "spacing") if kind not in kinds]
            lines += [f"  Not compared, the file has none: {', '.join(left)}"] if left else []
    return "\n".join(lines), len(silent)


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("screens", type=Path, nargs="+", help="Trusted UTF-8 HTML with inline assets")
    parser.add_argument("--size", type=preview_sizes.parse_sizes, default=((390, 844),), metavar="WxH")
    parser.add_argument("--dark", action="store_true", help="Count the prefers-color-scheme: dark version")
    parser.add_argument("--tokens", type=Path, metavar="FILE", help="Also list the values that are not in this token file")
    parser.add_argument("--json", type=Path, metavar="FILE", help="Save every count, with one place where each value is used")
    args = parser.parse_args()
    if any(path.suffix.lower() not in {".html", ".htm"} for path in args.screens):
        parser.error("Use HTML files.")
    if args.json and (args.json.suffix.lower() != ".json" or (args.tokens and args.json.resolve() == args.tokens.resolve())):
        parser.error("Use a .json path for --json that is not the token file.")
    if not preview_sizes.find_browser():
        print("No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER.", file=sys.stderr)
        return 3
    try:
        tokens = design_tokens.load(args.tokens) if args.tokens else None
        reports = measure(args.screens, args.size[0], args.dark)
        text, missing = describe(reports, tokens)
        if args.json:
            args.json.write_text(json.dumps({"findings": findings(reports, tokens), "screens": reports}, indent=1, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
    except subprocess.TimeoutExpired as exc:
        print(f"The browser did not finish: {exc}", file=sys.stderr)
        return 3
    except (OSError, UnicodeError, design_tokens.TokenError) as exc:
        parser.error(str(exc))
    print(text)
    return 3 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
