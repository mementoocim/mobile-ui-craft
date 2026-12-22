"""Count the type sizes, colors, corners and spacing that a set of HTML screens really uses.

The numbers are counts, not a grade. They show drift between screens and values nobody chose.
Runs an installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

import preview_sizes


SCRIPT = Path(__file__).with_name("style_census.js")
KINDS = ("sizes", "weights", "families", "ink", "surfaces", "corners", "shadows", "spacing")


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
    reports, _, _ = preview_sizes.render(preview_sizes.find_browser(), page, window, len(files), None)
    return {name: reports.get(f"frame-{i}") for i, name in enumerate(names, 1)}


def drawn(report):
    """True when the screen really showed something and its own code did not fail."""
    return bool(report and report.get("letters") and not report.get("error"))


def findings(reports):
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
    return found


def describe(reports):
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
    return "\n".join(lines), len(silent)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("screens", type=Path, nargs="+", help="Trusted UTF-8 HTML with inline assets")
    parser.add_argument("--size", type=preview_sizes.parse_sizes, default=((390, 844),), metavar="WxH")
    parser.add_argument("--dark", action="store_true", help="Count the prefers-color-scheme: dark version")
    parser.add_argument("--json", type=Path, metavar="FILE", help="Save every count, with one place where each value is used")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if any(path.suffix.lower() not in {".html", ".htm"} for path in args.screens):
        parser.error("Use HTML files.")
    if not preview_sizes.find_browser():
        print("No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER.", file=sys.stderr)
        return 3
    try:
        reports = measure(args.screens, args.size[0], args.dark)
        text, missing = describe(reports)
        if args.json:
            args.json.write_text(json.dumps({"findings": findings(reports), "screens": reports}, indent=1, ensure_ascii=False) + "\n",
                                 encoding="utf-8")
    except subprocess.TimeoutExpired as exc:
        print(f"The browser did not finish: {exc}", file=sys.stderr)
        return 3
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    print(text)
    return 3 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
