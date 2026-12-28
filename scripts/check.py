"""Check that finished screens hold, in one picture: a small phone, the usual one, larger text, dark, and after a tap.

Takes HTML pages, opened as they are with the files next to them, or the folder of an app's exported
web build with a --route for each screen. FAULTS are what someone cannot read, reach or use. They end
with exit code 1. What is only worth a look is listed under them, for you to decide. A dark view is
added when a page or its style sheet asks for the color scheme. No faults says nothing about how a
screen looks.
Runs an installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import html
from pathlib import Path
import re
import subprocess
import sys
import threading
from urllib.parse import quote, unquote

import capture_app
import console
import first_screen
import preview_sizes


PHONE, SMALL = (390, 844), (320, 640)
LEAST, COMFORT = 28, 44        # px. Apple's smallest control and its usual one
TINY = 10                      # px. The labels under a tab bar are this small, nothing is smaller
BARS = 40                      # percent of the height that may stay in place while the rest scrolls
MOST = 20                      # lines for one page
EVERY = 9999                   # findings a page may report. Harmful and harmless ones are told apart here, not there
ACROSS = 2                     # screens in one picture
STYLE = """
body{display:block;padding:12px}
section{display:flex;gap:16px;align-items:flex-start;margin-bottom:16px}
figure{border:0;border-radius:0;flex:none}
figcaption{padding:4px 8px}
"""
TIMES = re.compile(r"\d{1,2}:\d{2}")


def views(taps=(), dark=False, scale=1.5, also=()):
    """Name, size and settings of each frame of one screen. The usual phone comes second."""
    rows = [("small phone", SMALL, {}), ("phone", PHONE, {}), (f"text at {scale:g}×", PHONE, {"textScale": scale})]
    rows += [("dark", PHONE, {"dark": True})] * dark + [(f"{w} × {h}", (w, h), {}) for w, h in also]
    return rows + [(f"after {tap}", PHONE, {"taps": taps[:n]}) for n, tap in enumerate(taps, 1)]


def asks(folder, page, source, kinds=(".css", ".js")):
    """True when the page, or a file of these kinds that it loads from its own folder, asks for the color scheme."""
    for address in re.findall(r"<(?:link|script)\b[^>]*?\b(?:href|src)\s*=\s*[\"']?([^\"'\s>?#]+)", source, re.I):
        file = (folder if address[0] == "/" else page.parent) / unquote(address.lstrip("/"))
        if file.suffix.lower() in kinds and file.is_file():
            source += file.read_text(encoding="utf-8", errors="replace")
    return bool(re.search(r"prefers-color-scheme|light-dark\(", source, re.I))


def names(source, selector):
    """True when this page has the id, the classes and the attributes in the selector, or a script in it that makes them."""
    selector = re.sub(r":[\w-]+(\([^()]*\))?|=[^\]]*", "", selector)
    marks = [rf"\bid\s*=\s*[\"'`]?{one}(?![\w-])" for one in re.findall(r"#([\w-]+)", selector)]
    marks += [rf"(?<![\w-]){one}(?![\w-])" for one in re.findall(r"[.\[]([\w-]+)", selector)]
    return bool(marks) and all(re.search(mark, source) for mark in marks)


def harms(kind, detail):
    """True when someone cannot read, reach or use the part. The rest is a decision the designer may take."""
    if kind == "small-target":
        return min(map(int, re.findall(r"\d+", detail))) < LEAST
    if kind == "tiny-text":
        return float(detail[:-2]) < TINY
    if kind == "truncated":
        return "number" in detail
    if kind == "other-name":
        return "leaves" in detail
    return kind != "emoji"


def short(name):
    return name if len(name) <= 52 else name[:51].rstrip() + "…"


def told(names, most=4):
    shown = list(dict.fromkeys(names))
    return ", ".join(shown[:most]) + (f" and {len(shown) - most} more" if len(shown) > most else "")


def parted(kind, detail):
    """What was measured on this one part, and what is wrong with it and others like it."""
    if kind in ("small-target", "tiny-text", "collision"):
        return detail, ""
    if kind == "low-contrast":
        return tuple(detail.split(", ", 1))
    if kind == "other-name":
        shown, reason = detail.rsplit(" and ", 1)
        return shown, "and " + reason
    return "", "breaks inside the word" if kind == "broken-word" else detail


def grouped(faults, rows):
    """One line for the parts that have the same fault in the same views."""
    lines = {}
    for (kind, part), (detail, where) in faults.items():
        own, reason = parted(kind, detail)
        where = "every view" if len(where) == len(rows) else ", ".join(where)
        lines.setdefault((kind, reason, where), []).append(f"{short(part)} {own}".strip())
    return [f"  {kind:<15} {told(parts)} {reason}".rstrip() + f" ({where})" for (kind, reason, where), parts in lines.items()]


def lost(usual, other):
    """Words of the usual phone that are nowhere on the page in the other view. A clock that has moved on is not lost."""
    still = {**other, "page": [[TIMES.sub("0:00", word) for word in part] for part in other["page"]]}
    return first_screen.dropped({**usual, "page": [[TIMES.sub("0:00", word) for word in part] for part in usual["page"]]}, still)


def judge(rows, reports):
    """Faults as {(kind, part): (detail, views)}, and lines that are worth a look."""
    faults, look = {}, {}

    def add(kind, part, detail, view):
        where = faults.setdefault((kind, part), (detail, []))[1]
        if view not in where:
            where.append(view)
    for (view, *_), report in zip(rows, reports):
        for one in report["findings"]:
            if harms(one["kind"], one["detail"]):
                kind = "number" if one["kind"] == "truncated" else one["kind"]
                add(kind, one["detail"] if kind == "script-error" else one["where"], "" if kind == "script-error" else one["detail"], view)
            else:
                look.setdefault(one["kind"], []).append(one)
    first = [(view, report["first"]) for (view, *_), report in zip(rows, reports) if report.get("first")]
    usual = dict(first).get("phone")
    lines = []
    if "small-target" in look:
        lines.append(f"Under {COMFORT} px to tap: {told(short(one['where']) + ' ' + one['detail'] for one in look['small-target'])}")
    if "truncated" in look:
        lines.append(f"Ends in three dots: {told(short(one['where']) for one in look['truncated'])}")
    if "tiny-text" in look:
        lines.append(f"Under 11 px: {told(short(one['where']) for one in look['tiny-text'])}")
    if "other-name" in look:
        pairs = (re.search("“.*”", one["detail"])[0] + " as " + re.search("“.*”", one["where"])[0] for one in look["other-name"])
        lines.append(f"Spoken in longer words than shown, which other audits count as a fault: {told(pairs)}")
    if "emoji" in look:
        lines.append(f"Emoji as part of the interface: {told(short(one['where']) for one in look['emoji'])}")
    gone = {}
    for view, report in first:
        for words in lost(usual, report) if usual and view != "phone" else ():
            gone.setdefault(words, []).append(view)
    for where in dict.fromkeys(map(tuple, gone.values())):
        lines.append(f"On the phone, but not on {' or '.join(where)}: {told(short(words) for words, places in gone.items() if tuple(places) == where)}")
    held = [f"{report['pinned']}% on {view}" for view, report in first if (report["pinned"] or 0) > BARS]
    if held:
        lines.append(f"Bars keep much of the height: {', '.join(held)}")
    opens = [f"{report['opens']} px on {view}" for view, report in first if report["opens"] > 8]
    if opens:
        lines.append(f"Opens scrolled down: {', '.join(opens)}")
    if usual and usual["cut"]:
        lines.append(f"An edge or a bar runs through: {told(map(short, usual['cut']))}")
    if usual and usual["apart"]:
        lines.append(f"A screen reader stops inside the amount: {told(usual['apart'])}")
    if usual and usual["loose"]:
        lines += [f"{mark[0].upper()}{mark[1:]} stands at {places} places in {count} rows, from “{words}”" for mark, words, places, count in usual["loose"][:2]]
    plain = [words for words in (usual or {}).get("plain", ()) if len(words) > 2]      # the keys of a keypad are plain everywhere
    if plain:
        lines.append(f"Can be tapped, but looks like plain text: {told(map(short, plain))}")
    return faults, lines


def describe(name, rows, reports, servers, own):
    """The lines about one screen, how many faults it has and whether every view was checked."""
    notes = {note for server in servers for note in server.notes}
    heard = [bool(report) and "audit-failed" not in report["counts"] for report in reports]
    faults, look = judge([row for row, there in zip(rows, heard) if there], [report for report, there in zip(reports, heard) if there])
    away = {}
    for (view, *_), server in zip(rows, servers):
        for one in capture_app.unloaded([server]):
            away.setdefault(one, []).append(view)
    if away and own:
        faults.pop(("script-error", console.UNNAMED), None)
        faults.update({("not-loaded", one): ("is not there" if one[0] == "/" else "is another computer. Save the file next to the page", where) for one, where in away.items()})
    else:
        for title, some in (("Not in the build", [one for one in away if one[0] == "/"]), ("Not loaded, because the app is shown offline", [one for one in away if one[0] != "/"])):
            look += [f"{title}: {told(some)}"] * bool(some)
    changed = [note[8:] for note in sorted(notes) if note.startswith("changed ")]
    if changed:
        look.append(f"Changed after it was measured. It first said: {told(changed)}")
    untapped = [part for kind, part in faults if kind == "script-error" and part.startswith("Nothing to tap at ")]
    found = grouped(faults, rows)
    lines = [f"{name}  FAULTS"] if faults else [f"{name}  No faults in {', '.join(view for view, *_ in rows)}"]
    if not all(heard):
        why = ("It draws on a canvas, where nothing can be measured or tapped. Use the project's screenshot tests or a simulator." if "canvas" in notes
               else "It showed no text. Give a slow screen --wait and the seconds it needs." if "empty" in notes else "It never stood still.")
        lines = [f"{name}  NOT CHECKED in {', '.join(view for (view, *_), there in zip(rows, heard) if not there)}. {why}",
                 *(f"  The page said: {note[6:]}" for note in sorted(notes) if note.startswith("error "))] + ["  FAULTS"] * bool(faults)
    lines += found[:MOST] + [f"  and {len(found) - MOST} lines more"] * (len(found) > MOST)
    return lines + ["  Worth a look, your call"] * bool(look) + [f"    {line}" for line in look], len(faults), all(heard) and not untapped


def sheet(screens):
    """One row for each screen: (name, rows, addresses, first frame)."""
    page = [preview_sizes.HEADER.replace("frame-src about:;", "frame-src http://127.0.0.1:*;", 1).replace("</style></head>", STYLE + "</style></head>", 1),
            preview_sizes.COLLECT]
    for name, rows, addresses, first in screens:
        page.append("<section>")
        for number, ((view, (width, height), _), address) in enumerate(zip(rows, addresses), first):
            label = html.escape(f"{name} · {view}", quote=True)
            page.append(f'<figure><figcaption>{label}</figcaption><iframe id="frame-{number}" title="{label}" width="{width}" height="{height}" '
                        f'src="{html.escape(address, quote=True)}"></iframe></figure>')
        page.append("</section>\n")
    return "".join(page) + "</body></html>\n"


def run(targets, own, args, capture):
    """Open these screens in every view at once. A target is (name, folder, address in it, views). Returns what to say and the exit code."""
    servers, screens, count = [], [], 0
    try:
        for name, folder, route, rows in targets:
            mine = []
            for number, (_, _, settings) in enumerate(rows, count + 1):
                first = not settings.get("taps") and not settings.get("dark")
                mine.append(capture_app.serve(folder, {"frame": f"frame-{number}", "network": args.network, "wait": args.wait, "first": first, "most": EVERY, **settings}))
                threading.Thread(target=mine[-1].serve_forever, daemon=True).start()
                servers.append(mine[-1])
            screens.append((name, rows, [f"http://127.0.0.1:{server.server_port}{route}" for server in mine], count + 1, mine))
            count += len(rows)
        wide = max(24 + sum(size[0] for _, size, _ in rows) + 16 * (len(rows) - 1) for _, rows, *_ in screens)
        tall = 24 + sum(max(size[1] for _, size, _ in rows) + 46 for _, rows, *_ in screens)
        reports, drawn, log = preview_sizes.render(preview_sizes.find_browser(), sheet([one[:4] for one in screens]), (max(500, wide), tall), count, capture)
        lines, faults, whole = [], 0, True
        for name, rows, _, first, mine in screens:
            said, bad, checked = describe(name, rows, [reports.get(f"frame-{first + n}") for n in range(len(rows))], mine, own)
            lines, faults, whole = lines + said, faults + bad, whole and checked
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()
    if capture and not drawn:
        return ["The browser could not take the picture. " + log[-600:], *lines], 3
    return ([str(capture)] if capture else []) + lines, 3 if not whole else 1 if faults else 0


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", type=Path, nargs="+", help="HTML pages, or the folder of one exported web build")
    parser.add_argument("--route", type=capture_app.route, action="append", default=[], metavar="ROUTE", help="Screen of a web build to open, such as orders. Repeat for more")
    parser.add_argument("--tap", action="append", default=[], metavar="SELECTOR", help="Tap this and show what follows, on the first page that has it or the first route of a build. Repeat for a sequence")
    parser.add_argument("--capture", type=Path, metavar="PNG", help="Save the picture. An earlier one is replaced")
    parser.add_argument("--dark", action="store_true", help="Add the dark view, also when nothing asks for the color scheme. An app's script is not searched for that")
    parser.add_argument("--text-scale", type=float, default=1.5, metavar="N", help="How much larger the text is in its view")
    parser.add_argument("--also", type=preview_sizes.parse_sizes, default=(), metavar="WxH,...", help="More sizes, such as 844x390,820x1180 for a turned phone and a tablet")
    parser.add_argument("--wait", type=float, default=0, metavar="SECONDS", help="Give a slow screen this long before looking, up to 20")
    parser.add_argument("--network", action="store_true", help="Let the app reach its servers. Taps then change real data")
    args = parser.parse_args()
    folders = [target for target in args.target if target.is_dir()]
    if folders and (len(args.target) > 1 or not (folders[0] / "index.html").is_file()):
        parser.error("Name one folder with an index.html, the exported web build, or name HTML pages.")
    if not folders and (args.route or any(target.suffix.lower() not in (".html", ".htm") or not target.is_file() for target in args.target)):
        parser.error("Name HTML pages that exist. --route belongs to the folder of a web build.")
    if args.capture and args.capture.suffix.lower() != ".png":
        parser.error("Choose a .png path for --capture.")
    if not 1 < args.text_scale <= 4 or not 0 <= args.wait <= 20:
        parser.error("Use a text scale above 1 and up to 4, and a wait of up to 20 seconds.")
    if not preview_sizes.find_browser():
        print("NOT CHECKED. No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER, or look at each size by hand.", file=sys.stderr)
        return 3
    targets = []
    if folders:
        first = folders[0] / "index.html"
        args.dark = args.dark or asks(folders[0], first, first.read_text(encoding="utf-8-sig", errors="replace"), (".css",))
    for route in (args.route or ["/"]) if folders else ():
        targets.append((route, folders[0], quote(route, safe="/?&=#%:,+@[]()!$'*;~"), views(args.tap if not targets else [], args.dark, args.text_scale, args.also)))
    sources = [] if folders else [page.read_text(encoding="utf-8-sig", errors="replace") for page in args.target]
    tapped = next((n for n, source in enumerate(sources) if args.tap and names(source, args.tap[0])), 0)
    for number, (page, source) in enumerate(zip(args.target, sources)):
        folder, route = capture_app.home(page, source)
        dark = args.dark or asks(folder, page, source)
        targets.append((page.name, folder, route, views(args.tap if number == tapped else [], dark, args.text_scale, args.also)))
    # A picture of more than two screens is too small to read when it is looked at whole.
    groups = [targets[i:i + ACROSS] for i in range(0, len(targets), ACROSS)] if args.capture else [targets]
    shots = [args.capture and (args.capture if not i else args.capture.with_name(f"{args.capture.stem}-{i + 1}.png")) for i in range(len(groups))]
    try:
        for shot in filter(None, shots):
            shot.unlink(missing_ok=True)
        with ThreadPoolExecutor(3) as pool:
            done = list(pool.map(lambda group, shot: run(group, not folders, args, shot), groups, shots))
    except (OSError, subprocess.TimeoutExpired) as problem:
        print(f"NOT CHECKED. The browser did not finish: {problem}", file=sys.stderr)
        return 3
    code = max(code for _, code in done)
    print("\n".join(line for lines, _ in done for line in lines))
    if folders and not args.dark:
        print("Dark was not looked at. Add --dark if the app has it.")
    if not code:
        print("That says nothing about how it looks." + " Open the picture." * bool(args.capture))
    return code


if __name__ == "__main__":
    sys.exit(main())
