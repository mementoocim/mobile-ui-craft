"""Check that the first screen keeps what its layout note promises, on a small phone and with larger text too.

The words in quotation marks under Together, in the comment that starts with "Layout note", have to be
in view in every case. Then it lists all that the small phone and the larger text lose, words that left
the page altogether, a page that opens scrolled, lines that a bar or an edge cuts lengthwise, amounts that
a screen reader would read out in two parts and controls that look like plain text, and says how much of
the height stays pinned while the rest scrolls. Exit code 1 when the note is not kept or quotes nothing.
Runs an installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
import html
from pathlib import Path
import subprocess
import sys

import console
import preview_sizes


SCRIPT = Path(__file__).with_name("first_screen.js")
CASES = ((390, 844, 1.0), (320, 640, 1.0), (390, 844, 1.5))
NAMES = ("390 × 844", "320 × 640", "Text at 1.5×")
PLACES = ("on 390 × 844", "on 320 × 640", "with text at 1.5×")
PINNED = (33, 40, 40)      # the most, in percent of the height, that pinned parts may take in each case
READ = 15                  # px, the least for words that the layout note counts on
MOST = 12


def sheet(source, dark=False):
    """One page that holds the screen in every case, each with the script that reports what is in view."""
    parts = [preview_sizes.HEADER, preview_sizes.COLLECT]
    before, preview_sizes.AUDIT_SCRIPT = preview_sizes.AUDIT_SCRIPT, SCRIPT
    try:
        for number, (width, height, scale) in enumerate(CASES, 1):
            page = html.escape(preview_sizes.instrument(source, f"frame-{number}", (), scale, dark), quote=True)
            parts.append(f'<iframe id="frame-{number}" width="{width}" height="{height}" sandbox="allow-scripts" srcdoc="{page}"></iframe>')
    finally:
        preview_sizes.AUDIT_SCRIPT = before
    return console.late("".join(parts) + "</body></html>\n")


def measure(page):
    """One report for each case, the usual phone first. A case that stayed silent is None."""
    window = (sum(case[0] for case in CASES) + 120, 900)
    reports, _, _ = preview_sizes.render(preview_sizes.find_browser(), page, window, len(CASES), None)
    return [reports.get(f"frame-{number}") for number in range(1, len(CASES) + 1)]


def drawn(report):
    """True when the page really showed something and its own code did not fail."""
    return bool(report and (report["letters"] or report["controls"]) and not report.get("error"))


def shares(report):
    """How much of each control is in view, in percent. Controls with the same name are told apart by order."""
    found = {}
    for name, share in report["controls"]:
        found.setdefault(name, []).append(share)
    return {(name, i): share for name, row in found.items() for i, share in enumerate(row)}


def cut(usual, other):
    """Controls that are in view on the usual phone and not, or not whole, in the other case: [(name, percent)]."""
    here, there = shares(usual), shares(other)
    return [(name, there.get((name, i), 0)) for (name, i), share in here.items()
            if share >= 50 and there.get((name, i), 0) < min(85, share - 14)]


def lost(usual, other):
    """Names of the controls and texts that were in view and are not any more."""
    left, texts = list(other["texts"]), []
    for text in usual["texts"]:
        if text in left:
            left.remove(text)
        else:
            texts.append(text)
    return [name for name, share in cut(usual, other) if share < 50], texts


def dropped(usual, other):
    """Words of the usual page that are nowhere on the other one, not even below. Those of one part are named together."""
    def tight(text):
        return "".join(text.split())

    there = "".join(tight(word) for part in other["page"] for word in part)
    left = [[word for word in part if tight(word) not in there] for part in usual["page"]]
    return list(dict.fromkeys(" ".join(words).strip(" ,;·") for words in left if words))


def rows(kind, values, width=9):
    shown = [value if len(value) <= 64 else value[:63].rstrip() + "…" for value in values[:MOST]]
    more = [f"{len(values) - MOST} more"] if len(values) > MOST else []
    return [f"  {kind:<{width}}{value}" for value in shown + more]


def promise(reports):
    """What the layout note keeps in view together, said in lines, and whether that holds in every case."""
    kept = reports[0]["together"]
    if kept is None:
        return ["No layout note, so nothing says what has to stay in view."], False
    if not kept:
        return ["The layout note quotes nothing under Together. Quote the words and figures this moment cannot do without."], False
    count = f"{len(kept)} word{'s' * (len(kept) > 1)} {'and figures' if len(kept) > 1 else 'or figure'}"
    out = [f"  {name:<14}{words}" for name, report in zip(NAMES, reports) for words, state, _ in report["together"] if state == "below"]
    gone, small = [], []
    for row in zip(*(report["together"] for report in reports)):
        words, size, phone = row[0][0], row[0][2], row[1][2]
        where = [place for place, (_, state, _) in zip(PLACES, row) if state == "nowhere"]
        if where:
            gone.append(f"  {words}" + (", " + " and ".join(where) if len(where) < len(row) else ""))
        if size and size < READ:
            small.append(f"  {f'{size:g} px':<14}{words}")
        elif phone and phone < READ:
            small.append(f"  {f'{phone:g} px':<14}{words}, {PLACES[1]}")
    lines = [f"The layout note keeps {count} in view together. Out of view"] + out if out else []
    lines += ["Nowhere on the page in these words. Put them there, or quote what the screen says", *dict.fromkeys(gone)] if gone else []
    lines += [f"Under {READ} px, though the note counts on it"] + small if small else []
    return lines or [f"What the layout note promises is in view together in all three cases: {count}."], not lines


def describe(reports):
    """Plain text, and how many cases could not be checked."""
    lines, missing = [], 0
    for name, report in zip(NAMES, reports):
        if not drawn(report):
            missing += 1
            why = "It did not report back." if not report else report.get("error") or "Nothing was drawn."
            lines.append(f"{name}: NOT CHECKED. {why}")
    if missing:
        return "\n".join(lines), missing
    usual = reports[0]
    lines += promise(reports)[0]
    lines.append(f"{NAMES[0]} shows {sum(share >= 50 for _, share in usual['controls'])} controls and {len(usual['texts'])} other texts.")
    for name, other in zip(NAMES[1:], reports[1:]):
        controls = [f"{label}, {share}% in view" if share else label for label, share in cut(usual, other)]
        texts = lost(usual, other)[1]
        lines.append(f"{name} loses" if controls or texts else f"{name} keeps everything.")
        lines += rows("control", controls) + rows("text", texts)
    gone = [row for name, other in zip(NAMES[1:], reports[1:]) for row in rows(name, dropped(usual, other), 14)]
    if gone:
        lines += ["Gone from the page, unless a tap opens it"] + gone
    opens = [f"{report['opens']} px {where}" for report, where in zip(reports, PLACES) if report["opens"] > 8]
    if opens:
        lines.append(f"Opens scrolled down, {', '.join(opens)}. What stands above is out of view")
    held = [(report["pinned"], where, most) for report, where, most in zip(reports, PLACES, PINNED) if report["pinned"]]
    if held:
        said = [f"{share}% {where}" for share, where, _ in held]
        lines.append("Pinned parts take " + ", ".join(said).replace("% ", "% of the height ", 1))
    if any(share > most for share, _, most in held):
        lines.append("  Too much. At most {}, {} and {}%, a keypad not counted.".format(*PINNED))
    sliced = [f"  {name:<14}{text}" for name, report in zip(NAMES, reports) for text in report["cut"]]
    if sliced:
        lines += ["Cut lengthwise by an edge or a bar"] + sliced[:MOST]
    if usual["apart"]:
        lines += ["Read out in two parts. Keep an amount in one run of text"] + rows("amount", usual["apart"])
    if usual["loose"]:
        lines += ["Marks that stand somewhere else in each row. Put them on one line at the edge"]
        lines += [f"  {mark} at {places} places in {rows} rows, from {words}" for mark, words, places, rows in usual["loose"]]
    if usual["plain"]:
        lines += ["Can be tapped, but looks like plain text"] + rows("control", usual["plain"])
    return "\n".join(lines), 0


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("page", type=Path, nargs="+", help="Trusted UTF-8 HTML with inline assets")
    parser.add_argument("--dark", action="store_true", help="Check the prefers-color-scheme: dark version")
    args = parser.parse_args()
    for page in args.page:
        if not page.is_file():
            parser.error(f"{page} does not exist")
    if not preview_sizes.find_browser():
        print("NOT CHECKED. No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER, or compare the first "
              "screens by eye.", file=sys.stderr)
        return 3
    codes = []
    for page in args.page:
        try:
            reports = measure(sheet(page.read_text(encoding="utf-8-sig"), args.dark))
            text, missing = describe(reports)
        except UnicodeError as exc:
            parser.error(str(exc))
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"NOT CHECKED. The browser did not finish: {exc}", file=sys.stderr)
            return 3
        print(f"{page.name}\n{text}" if len(args.page) > 1 else text)
        codes.append(3 if missing else 0 if promise(reports)[1] else 1)
    return max(codes)


if __name__ == "__main__":
    sys.exit(main())
