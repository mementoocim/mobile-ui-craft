"""Show a screen before and after a change, side by side at the same size.

Each side is a self-contained HTML page or a PNG screenshot. --blind hides which side
is which and saves the answer in a separate file. --capture runs an installed Chrome,
Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
import base64
import html
import json
from pathlib import Path
import random
import re
import secrets
import struct
import subprocess
import sys

import console
import preview_sizes


SCALES = (1, 1.5, 2, 2.625, 2.75, 3, 3.5, 4)    # screen densities phones use
STYLE = """
body{display:block}
header{margin-bottom:24px}
section{margin:0 0 40px}
h2{font-size:18px;line-height:24px;margin:0 0 4px}
section>p{max-width:70ch;margin:0;line-height:20px;color:#505153}
.sides{margin-top:12px;display:flex;flex-wrap:wrap;gap:20px;align-items:flex-start}
.shot{display:block;height:auto}
body:has(#gray:checked) .shot{filter:grayscale(1)}
body:has(#squint:checked) .shot{filter:grayscale(1) blur(7px)}
"""
# Pictures send no report of their own, so the page says when they are drawn.
DRAWN = """<script>
if (location.protocol === "http:") Promise.all(Array.from(document.querySelectorAll(".shot"), function (i) { return i.decode(); }))
  .finally(function () { fetch(location.pathname + "/report", {method: "POST", body: "{}"}); });
</script>
"""


def png_size(path):
    """Width and height in pixels, read from the file header."""
    head = Path(path).read_bytes()[:24]
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise ValueError(f"{path} is not a PNG picture")
    return struct.unpack(">II", head[16:24])


def same_shape(one, other):
    """True when one size is the other at a usual screen density."""
    small, large = sorted((one, other))
    return any(abs(large[0] / s - small[0]) < 1 and abs(large[1] / s - small[1]) < 1 for s in SCALES)


def is_page(path):
    return path.suffix.lower() in {".html", ".htm"}


def without_comments(source):
    """A comment can say who made a page or why, so a blind sheet leaves out those in the markup and styles."""
    source = re.sub(r"<!--(?!\[if).*?-->", "", source, flags=re.S)
    return re.sub(r"(<style\b[^>]*>)(.*?)(</style>)",
                  lambda m: m[1] + re.sub(r"/\*.*?\*/", "", m[2], flags=re.S) + m[3], source, flags=re.S | re.I)


def sheet(pairs, size, seed=None):
    """Return the page and, for a blind sheet, the key. A pair is (title, before, after, note)."""
    width, height = size
    names = ("Before", "After") if seed is None else ("Left", "Right")
    heading = f"{'Before and after' if seed is None else 'Two versions'} · {width} × {height}"
    parts = [preview_sizes.HEADER.replace("</style></head>", STYLE + "</style></head>", 1),
             f"<header><strong>{heading}</strong>"
             '<label><input type="checkbox" id="gray">Grayscale</label>'
             '<label><input type="checkbox" id="squint">Squint</label></header>', preview_sizes.COLLECT]
    chance, key, frame = random.Random(seed), {}, 0
    for number, (title, before, after, note) in enumerate(pairs, 1):
        shapes = [tuple(size) if is_page(p) else png_size(p) for p in (before, after)]
        if not same_shape(*shapes):
            raise ValueError(f"{title}: one side is {shapes[0][0]} × {shapes[0][1]} and the other is "
                             f"{shapes[1][0]} × {shapes[1][1]}. Take both at the same screen size.")
        sides = [("before", before), ("after", after)]
        if seed is not None:
            note = ""
            if chance.random() < 0.5:
                sides.reverse()
            key[str(number)] = {"left": sides[0][0], "right": sides[1][0]}
        parts.append(f"<section><h2>{number} · {html.escape(title)}</h2>")
        if note:
            parts.append(f"<p>{html.escape(note)}</p>")
        parts.append('<div class="sides">')
        for name, (_, path) in zip(names, sides):
            label = html.escape(f"{title}, {name.lower()}", quote=True)
            parts.append(f"<figure><figcaption>{name}</figcaption>")
            if is_page(path):
                frame += 1
                source = path.read_text(encoding="utf-8-sig")
                source = source if seed is None else without_comments(source)
                source = html.escape(preview_sizes.instrument(source, f"frame-{frame}", measure=False), quote=True)
                parts.append(f'<iframe id="frame-{frame}" title="{label}" width="{width}" height="{height}" '
                             f'sandbox="allow-scripts" srcdoc="{source}"></iframe>')
            else:
                data = base64.b64encode(path.read_bytes()).decode("ascii")
                parts.append(f'<img class="shot" width="{width}" alt="{label}" src="data:image/png;base64,{data}">')
            parts.append("</figure>\n")
        parts.append("</div></section>\n")
    return console.late("".join(parts) + ("" if frame else DRAWN) + "</body></html>\n"), key


class AddNote(argparse.Action):
    def __call__(self, parser, args, value, option_string=None):
        if not args.pair:
            parser.error("Put --note after the --pair it describes.")
        args.note[len(args.pair) - 1] = value


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=Path, help="New .html file")
    parser.add_argument("--pair", action="append", nargs=3, required=True, metavar=("TITLE", "BEFORE", "AFTER"),
                        help="A screen's name and its two sides, each HTML or PNG. Repeat for more screens")
    parser.add_argument("--note", action=AddNote, default={}, metavar="TEXT",
                        help="What changed for the person, for the --pair just given")
    parser.add_argument("--size", type=preview_sizes.parse_sizes, default=((390, 844),), metavar="WxH",
                        help="Screen size in CSS pixels")
    parser.add_argument("--capture", type=Path, metavar="PNG", help="Save a picture of the sheet")
    parser.add_argument("--blind", type=Path, metavar="KEY.json", help="Mix the sides and save the answer here")
    parser.add_argument("--seed", type=int, help="Repeat an earlier mix")
    parser.add_argument("--squint", action="store_true", help="Start blurred and gray to compare structure")
    parser.add_argument("--force", action="store_true", help="Replace earlier output files. Never replaces an input")
    args = parser.parse_args()
    pairs = [(title, Path(before), Path(after), args.note.get(i, ""))
             for i, (title, before, after) in enumerate(args.pair)]
    inputs = [side for pair in pairs for side in pair[1:3]]
    outputs = [p for p in (args.output, args.capture, args.blind) if p]
    if any(not is_page(p) and p.suffix.lower() != ".png" for p in inputs):
        parser.error("Each side must be an HTML page or a PNG picture.")
    if not is_page(args.output) or (args.capture and args.capture.suffix.lower() != ".png"):
        parser.error("Use a .html output and a .png path for --capture.")
    if {p.resolve() for p in outputs} & {p.resolve() for p in inputs}:
        parser.error("An output would replace an input. Choose another path.")
    if len({p.resolve() for p in outputs}) < len(outputs):
        parser.error("Two outputs have the same path. Choose another one.")
    if not args.force and any(p.exists() for p in outputs):
        parser.error("Output already exists. Choose a new path or add --force.")
    seed = args.seed if args.seed is not None or not args.blind else secrets.randbits(32)
    try:
        page, key = sheet(pairs, args.size[0], seed if args.blind else None)
        if args.squint:
            page = page.replace('id="squint"', 'id="squint" checked', 1)
        args.output.write_text(page, encoding="utf-8")
        if args.blind:
            args.blind.write_text(json.dumps(key, indent=1) + "\n", encoding="utf-8")
    except (OSError, UnicodeError, ValueError) as exc:
        parser.error(str(exc))
    print(args.output)
    if not args.capture:
        return 0

    browser = preview_sizes.find_browser()
    if not browser:
        print("No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER, or open the page yourself.", file=sys.stderr)
        return 3
    width, height = args.size[0]
    tallest = max(height if is_page(p) else round(png_size(p)[1] * width / png_size(p)[0]) for p in inputs)
    window = (2 * width + 64, 70 + len(pairs) * (tallest + 150))
    if 2 * window[1] <= 16000:                      # browsers draw no taller picture
        page = page.replace("</style></head>", f"body{{width:{window[0] - 40}px;transform:scale(2);transform-origin:0 0}}</style></head>", 1)
        window = (2 * window[0], 2 * window[1])
    frames = sum(map(is_page, inputs))
    try:
        if args.capture.exists():
            args.capture.unlink()
        reports, captured, log = preview_sizes.render(browser, page, window, frames, args.capture)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"The browser did not finish: {exc}", file=sys.stderr)
        return 3
    if not captured or len(reports) < frames:
        print("The browser could not show every side.\n" + log[-600:], file=sys.stderr)
        return 3
    print(args.capture)
    names = []
    for number, (title, before, after, _) in enumerate(pairs, 1):
        sides = {"before": before, "after": after}
        names += [f"{number} · {title}, {place}" for place, side in key.get(str(number), {"before": "before", "after": "after"}).items()
                  if is_page(sides[side])]
    faults, _ = console.page_faults((name, reports[f"frame-{i}"]) for i, name in enumerate(names, 1))
    if faults:
        print("\n".join(faults))
    return 0


if __name__ == "__main__":
    sys.exit(main())
