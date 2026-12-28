"""See many real app screens small, study a few large, and hang your own next to them.

find    collects phone screens for a step of a task on numbered sheets: every screenshot in the
        App Store, recorded flows step by step from Lazyweb, and pages you name
pick    shows the numbers you name at reading size, with the page each one came from
beside  puts your own screens in one row with the numbers you name, all at the same size
        Both cut the phone out of an advertisement and say where they found no whole screen
Free and without an account. The words and addresses you give are all that is sent. The
pictures belong to their owners: keep the folder in a scratch place, and ship nothing from it.
Runs an installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
from html.parser import HTMLParser
import ipaddress
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from urllib.parse import quote, urlencode, urljoin, urlparse

import before_after
import capture_app
import console
import preview_sizes
import web


STORE = "https://itunes.apple.com/search"
LIBRARY = "https://www.lazyweb.com/mcp/public"
WAIT, SLOW, AGAIN = 40, 20, 7       # seconds for a whole search, for the library's answer, and before a busy store is asked again
MOST, ON_ONE, ACROSS = 144, 48, 12  # screens in one search, on one sheet, and side by side
SMALL, LARGE = "300x650bb.jpg", "780x1688bb.jpg"
PHONE = (390, 844)
CUT = Path(__file__).with_name("phone.js")
WHAT = {"cut": "  (its screen, cut out of an advertisement)", "none": "  (no whole screen in it, take another)"}
LITTLE = {"the", "and", "for", "with", "from", "into", "your", "app", "screen"}     # words that say nothing about a flow
STYLE = """
body{padding:10px;gap:8px;background:#dedede;font:700 14px/20px Arial,sans-serif;color:#111}
figure{width:WIDEpx;border:0;border-radius:0;background:none;overflow:hidden}
figcaption{border:0;padding:0;height:20px;overflow:hidden;white-space:nowrap;text-align:center}
.shot,iframe{display:block;width:WIDEpx;height:TALLpx;object-fit:contain;object-position:top}
.shot{background:#cfcfcf}
"""


class Page(HTMLParser):
    """Collects the title and, for every picture on the page, the files it can be loaded from."""

    def __init__(self, source):
        super().__init__()
        self.groups, self.together, self.title, self.titled = [], None, "", False
        try:
            self.feed(source)
        except (NotImplementedError, AssertionError):       # older Pythons give up on some markup. What came before it counts
            pass

    def handle_starttag(self, tag, attrs):
        given = {name: value or "" for name, value in attrs}
        if tag == "title" and not self.title:
            self.titled = True
        elif tag == "picture":
            self.together = []
            self.groups.append(self.together)
        elif tag == "img" or (tag == "source" and self.together is not None):
            files = self.files(given)
            if self.together is None:
                self.groups.append(files)
            else:
                self.together += files

    def handle_endtag(self, tag):
        if tag == "title":
            self.titled = False
        elif tag == "picture":
            self.together = None

    def handle_data(self, data):
        if self.titled:
            self.title += data

    @staticmethod
    def files(given):
        """(rank, amount, address): a stated width beats a density, which beats a plain address."""
        if re.search("avif|svg", given.get("type", ""), re.I):
            return []
        found = [(0, 0, given.get(name, "").strip()) for name in ("data-src", "src")]
        for name in ("data-srcset", "srcset"):
            found += [(2 if unit == "w" else 1, float(amount), address)
                      for address, amount, unit in re.findall(r"([^\s,]\S*)\s+(\d+(?:\.\d+)?)([wx])", given.get(name, ""))]
        return [f for f in found if f[2] and not re.match("data:", f[2], re.I) and not re.search(r"\.(svg|avif)\b", f[2], re.I)]


def allowed(address, page):
    """A page may point at its own host or at a public name, not into the network this computer is on."""
    parts, home = urlparse(address), urlparse(page).hostname
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    if parts.hostname == home:
        return True
    try:
        ipaddress.ip_address(parts.hostname)
        return False
    except ValueError:
        return "." in parts.hostname


def pictures(page, address):
    """The largest file of every picture in this markup, in page order."""
    found = []
    for files in Page(page).groups:
        if files:
            one = urljoin(address, max(files, key=lambda f: f[:2])[2])
            if allowed(one, address) and one not in found:
                found.append(one)
    return found


def ask_store(words, until, country=None):
    """Every screenshot of the apps the store names. Those in wide use keep its order, the rest follow, games last."""
    asked = {"term": words, "entity": "software", "limit": 25, **({"country": country} if country else {})}
    for left in (2, 1, 0):          # it limits searches from one address, and mostly answers again a few seconds later
        try:
            found = json.loads(web.download(f"{STORE}?{urlencode(asked)}", until))["results"]
            break
        except web.FAILED as problem:
            if not left or "answered" not in web.why(problem) or time.monotonic() + AGAIN > until:
                raise
            time.sleep(AGAIN)
    found = sorted((app for app in found if app.get("screenshotUrls")),
                   key=lambda app: (app.get("primaryGenreName") == "Games", app.get("userRatingCount", 0) < 100))
    size = lambda address, wanted: re.sub(r"/\d+x\d+bb[^/]*$", "/" + wanted, address)       # noqa: E731
    return [{"from": web.line(app["trackName"]), "page": web.line(app["trackViewUrl"].split("?")[0], 300), "step": step, "small": size(address, SMALL), "large": size(address, LARGE)}
            for app in found for step, address in enumerate(app["screenshotUrls"], 1)]


def ask_library(words, until):
    """Recorded flows named after these words, each with all its steps in order: (close to the words, sharing one of them).
    The library always answers something, so a flow that shares no word is left out."""
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "lazyweb_search", "arguments": {"search_query": words}}}
    text = web.download(LIBRARY, until, json.dumps(call).encode(), SLOW).decode("utf-8")
    if not text.lstrip().startswith("{"):       # the same answer as an event stream
        text = [line[5:] for line in text.splitlines() if line.startswith("data:")][-1]
    asked = set(re.findall(r"\w{3,}", words.lower())) - LITTLE
    named = lambda flow: sum(bool(re.search(rf"\b{word}", flow["title"], re.I)) for word in asked)     # noqa: E731
    flows = [page for page in json.loads(json.loads(text)["result"]["content"][0]["text"])["results"]
             if page.get("kind") == "flow" and "/flow/category" not in page["url"] and named(page)]

    def steps(flow):
        try:
            page = web.download(flow["url"], until).decode("utf-8", "replace")
        except web.FAILED:
            return []
        name = re.sub(r"\s*[|:—–-]\s*Lazyweb.*$|\s+flow$", "", re.sub(r"\s*[|:—–-]\s*Lazyweb.*$", "", flow["title"]))
        return [{"from": web.line(name), "page": web.line(flow["url"], 300), "step": step, "small": html.unescape(address), "large": html.unescape(address), "whole": True}
                for step, address in enumerate(re.findall(r'<img[^>]*src="([^"]+)"[^>]*alt="Step \d+', page), 1)]
    with ThreadPoolExecutor(6) as pool:
        found = [(named(flow) >= min(2, len(asked)), taken) for flow, taken in zip(flows, pool.map(steps, flows))]
    return tuple([step for close, taken in found if close == wanted for step in taken] for wanted in (True, False))


def ask_page(address, until):
    web.NAMED.add(urlparse(address).hostname)
    data = web.download(address, until)
    if web.measure(data):
        return [{"from": urlparse(address).hostname, "page": address, "step": 1, "small": address, "large": address, "named": True}]
    markup = data.decode("utf-8", "replace")
    title = " ".join(Page(markup).title.replace("\u200e", "").split()) or address
    return [{"from": web.line(title), "page": address, "step": step, "small": one, "large": one, "named": True}
            for step, one in enumerate(pictures(markup, address), 1)]


def ask_all(searches, pages, country, until):
    """Lists of screens, the likeliest first: close flows, named pages, the store, flows that share a word. And a line for each silent site."""
    refused = []

    def tried(ask, *given):
        try:
            return ask(*given)
        except web.FAILED as problem:
            return problem

    def store(words):               # one after another. Once it has refused for good, the other wordings are not sent
        answer = refused[0] if refused else tried(ask_store, words, until, country)
        if isinstance(answer, Exception):
            refused.append(answer)
        return answer
    with ThreadPoolExecutor(4) as many, ThreadPoolExecutor(1) as one:
        jobs = [("Lazyweb", words, many.submit(tried, ask_library, words, until)) for words in searches]
        jobs += [(address, None, many.submit(tried, ask_page, address, until)) for address in pages]
        jobs += [("App Store", words, one.submit(store, words)) for words in searches]
        answers = [(site, words, job.result()) for site, words, job in jobs]
    parts, last, lines = [], [], []
    for site, words, answer in answers:
        if isinstance(answer, tuple):
            parts.append(answer[0])
            last.append(answer[1])
        elif not isinstance(answer, Exception):
            parts.append(answer)
    for site in dict.fromkeys(site for site, *_ in answers):
        silent = [(words, answer) for name, words, answer in answers if name == site and isinstance(answer, Exception)]
        if silent:
            some = any(name == site and not isinstance(answer, Exception) for name, _, answer in answers)
            which = " for " + ", ".join(f'"{words}"' for words, _ in silent) if some else ""
            again = " It limits searches from one address: ask again in a minute." if site == "App Store" and "answered" in web.why(silent[0][1]) else ""
            lines.append(f"{site}{which}: skipped, {web.why(silent[0][1])}.{again}")
    return parts + last, lines + [web.CLOSED] * web.closed([answer for *_, answer in answers])


def shared(parts, room):
    """Every answer in turn until the room is full, so that a long one does not push out the rest."""
    take = [0] * len(parts)
    while room > 0 and any(len(part) > n for part, n in zip(parts, take)):
        for at, part in enumerate(parts):
            if room > 0 and len(part) > take[at]:
                take[at], room = take[at] + 1, room - 1
    return [part[:n] for part, n in zip(parts, take)]


def shown(data, label, number=None):
    """One picture for a sheet. With a number it may be an advertisement, and phone.js looks for the screen in it."""
    kind = web.measure(data)[0]
    mark = "" if number is None else f' data-number="{number}"'
    return (f'<figure><img class="shot" alt=""{mark} src="data:image/{kind};base64,{base64.b64encode(data).decode("ascii")}">'
            f"<figcaption>{html.escape(label)}</figcaption></figure>\n")


def draw(cells, size, across, out, live=0, cut=False):
    """Save the cells as one picture. `live` counts the frames among them, which report once they stand still.
    With `cut` the report also has "pictures": what phone.js made of each number."""
    style = STYLE.replace("WIDE", str(size[0])).replace("TALL", str(size[1]))
    ready = f"<script>{CUT.read_text(encoding='utf-8')}</script>" if cut else before_after.DRAWN
    page = (preview_sizes.HEADER.replace("frame-src about:;", "frame-src http://127.0.0.1:*;", 1).replace("</style></head>", style + "</style></head>", 1)
            + preview_sizes.COLLECT + "".join(cells) + ready + "</body></html>\n")
    window = (20 + across * size[0] + (across - 1) * 8, 20 + -(-len(cells) // across) * (size[1] + 28) - 8)
    out.unlink(missing_ok=True)
    return preview_sizes.render(preview_sizes.find_browser(), page, window, live + cut, out)


def index(items, first):
    """Which numbers belong to which app or flow."""
    lines, at = [], 0
    while at < len(items):
        end = at
        while end + 1 < len(items) and items[end + 1]["page"] == items[at]["page"]:
            end += 1
        numbers = f"{first + at:>4}" + (f"-{first + end}" if end > at else "")
        lines.append(f"{numbers:<10}{items[at]['from']}  {items[at]['page']}")
        at = end + 1
    return lines


def read(args, keys=frozenset(("from", "page", "small", "large", "print"))):
    """What earlier searches found, so that the numbers on their sheets stay true."""
    file = args.folder / "found.json"
    try:
        known = json.loads(file.read_text(encoding="utf-8-sig")) if file.is_file() else []
        if all(keys <= set(item) for item in known):
            web.NAMED.update(urlparse(item["page"]).hostname for item in known if item.get("named"))
            return known
    except (ValueError, TypeError):
        pass
    args.wrong(f"{file} is not from this tool. Name another folder")


def save(folder, items, pictures, first, size, across, on_one):
    """Draw the new pictures on numbered sheets, keep the list and return the paths. None when the browser fails: nothing was seen then."""
    folder.mkdir(parents=True, exist_ok=True)
    sheets = []
    for at in range(0, len(pictures), on_one):
        sheets.append(folder / f"sheet-{first + at:03}.png")
        cells = [shown(data, str(first + at + n)) for n, data in enumerate(pictures[at:at + on_one])]
        if not draw(cells, size, across, sheets[-1])[1]:
            print("The browser could not draw the sheet.", file=sys.stderr)
            return None
    (folder / "found.json").write_text(json.dumps(items, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return sheets


def find(args):
    known = read(args)
    parts, lines = ask_all(args.search, args.page, args.country, time.monotonic() + WAIT)
    seen = {item["small"] for item in known}
    parts = [[item for item in part if not (item["small"] in seen or seen.add(item["small"]))] for part in parts]
    wanted = [item for part in shared(parts, args.most) for item in part]
    prints = {item.get("print") for item in known}
    fresh = []
    loaded = web.fetch([item["small"] for item in wanted], 25, web.readable)
    for item, data in zip(wanted, loaded):
        mark = isinstance(data, bytes) and hashlib.sha256(data).hexdigest()[:16]
        if mark and mark not in prints:             # the same screen under two addresses is shown once
            prints.add(mark)
            fresh.append((dict(item, print=mark), data))
    for address in args.page:
        if not any(item["page"] == address for item, _ in fresh) and not any(line.startswith(address) for line in lines):
            failed = [data for item, data in zip(wanted, loaded) if item["page"] == address and isinstance(data, Exception)]
            lines.append(f"{address}: skipped, " + (f"its pictures could not be loaded, {web.why(failed[0])}." if failed else "no picture large enough to read."))
    if not fresh and web.CLOSED not in lines:
        lines.append(web.nothing(loaded, "Nothing found. Search in other words, or name an app that is known for this step. "
                                         "After that go on without, and say so."))
    print("\n".join(lines), end="\n" * bool(lines))
    if not fresh:
        return 3
    first = len(known) + 1
    sheets = save(args.folder, known + [item for item, _ in fresh], [data for _, data in fresh], first, (150, 325), ACROSS, ON_ONE)
    if not sheets:
        return 3
    print("\n".join([str(sheet) for sheet in sheets] + index([item for item, _ in fresh], first)))
    return 0


def chosen(args):
    """The numbers from the sheets as (number, item, cell), at reading size, and a line for each that is missing.
    The pictures stay in the folder: the next look at them needs no network."""
    known = read(args)
    wrong = [str(n) for n in args.numbers if not 1 <= n <= len(known)]
    if wrong:
        args.wrong(f"Not on a sheet in {args.folder}: {', '.join(wrong)}")
    wanted = [(n, known[n - 1], args.folder / f"{known[n - 1]['print']}.large") for n in args.numbers]
    away = [one for one in wanted if not one[2].is_file()]
    loaded, lines = web.fetch([item["large"] for _, item, _ in away], WAIT, web.readable), []
    for (n, item, file), data in zip(away, loaded):
        if isinstance(data, bytes):
            file.write_bytes(data)
        else:
            reason = web.why(data) if data else "too small to read"
            lines.append(f"{n:>4}      {item['from']}: could not be loaded, {reason}. Run it again or take another number.")
    return [(n, item, shown(file.read_bytes(), f"{n} {item['from']}", None if item.get("whole") else n))
            for n, item, file in wanted if file.is_file()], lines + [web.CLOSED] * web.closed(loaded)


def named(cells, reports):
    """A line for each picture: its number, its app and page, and what was found in it."""
    return [index([item], n)[0] + WHAT.get(reports.get("pictures", {}).get(str(n)), "") for n, item, _ in cells]


def pick(args):
    cells, missing = chosen(args)
    reports, drawn, _ = draw([cell for *_, cell in cells], PHONE, min(4, len(cells)), args.capture, cut=True) if cells else ({}, False, "")
    if cells and not drawn:
        print("The browser could not draw the picture.", file=sys.stderr)
    if drawn:
        print("\n".join([str(args.capture)] + named(cells, reports)))
    print("\n".join(missing), end="\n" * bool(missing))
    apps = [item["from"] for _, item, _ in cells]
    for app in dict.fromkeys(apps):
        if apps.count(app) > 2:
            print(f"{apps.count(app)} of these are from one app, {app}. Two show its hand, a third teaches nothing new.")
    return 0 if drawn and not missing else 3


def beside(args):
    """Own pages are opened as they are, with the files next to them, and measured only for whether they show anything."""
    theirs, missing = chosen(args) if args.numbers else ([], [])
    servers, mine, frames = [], [], []
    try:
        for path in args.mine:
            label = html.escape(f"yours: {path.name}", quote=True)
            if not before_after.is_page(path):
                mine.append(shown(path.read_bytes(), f"yours: {path.name}"))
                continue
            frame = f"frame-{len(frames) + 1}"
            folder, route = capture_app.home(path, path.read_text(encoding="utf-8", errors="replace"))
            server = capture_app.serve(folder, {"frame": frame})
            threading.Thread(target=server.serve_forever, daemon=True).start()
            servers.append(server)
            frames.append((frame, path))
            mine.append(f'<figure><iframe id="{frame}" title="{label}" src="http://127.0.0.1:{server.server_port}{route}"></iframe>'
                        f"<figcaption>{label}</figcaption></figure>\n")
        half = len(theirs) // 2
        cells = [cell for *_, cell in theirs[:half]] + mine + [cell for *_, cell in theirs[half:]]
        reports, drawn, log = draw(cells, PHONE, len(cells), args.capture, len(frames), cut=True)
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()
    if not drawn:
        print("The browser could not draw the picture.\n" + log[-600:], file=sys.stderr)
        return 3
    print(args.capture)
    lines = named(theirs, reports)
    print("\n".join(lines[:half] + [f"      yours: {path.name}" for path in args.mine] + lines[half:] + missing))
    blank = [path.name for frame, path in frames if not reports.get(frame)]
    if blank:
        print(f"Nothing to see on {', '.join(blank)}. Open the page and look for an error in its script.")
    faults, _ = console.page_faults(((path.name, reports.get(frame)) for frame, path in frames), capture_app.unloaded(servers))
    print("\n".join(faults), end="\n" * bool(faults))
    return 3 if blank or missing else 0


def web_address(value):
    if not re.match(r"https?://[^\s/]+", value):
        raise argparse.ArgumentTypeError("Use an address that starts with https://")
    return value


def country(value):
    if not re.fullmatch("[A-Za-z]{2}", value):
        raise argparse.ArgumentTypeError("Use two letters, such as us, ph or jp")
    return value.lower()


def picture_file(value):
    if Path(value).suffix.lower() != ".png":
        raise argparse.ArgumentTypeError("Use a .png path")
    return Path(value)


def own_screen(value):
    path = Path(value)
    if not path.is_file() or not (before_after.is_page(path) or web.measure(path.read_bytes())):
        raise argparse.ArgumentTypeError(f"{value} is not an HTML page or a picture in PNG, JPEG or WebP")
    return path


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    verbs = parser.add_subparsers(dest="verb", required=True)
    for name, act, about in (("find", find, "Collect screens on numbered sheets"), ("pick", pick, "Show some of them at reading size"),
                             ("beside", beside, "Hang your own screens between them")):
        verb = verbs.add_parser(name, help=about)
        verb.set_defaults(act=act, wrong=verb.error)
        verb.add_argument("folder", type=Path, help="Scratch folder that keeps the sheets")
        if name == "find":
            verb.add_argument("--search", action="append", default=[], metavar="WORDS",
                              help="One step of the task in plain words, or the name of an app. Repeat for other wordings")
            verb.add_argument("--page", action="append", default=[], type=web_address, metavar="URL", help="A page whose pictures to take. Repeat for more")
            verb.add_argument("--country", type=country, metavar="CC", help="Ask the App Store of this country, such as ph")
            verb.add_argument("--most", type=int, default=MOST, help="Most screens of one search")
        else:
            verb.add_argument("numbers", type=int, nargs="+" if name == "pick" else "*", help="Numbers from the sheets")
            verb.add_argument("--capture", type=picture_file, required=True, metavar="PNG", help="Picture to save")
        if name == "beside":
            verb.add_argument("--mine", type=own_screen, action="append", required=True, metavar="FILE", help="Own HTML page or screenshot. Repeat for more")
    args = parser.parse_args()
    if args.verb == "find" and (not (args.search or args.page) or args.most < 1):
        args.wrong("Give --search WORDS or --page URL")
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
