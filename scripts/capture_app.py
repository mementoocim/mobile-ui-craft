"""Take pictures of an app's exported web build at real phone sizes, and measure them.

For Expo, Ionic, Capacitor and any other app with a web build in a folder. Not for Flutter, which
draws on a canvas. It opens the route you name, waits until the screen stands still, then uses the
same checks as preview_sizes.py. One size gives the screen alone and sharp, ready for
before_after.py. Several sizes share a sheet with captions. Nothing outside the folder is loaded
unless you add --network, because a tap in a build that reaches real servers changes real data.
Needs an installed Chrome, Chromium or Edge. Python 3.8+, no extra package.
"""

import argparse
import html
import http.server
import json
import mimetypes
from pathlib import Path
import re
import subprocess
import sys
import threading
from urllib.parse import quote, unquote, urlsplit

import console
import preview_sizes as sizes


KINDS = {".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json",
         ".html": "text/html", ".svg": "image/svg+xml", ".wasm": "application/wasm", ".woff2": "font/woff2"}
NOTES = "/.mobile-ui-craft"
FIRST = Path(__file__).with_name("first_screen.js")
ALONE = """
body{padding:0;display:block;overflow:hidden}
figure{border:0;border-radius:0;overflow:visible}
figcaption{display:none}
iframe{transform:scale(ZOOM);transform-origin:0 0}
"""
OFFLINE = "default-src 'self' data: blob: 'unsafe-inline' 'unsafe-eval' 'wasm-unsafe-eval'; form-action 'self'"
POLICY = re.compile(r"<meta[^>]+http-equiv\s*=\s*[\"']?content-security-policy[^>]*>", re.I)
# The color scheme is settled inside the files, so a checksum in the page would no longer fit them.
CHECKSUM = re.compile(r"(<(?:link|script)\b[^>]*?)\sintegrity\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", re.I)
# Runs before the app: passes on what went wrong and answers the color scheme question.
BEFORE = """<script>(function () {
  var dark = __DARK__, real = window.matchMedia.bind(window);
  function note(text) { fetch("__NOTES__", {method: "POST", body: String(text)}).catch(function () {}); }
  addEventListener("securitypolicyviolation", function (e) {
    try { note("blocked " + new URL(e.blockedURI).host); } catch (_) { /* inline code or data has no host */ }
  });
  window.matchMedia = function (query) {
    return real(String(query).replace(/\\(\\s*prefers-color-scheme\\s*:\\s*(dark|light)\\s*\\)/gi, function (_, asked) {
      return (asked.toLowerCase() === "dark") === dark ? "(min-width:0px)" : "(max-width:0px)";
    }));
  };
  // The picture is taken after the measurement. A line that is gone by then: it shows another screen.
  function watch() {
    var lines = document.body.innerText.split("\\n").filter(function (line) { return /\\S/.test(line) && !/\\d/.test(line); });
    (function again() {
      var now = document.body.innerText, gone = lines.find(function (line) { return now.indexOf(line) < 0; });
      if (gone) note("changed " + gone.trim()); else setTimeout(again, 50);
    })();
  }
  // Measure once the text has stood still for 0.6 seconds, or after 8. No text by then: nothing to measure.
  // A short text may be a loading line and gets 3 seconds. An app that failed and shows nothing gets 2.5.
  var shown = "", began = Date.now(), since = began, wait = __WAIT__;
  (function look() {
    var text = document.body ? document.body.innerText.trim() : "", now = Date.now();
    if (text !== shown) { shown = text; since = now; }
    var still = shown && now - since >= (shown.length < 120 ? 3000 : 600);
    var limit = !shown && (window.__mucErrors || []).length ? 2500 : 8000;
    if (now - began < wait || (!still && now - began < wait + limit)) return setTimeout(look, 100);
    if (shown) {
      if (!__TAPS__) setTimeout(watch, 1050);         // the audit measures 1.1 seconds after it has begun
      return document.body.appendChild(document.createElement("script")).text = __AUDIT__;
    }
    note(document.querySelector("canvas,flutter-view,flt-glass-pane") ? "canvas" : "empty");
    (window.__mucErrors || []).forEach(function (error) { note("error " + error); });
    setTimeout(function () { parent.postMessage({mobileUiCraft: __FRAME__, report: null}, "*"); }, 200);
  })();
})();</script>"""


def dressed(source, config):
    """The app's own page with the checks in front of its code."""
    first = [sizes.SIGHT, FIRST, sizes.AUDIT_SCRIPT] if config.get("first") else None
    audit = sizes.page_script({"frame": config["frame"], "taps": list(config.get("taps", ())), "textScale": config.get("textScale", 1.0),
                               "also": bool(first), "most": config.get("most")}, first)
    inside = lambda value: json.dumps(value).replace("</", "<\\/")
    start = (BEFORE.replace("__DARK__", inside(bool(config.get("dark")))).replace("__NOTES__", NOTES)
             .replace("__WAIT__", inside(1000 * config.get("wait", 0))).replace("__TAPS__", inside(bool(config.get("taps"))))
             .replace("__FRAME__", inside(config["frame"])).replace("__AUDIT__", inside(audit)))
    if config.get("dark"):
        start += "<style>:root{color-scheme:dark}</style>"
    if not config.get("network"):
        source = POLICY.sub("", source)
    source = CHECKSUM.sub(r"\1", source)
    head = re.search(r"<head\b[^>]*>", source, re.I) or re.search(r"<!doctype[^>]*>", source, re.I)
    at = head.end() if head else 0
    return source[:at] + sizes.CATCH_ERRORS + start + source[at:]


def home(page, source):
    """The folder to serve for one page and its address there. The pictures of a page may stand one or two folders up."""
    page = page.resolve()
    above = max((len(up) // 3 for up in re.findall(r"[\"'(]((?:\.\./)+)", source)), default=0)
    root = page.parents[min(above, len(page.parents) - 1)]
    return root, "/" + quote(page.relative_to(root).as_posix())


def route(value):
    """The address of a screen in the app, with or without its first slash."""
    if re.match(r"[A-Za-z]:[/\\]", value):
        raise argparse.ArgumentTypeError(f"{value} is a path on this computer. Git Bash on Windows makes one of a route. "
                                         "Write it without the first slash, such as orders")
    return "/" + value.lstrip("/")


def serve(folder, config):
    """Serve one build to one frame on this computer only. The caller starts and stops it."""
    root = Path(folder).resolve()

    def find(path, page):
        """The file for a path, never outside the build. A route that is no file gets the app's first page. A missing page is missing."""
        wanted = unquote(path).lstrip("/")
        for name in (wanted, wanted + ".html", wanted + "/index.html"):
            try:
                file = (root / name).resolve()
                if file.is_file() and root in file.parents:
                    return file
            except (OSError, ValueError):
                break
        first = root / "index.html"
        return first if page and first.is_file() and not wanted.lower().endswith((".html", ".htm")) else None

    class Handler(http.server.BaseHTTPRequestHandler):
        def reply(self, status, body=b"", kind="text/plain"):
            self.send_response(status)
            self.send_header("Content-Type", kind + ("; charset=utf-8" if kind.startswith("text/") else ""))
            self.send_header("Content-Length", str(len(body)))
            if not config.get("network"):
                self.send_header("Content-Security-Policy", OFFLINE)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = urlsplit(self.path).path
            self.server.asked.append(path)
            page = "text/html" in self.headers.get("Accept", "")
            file = find(path, page)
            if file is None:
                self.server.missing.append(path)
                if not page:
                    return self.reply(404)
                gone = f"<!doctype html><title>Not there</title><p>Not there: {html.escape(unquote(path))}"
                return self.reply(404, dressed(gone, config).encode("utf-8"), "text/html")
            kind = KINDS.get(file.suffix.lower()) or mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            body = file.read_bytes()
            if kind in ("text/html", "text/css", "text/javascript"):
                text = body.decode("utf-8", "replace")
                text = sizes.one_theme(text, bool(config.get("dark")))
                body = (dressed(text, config) if kind == "text/html" else text).encode("utf-8")
            self.reply(200, body, kind)

        def do_POST(self):
            text = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8", "replace")
            if self.path != NOTES:
                return self.reply(404)
            self.server.notes.append(text[:200])
            self.reply(204)

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.asked, server.missing, server.notes = [], [], []
    return server


def unloaded(servers):
    """The files a page asked for that are not there, then the other computers it was not let through to."""
    return (sorted({path for server in servers for path in server.missing} - {"/favicon.ico"})
            + sorted({note[8:] for server in servers for note in server.notes if note.startswith("blocked ")}))


def sheet(frames, route, servers, style=""):
    """One page with a frame for each size or tap. Every frame has its own address and storage."""
    page = [sizes.HEADER.replace("frame-src about:;", "frame-src http://127.0.0.1:*;", 1)
            .replace("</style></head>", style + "</style></head>", 1), sizes.COLLECT]
    for i, (frame, server) in enumerate(zip(frames, servers), 1):
        label = html.escape(frame[0], quote=True)
        address = html.escape(f"http://127.0.0.1:{server.server_port}{route}", quote=True)
        page.append(f'<figure><figcaption>{label}</figcaption><iframe id="frame-{i}" title="{label}" '
                    f'width="{frame[1]}" height="{frame[2]}" src="{address}"></iframe></figure>\n')
    return "".join(page) + "</body></html>\n"


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("build", type=Path, help="Folder of the exported web build, with index.html in it")
    parser.add_argument("route", type=route, help="Screen to open, for example orders")
    parser.add_argument("output", type=Path, help="New .png file")
    parser.add_argument("--sizes", type=sizes.parse_sizes, default=sizes.SIZES, metavar="WxH,...",
                        help="Viewports in CSS pixels. One, such as 390x844, gives the screen alone, after any taps")
    parser.add_argument("--tap", action="append", default=[], metavar="SELECTOR",
                        help="Click this element and show the result at one size. Repeat for a sequence")
    parser.add_argument("--text-scale", type=float, default=1.0, metavar="N", help="Approximate a larger system text size")
    parser.add_argument("--dark", action="store_true", help="Answer the app's color scheme question with dark, not light")
    parser.add_argument("--wait", type=float, default=0, metavar="SECONDS", help="Give a slow screen this long before looking, up to 20")
    parser.add_argument("--network", action="store_true", help="Let the app reach its servers. Taps then change real data")
    parser.add_argument("--audit", action="store_true", help="Print measured layout problems")
    parser.add_argument("--force", action="store_true", help="Replace an earlier picture")
    args = parser.parse_args()
    if not (args.build / "index.html").is_file():
        parser.error(f"{args.build} has no index.html. Export the web build first, for example with npx expo export -p web")
    if args.output.suffix.lower() != ".png" or (args.output.exists() and not args.force):
        parser.error("Choose a new .png path, or add --force.")
    if not 0.5 <= args.text_scale <= 4:
        parser.error("Use a text scale from 0.5 to 4.")
    if not 0 <= args.wait <= 20:
        parser.error("Use a wait from 0 to 20 seconds.")
    browser = sizes.find_browser()
    if not browser:
        print("No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER.", file=sys.stderr)
        return 3

    address = quote(args.route, safe="/?&=#%:,+@[]()!$'*;~")
    frames = sizes.frames_for([("app", "")], args.sizes, args.tap)
    window = (max(560, sum(f[1] + 22 for f in frames) + 20 * (len(frames) + 1)), max(f[2] for f in frames) + 100)
    style = ""
    if len(args.sizes) == 1:
        frames, (width, height) = frames[-1:], args.sizes[0]
        zoom = 2 if width >= 280 else 3             # browsers keep a window at least 500 wide
        window, style = (zoom * width, zoom * height), ALONE.replace("ZOOM", str(zoom))
    servers = [serve(args.build, {"frame": f"frame-{i}", "taps": frame[4], "textScale": args.text_scale,
                                  "dark": args.dark, "network": args.network, "wait": args.wait}) for i, frame in enumerate(frames, 1)]
    try:
        for server in servers:
            threading.Thread(target=server.serve_forever, daemon=True).start()
        if args.output.exists():
            args.output.unlink()
        report, captured, log = sizes.render(browser, sheet(frames, address, servers, style), window, len(frames), args.output)
    except (OSError, subprocess.TimeoutExpired) as error:
        print(f"The browser did not finish: {error}", file=sys.stderr)
        return 3
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()

    if captured:
        print(args.output)
    else:
        print("The browser could not take the picture.\n" + log[-600:], file=sys.stderr)
    text, missing = sizes.describe(frames, report)
    faults, missed = console.page_faults(("", one) for one in report.values())
    if args.audit or missing:
        print(text)
    elif faults:
        print("\n".join(faults))
    notes = sorted({note for server in servers for note in server.notes})
    for title, lines in (
            ("The app said", [n[6:] for n in notes if n.startswith("error ")]),
            ("Not in the build", sorted({path for server in servers for path in server.missing} - {"/favicon.ico"})),
            ("Not loaded", [n[8:] for n in notes if n.startswith("blocked ")])):
        if lines:
            print(f"{title}: {', '.join(lines)}")
    if any(n.startswith("blocked ") for n in notes):
        print("Pictures are taken offline. Use fixed sample data, or add --network if this build cannot change real records.")
    if "canvas" in notes:
        print("This app draws on a canvas, as Flutter does, so nothing in it can be tapped or measured here. "
              "Use the project's screenshot tests, a simulator or an emulator.")
    if "empty" in notes:
        print("The app showed no text. If it was still loading, add --wait and the seconds this screen needs.")
    changed = [n[8:] for n in notes if n.startswith("changed ")]
    if changed:
        print(f"The screen changed between the measurement and the picture. It first said: {changed[0]}\n"
              "Take it again with --wait and the seconds this screen needs.")
    return 0 if captured and not (missing or missed or changed) else 3


if __name__ == "__main__":
    sys.exit(main())
