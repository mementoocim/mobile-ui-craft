"""Choose free photographs by eye, on one sheet, and save the chosen ones for the app.

find  shows photographs on numbered sheets: addresses you remember from Unsplash, and what a
      search in Openverse and Wikimedia Commons brings, only with a license to sell and change them
take  saves the numbers you name under names you give, and shows them at the width of a phone
Free and without an account. The words and addresses you give are all that is sent. Runs an
installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlencode

import console
import preview_sizes
import screens
import web


UNSPLASH = "https://images.unsplash.com/photo-"
OPENVERSE = "https://api.openverse.org/v1/images/"
COMMONS = "https://commons.wikimedia.org/w/api.php"
WAIT = 40                           # seconds for one search with its pictures
ENOUGH = 700                        # pixels on the short side that still fill a phone
CELL, ACROSS, ON_ONE = (200, 200), 9, 54
LARGE = {"patience": 20, "limit": 40_000_000}      # a photograph may take its time
FREE = "Unsplash License"


def remembered(address):
    """A photograph by its address, or by the part of it after photo-."""
    name = re.sub(r"^.*?photo-|[?#].*$", "", address)
    return {"name": f"photo-{name}", "page": f"{UNSPLASH}{name}", "license": FREE, "small": f"{UNSPLASH}{name}?w=400&q=70&fm=jpg", "large": f"{UNSPLASH}{name}?w=WIDTH&q=80&fm=jpg"}


def credit(title, author, terms):
    terms = re.sub(r"^CC (?=CC|PDM)", "", terms)
    return {"name": web.line(title) + (f", by {web.line(author, 60)}" if author else ""), "license": terms + ("" if re.match("CC0|PDM|Public", terms) else ", name the author")}


def ask_openverse(words, until):
    asked = {"q": words, "license_type": "commercial,modification", "category": "photograph", "page_size": 20}
    found = json.loads(web.download(f"{OPENVERSE}?{urlencode(asked)}", until, patience=15))["results"]
    return [{**credit(one["title"] or "Untitled", one.get("creator"), f"CC {one['license'].upper()} {one.get('license_version') or ''}".strip()),
             "page": web.line(one["foreign_landing_url"], 300), "small": one["thumbnail"], "large": one["url"]}
            for one in found if min(one.get("width") or 0, one.get("height") or 0) >= ENOUGH]


def ask_commons(words, until):
    asked = {"action": "query", "format": "json", "generator": "search", "gsrsearch": f"filetype:bitmap {words}", "gsrnamespace": 6, "gsrlimit": 30,
             "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 330, "iiextmetadatafilter": "LicenseShortName|Artist"}
    pages = json.loads(web.download(f"{COMMONS}?{urlencode(asked)}", until, patience=15)).get("query", {}).get("pages", {}).values()
    found = []
    for page in sorted(pages, key=lambda page: page["index"]):
        file, plain = page["imageinfo"][0], lambda key: html.unescape(re.sub("<[^>]+>", "", file["extmetadata"].get(key, {}).get("value", ""))).strip()
        title = re.sub(r"^File:|\.\w+$", "", page["title"]).replace("_", " ")
        if min(file["width"], file["height"]) >= ENOUGH and plain("LicenseShortName"):
            large = re.sub(r"330px-(?=[^/]*$)", "1280px-", file["thumburl"]) if file["width"] > 1280 else file["url"]     # a TIFF is ".../lossy-page1-330px-..."
            found.append({**credit(title, plain("Artist"), plain("LicenseShortName")), "page": file["descriptionurl"], "small": file["thumburl"], "large": large})
    return found


def search(wordings, until):
    """What the open collections have, and a line for each that refused. The second is asked when the first gives little."""
    found, lines, refused, answers = [], [], set(), []
    for words in wordings:
        got = []
        for site, ask in (("Openverse", ask_openverse), ("Wikimedia Commons", ask_commons)):
            if len(got) >= 8 or site in refused:
                continue
            try:
                answers.append(ask(words, until))
                got += answers[-1]
            except web.FAILED as problem:
                answers.append(problem)
                refused.add(site)
                lines.append(f"{site}: skipped, {web.why(problem)}." + (" It allows few searches a day." if site == "Openverse" and "answered" in web.why(problem) else ""))
        found += got
    return found, lines + [web.CLOSED] * web.closed(answers)


def find(args):
    known = screens.read(args, {"name", "page", "license", "small", "large"})
    found, lines = search(args.search, time.monotonic() + WAIT)
    seen, wanted = {item["small"] for item in known}, []
    for item in [remembered(address) for address in args.unsplash] + found:
        if item["small"] not in seen:
            seen.add(item["small"])
            wanted.append(item)
    loaded, gone = web.fetch([item["small"] for item in wanted], WAIT, **LARGE), {}
    for item, one in zip(wanted, loaded):
        if item["license"] == FREE and not isinstance(one, bytes):
            reason = "Not there" if one is None or getattr(one, "code", 0) == 404 else f"Not loaded, {web.why(one)}"
            gone.setdefault(reason, []).append(item["name"].replace("photo-", "", 1))
    lines += [f"{reason}: {', '.join(names)}" for reason, names in gone.items()]
    fresh = [(item, one) for item, one in zip(wanted, loaded) if isinstance(one, bytes)]
    if not fresh and web.CLOSED not in lines:
        lines.append(web.nothing([one for one in loaded if getattr(one, "code", 0) != 404],
                                 "Nothing found. Try other words, or a direction that does not need this picture."))
    print("\n".join(lines), end="\n" * bool(lines))
    if not fresh:
        return 3
    first = len(known) + 1
    sheets = screens.save(args.folder, known + [item for item, _ in fresh], [one for _, one in fresh], first, CELL, ACROSS, ON_ONE)
    if not sheets:
        return 3
    print("\n".join([str(sheet) for sheet in sheets] + [f"{n:>4}  {item['name']}  {item['license']}  {item['page']}".rstrip() for n, (item, _) in enumerate(fresh, first)]))
    return 0


def take(args):
    known = screens.read(args, {"name", "page", "license", "small", "large"})
    wanted = []
    for one in args.numbers:
        number, _, name = one.partition("=")
        name = re.sub(r"\.(png|jpe?g|webp)$", "", name, flags=re.I)        # the file gets the ending of what it is
        if not number.isdigit() or not 1 <= int(number) <= len(known) or ("=" in one and not re.fullmatch(r"[\w][\w .-]*", name)):
            args.wrong(f"{one}: write a number from the sheet, or a number with a file name such as 3=hero")
        wanted.append((name or number, known[int(number) - 1]))
    if len({name.lower() for name, _ in wanted}) < len(wanted):
        args.wrong("Give each picture a name of its own")
    loaded = web.fetch([item["large"].replace("WIDTH", str(args.width)) for _, item in wanted], 60, **LARGE)
    files = [args.to / f"{name}.{web.measure(one)[0].replace('jpeg', 'jpg')}" if isinstance(one, bytes) else None for (name, _), one in zip(wanted, loaded)]
    for file in files:
        if file and file.exists():
            args.wrong(f"{file} is already there. Give another name")
    args.to.mkdir(parents=True, exist_ok=True)
    cells, drawn = [], False
    for (name, item), one, file in zip(wanted, loaded, files):
        if file:
            file.write_bytes(one)
            kind, width, height = web.measure(one)
            cells.append(screens.shown(one, file.name))
            print(f"{file}  {width} x {height}, sharp up to {width // 3} points wide  {item['license']}  {item['name'] if item['license'] != FREE else ''}  {item['page']}".rstrip())
        else:
            print(f"{name}: could not be loaded, {web.why(one) if one else 'it is no picture'}. Choose another.")
    if web.closed(loaded):
        print(web.CLOSED)
    if cells:
        try:
            drawn = screens.draw(cells, (390, 390), min(4, len(cells)), args.folder / "taken.png")[1]
        except (OSError, subprocess.TimeoutExpired):
            pass
        print(args.folder / "taken.png" if drawn else "Saved. Only the sheet that shows them could not be drawn, so open the files.",
              file=sys.stdout if drawn else sys.stderr)
    return 0 if drawn and len(cells) == len(wanted) else 3


def width(value):
    if not value.isdigit() or not 200 <= int(value) <= 3000:
        raise argparse.ArgumentTypeError("Use a width between 200 and 3000 pixels")
    return int(value)


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    verbs = parser.add_subparsers(dest="verb", required=True)
    for name, act, about in (("find", find, "Show photographs on numbered sheets"), ("take", take, "Save some of them for the app")):
        verb = verbs.add_parser(name, help=about)
        verb.set_defaults(act=act, wrong=verb.error)
        verb.add_argument("folder", type=Path, help="Scratch folder that keeps the sheets")
        if name == "find":
            verb.add_argument("--unsplash", nargs="+", action="extend", default=[], metavar="ID",
                              help="Photographs you remember: the part of images.unsplash.com/photo-ID after photo-, or the whole address")
            verb.add_argument("--search", action="append", default=[], metavar="WORDS", help="One or two plain English words for the subject. Repeat for more")
        else:
            verb.add_argument("numbers", nargs="+", metavar="N=NAME", help="Numbers from the sheets, each with the file name it gets")
            verb.add_argument("--to", type=Path, required=True, metavar="DIR", help="Folder of the app or mockup to save them in")
            verb.add_argument("--width", type=width, default=1200, help="Pixels to ask for, three times the width it fills")
    args = parser.parse_args()
    if args.verb == "find" and not (args.unsplash or args.search):
        args.wrong("Give --unsplash ID or --search WORDS")
    if not preview_sizes.find_browser():
        print("No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER.", file=sys.stderr)
        return 3
    try:
        return args.act(args)
    except (OSError, subprocess.TimeoutExpired) as problem:
        print(f"Not finished: {problem}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
