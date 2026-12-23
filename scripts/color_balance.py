"""Say how much of a screen is white, gray or black, how much is soft color and how much is strong color.

Takes HTML screens and pictures, such as a screenshot from a simulator. The shares are counted from
the picture itself, so it works for any app. They are counts, not a grade. --capture shows each
screen as it is, in gray, and the way someone who confuses red and green sees it.
Runs an installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
import base64
import html
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

import console
import design_tokens
import find_references
import preview_sizes


TINT, FULL = 0.015, 0.09        # OKLCH chroma: below the first a color reads as white, gray or black, from the second on as strong
TEAL = 165, 240, 0.07           # between these hues a screen cannot show much more, so strong starts earlier
SAME = 0.02                     # OKLab distance between shades that look alike
SMALL, SPOT = 1, 0.3            # percent of the screen from which any color, and a strong one, counts as an area
# In 40 screens of 22 widely used apps soft color took 0 to 21 percent, nine in ten under 7. Strong color
# took 0 to 25, nine in ten under 15, and nine in ten had at most two strong hues.
SOFT_MOST, STRONG_MOST, HUES_MOST = 15, 25, 2
HUES = ((10, "pink"), (36, "red"), (72, "orange"), (112, "yellow"), (165, "green"), (222, "teal"), (278, "blue"), (318, "violet"), (360, "pink"))
GRAYS = ((0.27, "near black"), (0.45, "dark gray"), (0.85, "gray"), (0.95, "light gray"), (0.995, "near white"), (9, "white"))
GAP, LABEL, ACROSS = 20, 28, 8
STYLE = """
body{display:block;padding:0;position:relative}
p{position:absolute;margin:0;font-weight:600;line-height:20px}
iframe,canvas{position:absolute}
.gray{filter:grayscale(1)}
.blind{filter:url(#blind)}
"""
# Deuteranopia, after Machado, Oliveira and Fernandes (2009). It works on linear light, as SVG filters do.
BLIND = ('<svg width="0" height="0" style="position:absolute"><filter id="blind"><feColorMatrix type="matrix" values="'
         '0.367322 0.860646 -0.227968 0 0 0.280085 0.672501 0.047413 0 0 -0.011820 0.042940 0.968881 0 0 0 0 0 1 0"/></filter></svg>')
COUNT = """<script>
(async function () {
  var screens = __SCREENS__;
  for (var one of screens) {
    var said = {}, report = null, box = one.box, image = document.getElementById(one.picture);
    try {
      await image.decode();
      var canvas = document.createElement("canvas"), pen = canvas.getContext("2d", { willReadFrequently: true });
      canvas.width = box[2]; canvas.height = box[3];
      pen.fillStyle = "#fff"; pen.fillRect(0, 0, box[2], box[3]);
      pen.drawImage(image, box[0], box[1], box[2], box[3], 0, 0, box[2], box[3]);
      var data = pen.getImageData(0, 0, box[2], box[3]).data, seen = new Map(), bins = new Map(), total = 0;
      var step = Math.max(1, Math.ceil(Math.sqrt(box[2] * box[3] / 250000)));
      for (var y = 0; y < box[3]; y += step) for (var x = 0; x < box[2]; x += step) {
        var at = 4 * (y * box[2] + x), color = data[at] << 16 | data[at + 1] << 8 | data[at + 2];
        seen.set(color, (seen.get(color) || 0) + 1); total++;
      }
      // Neighboring shades share a bin, which takes the name of its most frequent color.
      seen.forEach(function (count, color) {
        var bin = bins.get(color & 0xF8F8F8) || [color, 0, 0];
        if (count > bin[2]) { bin[0] = color; bin[2] = count; }
        bin[1] += count; bins.set(color & 0xF8F8F8, bin);
      });
      report = { total: total, bins: Array.from(bins.values()).filter(function (b) { return b[1] * 2000 >= total; }).map(function (b) { return b.slice(0, 2); }) };
      document.querySelectorAll('[data-of="' + one.name + '"]').forEach(function (view) {
        view.width = box[2]; view.height = box[3]; view.getContext("2d").drawImage(canvas, 0, 0);
      });
    } catch (e) { /* the report stays null */ }
    said[one.name] = report;
    await fetch(location.pathname + "/report", { method: "POST", body: JSON.stringify(said) });
  }
})();
</script>
"""


class Area:
    """One color and its share of the screen in percent."""

    def __init__(self, color, share):
        self.color, self.share = color, share
        self.light, self.chroma, self.hue = design_tokens.to_oklch(color)
        angle = math.radians(self.hue)
        self.point = self.light, self.chroma * math.cos(angle), self.chroma * math.sin(angle)

    @property
    def kind(self):
        full = TEAL[2] if TEAL[0] < self.hue < TEAL[1] else FULL
        return "neutral" if self.chroma < TINT else "soft" if self.chroma < full else "strong"

    @property
    def tone(self):
        return next(name for most, name in HUES if self.hue <= most)

    @property
    def name(self):
        if self.kind == "neutral":
            return next(name for most, name in GRAYS if self.light < most)
        return ("deep " if self.light < 0.42 else "soft " if self.kind == "soft" else "") + self.tone


def merge(bins, total):
    """Areas that look like one color, largest first. Takes [color as a number, count] pairs."""
    areas = []
    for value, count in sorted(bins, key=lambda one: -one[1]):
        here = Area(f"#{value:06X}", 100 * count / total)
        near = next((area for area in areas if math.dist(area.point, here.point) < SAME), None)
        if near:
            near.share += here.share
        else:
            areas.append(here)
    return sorted((area for area in areas if area.share >= SMALL or (area.kind == "strong" and area.share >= SPOT)),
                  key=lambda area: -area.share)


def families(areas):
    """Strong colors by hue, [name, share], largest first. Two shades of one hue are one family."""
    found = []
    for area in areas:
        if area.kind != "strong":
            continue
        near = next((one for one in found if min(abs(one[2] - area.hue), 360 - abs(one[2] - area.hue)) < 25), None)
        if near:
            near[1] += area.share
        else:
            found.append([area.tone, area.share, area.hue])
    return [one[:2] for one in sorted(found, key=lambda one: -one[1])]


def shares(areas):
    """How much of the screen is neutral, soft and strong, in percent."""
    return {kind: sum(area.share for area in areas if area.kind == kind) for kind in ("neutral", "soft", "strong")}


def blank(areas):
    """True for a screen that shows nothing, such as a page whose own code failed."""
    return bool(areas) and areas[0].share > 99.999


def percent(share):
    return f"{share:.0f}%" if share >= 0.95 or share == 0 else "<1%"


def describe(name, areas):
    """Lines of plain text for one screen."""
    if areas is None:
        return [f"{name}: NOT CHECKED. It could not be opened."]
    if not areas:
        return [name, "  Only a picture or a gradient. Nothing to count."]
    if blank(areas):
        return [f"{name}: NOT CHECKED. One color covers it all, {areas[0].color}"]
    lines = [name] + [f"  {percent(area.share):>4}  {area.color}  {area.name}" for area in areas[:9]]
    share = shares(areas)
    lines.append("  neutral {}, soft color {}, strong color {}".format(*map(percent, share.values())))
    if share["soft"] > SOFT_MOST:
        worst = next(area for area in areas if area.kind == "soft")
        lines.append(f"  Soft color covers {percent(share['soft'])}, {worst.color} alone {percent(worst.share)}. Keep it under {SOFT_MOST}%: white, a light "
                     "gray or near black carries the large areas, and color comes in small, full spots")
    if share["strong"] > STRONG_MOST:
        lines.append(f"  Strong color covers {percent(share['strong'])}. Keep it under {STRONG_MOST}%: the main action, the current thing and at most "
                     "one solid part, such as a header or a card")
    hues = families(areas)
    if len(hues) > HUES_MOST:
        lines.append(f"  {len(hues)} colors at full strength: " + ", ".join(f"{tone} {percent(part)}" for tone, part in hues) +
                     ". One is the accent. The others become a status word on a soft tint, or gray, unless a photo brings them")
    return lines


def columns(width):
    """The middle of the three views in the picture."""
    return [GAP + place * (width + GAP) + width // 2 for place in range(3)]


def photograph(browser, pages, size, dark, shot):
    """Draw the pages in one picture. Returns the box of each page in it, and its report or None."""
    width, height = size
    boxes = [(i % ACROSS * width, i // ACROSS * height, width, height) for i in range(len(pages))]
    parts = [preview_sizes.HEADER.replace("</style></head>", STYLE + "</style></head>", 1), preview_sizes.COLLECT]
    for i, (source, (x, y, _, _)) in enumerate(zip(pages, boxes), 1):
        source = html.escape(preview_sizes.instrument(source, f"frame-{i}", (), 1.0, dark), quote=True)
        parts.append(f'<iframe id="frame-{i}" style="left:{x}px;top:{y}px" width="{width}" height="{height}" sandbox="allow-scripts" srcdoc="{source}"></iframe>')
    window = (max(500, min(len(pages), ACROSS) * width), -(-len(pages) // ACROSS) * height)
    reports, captured, log = preview_sizes.render(browser, console.late("".join(parts) + "</body></html>\n"), window, len(pages), shot)
    if not captured:
        raise OSError("the browser took no picture. " + log[-300:])
    return boxes, [reports.get(f"frame-{i}") for i in range(1, len(pages) + 1)]


def measure(browser, screens, size, dark=False, capture=None):
    """The areas of each screen by name, or None for one that could not be read, and what each page reported."""
    pages = {name: path for name, path in screens.items() if path.suffix.lower() in (".html", ".htm")}
    data, boxes, reports = {}, {}, {}
    with tempfile.TemporaryDirectory(prefix="mobile-ui-craft-") as folder:
        if pages:
            shot = Path(folder) / "pages.png"
            places, said = photograph(browser, [path.read_text(encoding="utf-8-sig") for path in pages.values()], size, dark, shot)
            reports = dict(zip(pages, said))
            data["pages"] = ("png", shot.read_bytes())
            boxes = {name: ("pages", box) for name, box in zip(pages, places) if reports[name]}
        for number, (name, path) in enumerate(screens.items()):
            if name not in pages:
                kind = find_references.measure(path.read_bytes())
                if kind and min(kind[1:]) > 0:
                    data[f"picture-{number}"] = (kind[0], path.read_bytes())
                    boxes[name] = (f"picture-{number}", (0, 0, *kind[1:]))
    shown = [name for name in screens if name in boxes]
    if not shown:
        return dict.fromkeys(screens), reports
    width, top = size[0], GAP
    parts = [preview_sizes.HEADER.replace("</style></head>", STYLE + "</style></head>", 1), BLIND]
    parts += [f'<img id="{key}" hidden alt="" src="data:image/{kind};base64,{base64.b64encode(raw).decode("ascii")}">' for key, (kind, raw) in data.items()]
    for name in shown if capture else ():
        height = round(boxes[name][1][3] * width / boxes[name][1][2])
        parts.append(f'<p style="left:{GAP}px;top:{top}px">{html.escape(name)} · as it is, in gray, and for someone who confuses red and green</p>')
        parts += [f'<canvas class="{view}" data-of="{html.escape(name, quote=True)}" style="left:{GAP + i * (width + GAP)}px;top:{top + LABEL}px;width:{width}px;height:{height}px"></canvas>'
                  for i, view in enumerate(("", "gray", "blind"))]
        top += LABEL + height + GAP
    plan = json.dumps([{"name": name, "picture": boxes[name][0], "box": boxes[name][1]} for name in shown]).replace("</", "<\\/")
    page = "".join(parts) + COUNT.replace("__SCREENS__", plan, 1) + "</body></html>\n"
    window = (3 * width + 4 * GAP, top) if capture else (500, 400)
    counted, captured, log = preview_sizes.render(browser, page, window, len(shown), capture)
    if capture and not captured:
        raise OSError("the browser took no picture. " + log[-300:])
    return {name: merge(counted[name]["bins"], counted[name]["total"]) if counted.get(name) else None for name in screens}, reports


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("screens", type=Path, nargs="+", help="Trusted UTF-8 HTML with inline assets, or a PNG, JPEG or WebP picture of a screen")
    parser.add_argument("--size", type=preview_sizes.parse_sizes, default=((390, 844),), metavar="WxH", help="The part of an HTML page that is counted")
    parser.add_argument("--dark", action="store_true", help="Count the prefers-color-scheme: dark version of the HTML pages")
    parser.add_argument("--capture", type=Path, metavar="PNG", help="Save a picture of each screen as it is, in gray and for color-blind eyes")
    parser.add_argument("--force", action="store_true", help="Replace an earlier picture. Never replaces a screen")
    args = parser.parse_args()
    if any(path.suffix.lower() not in (".html", ".htm", ".png", ".jpg", ".jpeg", ".webp") for path in args.screens):
        parser.error("Use HTML pages, or PNG, JPEG or WebP pictures.")
    if args.capture and (args.capture.suffix.lower() != ".png" or args.capture.resolve() in [path.resolve() for path in args.screens]):
        parser.error("Choose a .png path for --capture that is not one of the screens.")
    if args.capture and args.capture.exists() and not args.force:
        parser.error("The picture already exists. Choose a new path or add --force.")
    browser = preview_sizes.find_browser()
    if not browser:
        print("NOT CHECKED. No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER.", file=sys.stderr)
        return 3
    names = [path.name if [other.name for other in args.screens].count(path.name) == 1 else str(path) for path in args.screens]
    try:
        if args.capture and args.capture.exists():
            args.capture.unlink()
        found, reports = measure(browser, dict(zip(names, args.screens)), args.size[0], args.dark, args.capture)
    except UnicodeError as exc:
        parser.error(str(exc))
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"NOT CHECKED. {exc}", file=sys.stderr)
        return 3
    for name, areas in found.items():
        print("\n".join(describe(name, areas)))
    print("Counts, not a grade. A photo, a map or a screen for a single moment may differ on purpose.")
    faults, _ = console.page_faults(reports.items())
    if faults:
        print("\n".join(faults))
    if args.capture and args.capture.exists():
        print(args.capture)
    return 3 if any(areas is None or blank(areas) for areas in found.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
