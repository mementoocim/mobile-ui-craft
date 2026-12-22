"""Put real app screens for one job on a single sheet, with the source of each.

--search asks the App Store and Lazyweb, both free and without an account. --page takes the
pictures of a page you name, such as a store page or a help article. The words and addresses
you give are all that is sent. A site that refuses is skipped, never asked twice.
Python 3.8+, no extra package. --capture runs an installed Chrome, Chromium or Edge.
"""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import html
from html.parser import HTMLParser
import http.client
import ipaddress
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.error
from urllib.parse import urlencode, urljoin, urlparse
import urllib.request

import before_after
import console
import preview_sizes


STORE = "https://itunes.apple.com/search"
LIBRARY = "https://www.lazyweb.com/mcp/public"
WAIT, PATIENCE = 14, 5              # seconds for all pages, and for one silent answer. A whole run waits no longer than both together
SMALLEST = 240                      # pixels on the short side that still let someone read a screen
FROM_ONE = 14                       # pictures looked at from one page, badges and logos among them
PHONE, WIDE, TALL, GAP = 232, 480, 503, 16
STYLE = f"""
figure{{width:{PHONE}px;border-radius:0;border:0;background:none;overflow:visible}}
figure.wide{{width:{WIDE}px}}
figcaption{{border:0;padding:6px 0 0;height:46px;overflow:hidden;font-weight:400;line-height:19px}}
figcaption b,figcaption a{{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:inherit}}
.shot{{display:block;width:100%;height:{TALL}px;object-fit:contain;object-position:top left}}
body{{gap:{GAP}px}}
"""
FAILED = (OSError, http.client.HTTPException, ValueError, LookupError, TypeError)


def download(address, until, body=None, limit=15_000_000):
    """The answer in full, or an error once the time is up. A page that drips along counts as silent."""
    left = min(PATIENCE, until - time.monotonic())
    if left <= 0:
        raise TimeoutError
    result, begun, done = [], threading.Event(), threading.Event()
    headers = {"User-Agent": "design-reference-check/1.0",
               "Accept": "application/json, text/event-stream" if body else "text/html, application/json, image/webp, image/jpeg, image/png"}
    if body:
        headers["Content-Type"] = "application/json"

    def fetch():
        parts, size = [], 0
        with urllib.request.urlopen(urllib.request.Request(address, data=body, headers=headers), timeout=left) as answer:
            begun.set()
            while True:
                part = answer.read1(65536)
                if not part:
                    return b"".join(parts)
                parts.append(part)
                size += len(part)
                if time.monotonic() > until:
                    raise TimeoutError
                if size > limit:
                    raise ValueError("the answer is too large")

    def run():
        try:
            result.append(fetch())
        except Exception as problem:        # raised again below, in the thread that waits for it
            result.append(problem)
        begun.set()
        done.set()

    # In a thread that can be left behind: a slow name lookup and headers that drip along heed no timeout.
    threading.Thread(target=run, daemon=True).start()
    if not begun.wait(left) or not done.wait(max(0, until - time.monotonic())):
        raise TimeoutError
    if isinstance(result[0], Exception):
        raise result[0]
    return result[0]


def why(problem):
    if isinstance(problem, urllib.error.HTTPError):
        return f"the site answered {problem.code}"
    if isinstance(getattr(problem, "reason", problem), (TimeoutError, socket.timeout)):
        return "no answer in time"
    if isinstance(problem, (OSError, http.client.HTTPException)):
        return f"not reachable: {getattr(problem, 'reason', None) or problem or type(problem).__name__}"
    return "the answer was not readable"


class Page(HTMLParser):
    """Collects the title and, for every picture on the page, the files it can be loaded from."""

    def __init__(self, source):
        super().__init__()
        self.groups, self.together, self.title, self.titled = [], None, "", False
        self.feed(source)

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


def measure(data):
    """(kind, width, height) of a PNG, JPEG or WebP file, or None."""
    number = lambda at, count=2, order="big": int.from_bytes(data[at:at + count], order)     # noqa: E731
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return "png", number(16, 4), number(20, 4)
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP" and len(data) >= 25:
        if data[12:16] == b"VP8X":
            return "webp", number(24, 3, "little") + 1, number(27, 3, "little") + 1
        if data[12:16] == b"VP8 ":
            return "webp", number(26, 2, "little") & 0x3FFF, number(28, 2, "little") & 0x3FFF
        if data[12:16] == b"VP8L":
            bits = number(21, 4, "little")
            return "webp", (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    if data[:2] == b"\xff\xd8":
        at = 2
        while at + 9 <= len(data) and data[at] == 0xFF:
            if 0xC0 <= data[at + 1] <= 0xCF and data[at + 1] not in (0xC4, 0xC8, 0xCC):
                return "jpeg", number(at + 7), number(at + 5)
            at += 2 + number(at + 2)
    return None


def readable(shot):
    """Large enough to read, and not a logo or an app icon."""
    return bool(shot) and min(shot[1:]) >= SMALLEST and not 0.87 < shot[1] / shot[2] < 1.15


def gather(pages, limit=12, until=None):
    """Pictures from addresses or from what search() found, and a line for each source that gave none."""
    until = until or time.monotonic() + WAIT
    with ThreadPoolExecutor(8) as readers, ThreadPoolExecutor(8) as loaders:
        def load(address):
            try:
                data = download(address, until)
                return data, measure(data)
            except FAILED as problem:
                return problem, None

        def read(source):
            if isinstance(source, str):
                markup = download(source, until).decode("utf-8", "replace")
                title = " ".join(Page(markup).title.replace("\u200e", "").split())
                source = {"page": source, "title": title or source, "note": "", "pictures": pictures(markup, source)}
            shots = [(address, *found) for address, found in zip(source["pictures"], loaders.map(load, source["pictures"][:FROM_ONE]))]
            good = [{**{k: source[k] for k in ("page", "title")}, "note": source.get("note", ""), "address": address,
                     "data": data, "kind": shot[0], "width": shot[1], "height": shot[2]} for address, data, shot in shots if readable(shot)]
            if not good:
                broken = next((data for _, data, _ in shots if isinstance(data, Exception)), None)
                return why(broken) if broken else "no picture large enough to read"
            return sorted(good, key=lambda item: item["height"] < 1.6 * item["width"])      # phone screens first

        def answer(source):
            try:
                return read(source)
            except FAILED as problem:
                return why(problem)

        answers = list(readers.map(answer, pages))
    names = [page if isinstance(page, str) else page["page"] for page in pages]
    skipped = [f"{name}: skipped, {found}" for name, found in zip(names, answers) if isinstance(found, str)]
    rows = [found for found in answers if not isinstance(found, str)]
    turns = sorted(((turn, row) for row, found in enumerate(rows) for turn in range(len(found))))[:limit]
    return [rows[row][turn] for row, turn in sorted((row, turn) for turn, row in turns)], skipped


def store(words, until):
    """Apps for these words. Those in wide use keep the store's order, the rest follow."""
    found = json.loads(download(f"{STORE}?{urlencode({'term': words, 'entity': 'software', 'limit': 15})}", until))["results"]
    found = sorted((app for app in found if app.get("screenshotUrls")), key=lambda app: app.get("userRatingCount", 0) < 100)
    return [{"page": app["trackViewUrl"].split("?")[0], "title": app["trackName"],
             "note": f"{app.get('userRatingCount', 0):,} ratings, {app.get('primaryGenreName', 'app')}",
             "pictures": [re.sub(r"/\d+x\d+bb[^/]*$", "/600x1300bb.jpg", address) for address in app["screenshotUrls"][:6]]} for app in found[:5]]


def library(words, until):
    """Pages of real screens for these words. The search always answers something, so most of the words must be there."""
    call = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "lazyweb_search", "arguments": {"search_query": words}}}
    text = download(LIBRARY, until, json.dumps(call).encode()).decode("utf-8")
    if not text.lstrip().startswith("{"):       # the same answer as an event stream
        text = [line[5:] for line in text.splitlines() if line.startswith("data:")][-1]
    pages = json.loads(json.loads(text)["result"]["content"][0]["text"])["results"]
    wanted = set(re.findall(r"\w{3,}", words.lower()))

    def fits(page):
        said = json.dumps([page.get(key) for key in ("title", "description", "headings", "excerpt")], ensure_ascii=False).lower()
        return sum(bool(re.search(rf"\b{word}", said)) for word in wanted) * 2 > len(wanted)
    return [page["url"] for page in pages if fits(page)][:2]


def search(words, until=None):
    """What the two searches found, ready for gather(), and a line for each that stopped answering. Takes one wording or several."""
    wordings, found = [words] if isinstance(words, str) else words, {}
    until = until or time.monotonic() + WAIT

    def ask(name, site):
        """All wordings one after another, up to the first that gets no answer."""
        for i, wording in enumerate(wordings):
            try:
                found[i, name] = site(wording, min(until, time.monotonic() + PATIENCE))
            except FAILED as problem:
                left = " for " + ", ".join(f'"{one}"' for one in wordings[i:]) if i else ""
                hint = ". It limits searches, so try again in a minute" if name == "App Store" and "answered" in why(problem) else ""
                return f"{name} search{left}: skipped, {why(problem)}{hint}"

    names = ("App Store", "Lazyweb")
    with ThreadPoolExecutor(2) as pool:
        skipped = [line for line in pool.map(ask, names, (store, library)) if line]
    return [page for i in range(len(wordings)) for name in names for page in found.get((i, name), [])], skipped


def is_wide(item):
    return item["height"] < 1.15 * item["width"]


def sheet(items, today):
    """One self-contained page. Every picture is inside it, so opening it asks nobody for anything."""
    parts = [preview_sizes.HEADER.replace("</style></head>", STYLE + '</style><meta name="referrer" content="no-referrer"></head>', 1),
             f"<header><strong>Real app screens · opened {today.isoformat()}</strong><span>For ideas. The pictures belong to their owners.</span></header>"]
    for number, item in enumerate(items, 1):
        title, page = html.escape(item["title"], quote=True), html.escape(item["page"], quote=True)
        data = base64.b64encode(item["data"]).decode("ascii")
        parts.append(f'<figure{" class=wide" if is_wide(item) else ""}><img class="shot" alt="{title}" src="data:image/{item["kind"]};base64,{data}">'
                     f'<figcaption><b>{number} · {title}</b><a href="{page}">{html.escape(item["note"]) or page}</a></figcaption></figure>\n')
    return "".join(parts) + before_after.DRAWN + "</body></html>\n"


def window(items):
    """A window that holds the whole sheet, six phones across."""
    across = 6 * PHONE + 5 * GAP
    rows, used = 1, 0
    for item in items:
        width = WIDE if is_wide(item) else PHONE
        if used and used + GAP + width > across:
            rows, used = rows + 1, 0
        used += width + (GAP if used else 0)
    return across + 48, 80 + rows * (TALL + 52 + GAP)


def web_address(value):
    if not re.match(r"https?://[^\s/]+", value):
        raise argparse.ArgumentTypeError("Use an address that starts with https://")
    return value


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("output", type=Path, help="New .html sheet")
    parser.add_argument("--search", action="append", default=[], metavar="WORDS",
                        help="The job in a few plain words, such as \"stock count barcode\". Repeat for another wording")
    parser.add_argument("--page", action="append", default=[], type=web_address, metavar="URL", help="A page whose pictures to take. Repeat for more")
    parser.add_argument("--limit", type=int, default=12, help="Most pictures on the sheet")
    parser.add_argument("--capture", type=Path, metavar="PNG", help="Save a picture of the sheet")
    parser.add_argument("--force", action="store_true", help="Replace earlier output files")
    args = parser.parse_args()
    outputs = [path for path in (args.output, args.capture) if path]
    if not (args.search or args.page) or args.limit < 1:
        parser.error("Give --search WORDS or --page URL, and a limit of 1 or more.")
    if args.output.suffix.lower() not in (".html", ".htm") or (args.capture and args.capture.suffix.lower() != ".png"):
        parser.error("Use a .html output and a .png path for --capture.")
    for path in outputs:
        if path.exists() and not args.force:
            parser.error(f"{path} already exists. Add --force to replace it.")
    until = time.monotonic() + WAIT + PATIENCE
    pages, (found, skipped) = list(args.page), search(args.search, until)
    for page in found:
        if page not in pages:
            pages.append(page)
    items, more = gather(pages, args.limit, until) if pages else ([], [])
    for number, item in enumerate(items, 1):
        print("  ".join(part for part in (str(number), item["title"], item["note"], item["page"]) if part))
    print("\n".join(skipped + more))
    if not items:
        print("No pictures. Go on without them and say so in the hand-off.")
        return 3
    page = sheet(items, date.today())
    args.output.write_text(page, encoding="utf-8")
    if args.capture:
        browser = preview_sizes.find_browser()
        try:
            drawn = bool(browser) and preview_sizes.render(browser, page, window(items), 0, args.capture)[1]
        except (OSError, subprocess.TimeoutExpired):
            drawn = False
        if not drawn:
            print(f"{args.output} is ready, but its picture could not be made. Open the sheet in a browser.", file=sys.stderr)
            return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
