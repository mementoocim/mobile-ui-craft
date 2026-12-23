"""Show a screen as it is held, blurred, and at twice the size, in one picture.

The normal size shows the composition, the blur shows its areas of tone, and twice the size
shows baselines, corners, joints and icons. Give several pages to compare small studies.
Runs an installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
import html
from pathlib import Path
import subprocess
import sys

import console
import preview_sizes


GAP, LABEL = 20, 28
STYLE = """
body{display:block;padding:0;position:relative}
p{position:absolute;margin:0;font-weight:600;line-height:20px}
div{position:absolute;overflow:hidden;background:#fff}
iframe{transform-origin:0 0}
.blurred iframe{filter:blur(10px)}
.large iframe{transform:scale(2)}
"""


def places(count, size):
    """Where each page's three views stand in the picture, by name, as (x, y)."""
    width, height = size
    tops = [GAP + LABEL + i * (2 * height + 2 * GAP + LABEL) for i in range(count)]
    return [{"held": (GAP, top), "blurred": (GAP, top + height + GAP), "large": (2 * GAP + width, top)}
            for top in tops]


def picture_size(count, size):
    return 3 * size[0] + 3 * GAP, count * (2 * size[1] + 2 * GAP + LABEL) + GAP


def sheet(previews, size, taps=(), text_scale=1.0, dark=False):
    """The page to photograph. Each preview is (name, source)."""
    width, height = size
    full = picture_size(len(previews), size)
    parts = [preview_sizes.HEADER.replace("</style></head>", STYLE + "</style></head>", 1), preview_sizes.COLLECT,
             f'<section style="width:{full[0]}px;height:{full[1]}px">']
    for number, ((name, source), views) in enumerate(zip(previews, places(len(previews), size))):
        x, y = views["held"]
        parts.append(f'<p style="left:{x}px;top:{y - LABEL}px">{html.escape(name)} · {width} × {height}, '
                     "blurred below, twice the size beside it</p>")
        for place, (view, (x, y)) in enumerate(views.items()):
            frame = f"frame-{3 * number + place + 1}"
            scale = 2 if view == "large" else 1
            page = html.escape(preview_sizes.instrument(source, frame, taps, text_scale, dark), quote=True)
            parts.append(f'<div class="{view}" style="left:{x}px;top:{y}px;width:{scale * width}px;height:{scale * height}px">'
                         f'<iframe id="{frame}" title="{html.escape(name, quote=True)}, {view}" width="{width}" '
                         f'height="{height}" sandbox="allow-scripts" srcdoc="{page}"></iframe></div>\n')
    return console.late("".join(parts) + "</section></body></html>\n")


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=Path, help="New .png file")
    parser.add_argument("pages", type=Path, nargs="+", help="Trusted UTF-8 HTML with inline assets")
    parser.add_argument("--size", type=preview_sizes.parse_sizes, default=((390, 844),), metavar="WxH",
                        help="Screen size in CSS pixels. A study of a few parts can be shorter, such as 390x420")
    parser.add_argument("--tap", action="append", default=[], metavar="SELECTOR",
                        help="Click this element first. Repeat for a sequence")
    parser.add_argument("--text-scale", type=float, default=1.0, metavar="N", help="Larger system text, for example 1.5")
    parser.add_argument("--dark", action="store_true", help="Show the prefers-color-scheme: dark version")
    parser.add_argument("--force", action="store_true", help="Replace an earlier picture")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png" or any(p.suffix.lower() not in {".html", ".htm"} for p in args.pages):
        parser.error("Name the new .png first, then one or more HTML pages.")
    if args.output.exists() and not args.force:
        parser.error("Output already exists. Choose a new path or add --force.")
    if not 0.5 <= args.text_scale <= 4:
        parser.error("Use a text scale from 0.5 to 4.")
    try:
        previews = [(path.stem, path.read_text(encoding="utf-8-sig")) for path in args.pages]
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    browser = preview_sizes.find_browser()
    if not browser:
        print("No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER, or look at the page at twice "
              "its size yourself.", file=sys.stderr)
        return 3
    size, frames = args.size[0], 3 * len(previews)
    try:
        if args.output.exists():
            args.output.unlink()
        reports, captured, log = preview_sizes.render(
            browser, sheet(previews, size, args.tap, args.text_scale, args.dark), picture_size(len(previews), size),
            frames, args.output)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"The browser did not finish: {exc}", file=sys.stderr)
        return 3
    if not captured or len(reports) < frames:
        print("The browser could not show every view.\n" + log[-600:], file=sys.stderr)
        return 3
    print(args.output)
    names = [name if len(previews) > 1 else "" for name, _ in previews for _ in range(3)]
    faults, missed = console.page_faults((name, reports[f"frame-{i}"]) for i, name in enumerate(names, 1))
    if faults:
        print("\n".join(faults))
    return 3 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
