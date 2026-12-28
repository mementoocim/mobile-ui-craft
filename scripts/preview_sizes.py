"""Review trusted mobile HTML mockups at real CSS sizes. The files next to a mockup are put into the sheet.

One file shows three phone sizes. --compare shows several files at one size.
--tap shows one file before and after each tap. --capture and --audit run an
installed Chrome, Chromium or Edge, so no extra package is needed. Python 3.8+.
"""

import argparse
import base64
import glob
import html
import http.server
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import unquote

import console


SIZES = ((320, 640), (390, 844), (430, 932))
AUDIT_SCRIPT = Path(__file__).with_name("preview_audit.js")
SIGHT = Path(__file__).with_name("sight.js")
CATCH_ERRORS = (
    "<script>window.__mucErrors=[];addEventListener('error',function(e){"
    "__mucErrors.push(e.message||'A resource failed to load')},true);"
    "addEventListener('unhandledrejection',function(e){__mucErrors.push(e.reason)})</script>"
)
HEADER = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; frame-src about:;
  script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:;
  font-src data:; media-src data: blob:; base-uri 'none'; form-action 'none'">
<title>Mobile UI Craft · Preview</title>
<style>
body{margin:0;padding:20px;background:#eeefef;color:#252528;
     font:14px system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:20px;align-items:flex-start}
figure{margin:0;max-width:100%;overflow:auto;border-radius:14px;background:#fff;border:1px solid #d9dbdc}
figcaption{font-weight:600;padding:10px 16px;border-bottom:1px solid #e5e5e5;font-variant-numeric:tabular-nums}
iframe{display:block;border:none;background:white}
header{flex-basis:100%;display:flex;align-items:center;gap:18px;flex-wrap:wrap;color:#505153}
header strong{margin-right:auto}
header label{display:flex;align-items:center;gap:6px;cursor:pointer;min-height:36px}
header input{accent-color:#17181a;width:18px;height:18px}
body:has(#gray:checked) iframe{filter:grayscale(1)}
body:has(#squint:checked) iframe{filter:grayscale(1) blur(7px)}
@media(max-width:460px){body{padding:8px;justify-content:center}}
</style></head><body>
"""
COLLECT = """<script>
addEventListener("message", function (e) {
  var id = e.data && e.data.mobileUiCraft, frame = document.getElementById(id), one = {};
  if (!frame || e.source !== frame.contentWindow) return;
  one[id] = e.data.report;
  if (location.protocol === "http:") fetch(location.pathname + "/report", {method: "POST", body: JSON.stringify(one)});
});
</script>
"""


MEDIA = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "avif": "image/avif", "gif": "image/gif", "svg": "image/svg+xml",
         "woff2": "font/woff2", "woff": "font/woff", "ttf": "font/ttf", "otf": "font/otf", "mp4": "video/mp4", "webm": "video/webm"}
NAMED = re.compile(r"""([\"'(=]\s*|,\s+)([^\"'()<>=,\n]{1,300}?\.(%s))(?:\?[^\"')\s#>]*)?(?=[\"')#\s>])""" % "|".join(MEDIA), re.I)
ANSWERS = {True: "(min-width:0px)", False: "(max-width:0px)"}


def whole(path):
    """A page with the files that lie next to it put into it. The sheets hold copies of a page, and a copy can load nothing."""
    page, late = Path(path), []

    def near(address, folder):
        """The file that an address in the page means, or None when it is gone or on another computer."""
        name = unquote(re.split("[?#]", html.unescape(address))[0])
        if re.match(r"[\w+.-]+:|//|$", name):
            return None
        try:
            file = (page.parent if name[0] == "/" else folder) / name.lstrip("/")
            return file if file.is_file() else None
        except (OSError, ValueError):
            return None

    def media(text, folder):
        """Pictures, fonts and films as data, wherever markup, styles or a script name one."""
        def one(found):
            file = near(found[2], folder)
            return f"{found[1]}data:{MEDIA[found[3].lower()]};base64,{base64.b64encode(file.read_bytes()).decode('ascii')}" if file else found[0]
        return NAMED.sub(one, text)

    def said(tag, name):
        """What an attribute of a tag says, in its quotation marks."""
        value = re.search(rf"\s{name}\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)", tag, re.I)
        return value[1] if value else ""

    def linked(tag, name):
        return near(said(tag, name).strip("\"' "), page.parent)

    def styles(found):
        file = said(found[0], "rel").strip("\"' ").lower() == "stylesheet" and linked(found[0], "href")
        meant = said(found[0], "media")
        return f"<style{meant and f' media={meant}'}>{media(file.read_text(encoding='utf-8-sig', errors='replace'), file.parent)}</style>" if file else found[0]

    def script(found):
        file = linked(found[1], "src")
        if not file:
            return found[0]
        kind = ' type="module"' if re.search(r"\bmodule\b", found[1], re.I) else ""
        text = f"<script{kind}>{file.read_text(encoding='utf-8-sig', errors='replace')}".replace("</script", "<\\/script") + "</script>"
        if re.search(r"\bdefer\b", found[1], re.I) and not kind:
            late.append(text)
            return ""
        return text
    source = page.read_text(encoding="utf-8-sig")
    source = re.sub(r"<link\b[^>]*>", styles, source, flags=re.I)
    source = re.sub(r"<script\b([^>]*)>\s*</script>", script, source, flags=re.I)
    return media(source + "".join(late), page.parent)


def one_theme(source, dark=False):
    """Settle the color scheme in this copy. Left open, the theme of this computer decides the picture.

    Browser flags for it vary by version.
    """
    theme = "dark" if dark else "light"
    source = re.sub(r"\(\s*prefers-color-scheme\s*:\s*(dark|light)\s*\)",
                    lambda asked: ANSWERS[asked.group(1).lower() == theme], source, flags=re.I)
    both = re.compile(r"\b(?:light\s+dark|dark\s+light)\b", re.I)
    return re.sub(r"<meta\b[^>]*\bcolor-scheme\b[^>]*>|(?<![\w-])color-?scheme[\"']?\s*:\s*[\"']?[^;}\"'<]*",
                  lambda found: both.sub(theme, found.group()), source, flags=re.I)


def page_script(config, scripts=None):
    """What runs inside a page: the functions that tell what can be seen, then each script with its settings."""
    if scripts is None:
        scripts = [SIGHT, AUDIT_SCRIPT]
    parts = [path.read_text(encoding="utf-8") for path in scripts]
    return "\n".join(parts).replace("__CONFIG__", json.dumps(config).replace("</", "<\\/"))


def instrument(source, frame, taps=(), text_scale=1.0, dark=False, measure=True):
    """Add the read-only checks without disturbing the doctype. With measure=False the page only says when it stands still."""
    source = one_theme(source, dark)
    config = {"frame": frame, "taps": list(taps), "textScale": text_scale, "still": not measure}
    script = page_script(config, None if measure else [AUDIT_SCRIPT])
    head = re.search(r"<head\b[^>]*>", source, re.I) or re.search(r"<!doctype[^>]*>", source, re.I)
    at = head.end() if head else 0
    scheme = "<style>:root{color-scheme:dark}</style>" if dark else ""
    return source[:at] + CATCH_ERRORS + scheme + source[at:] + "<script>" + script + "</script>"


def frames_for(previews, sizes=SIZES, taps=()):
    """List (title, width, height, source, taps) for each frame."""
    if len(previews) > 1:
        w, h = sizes[0] if len(sizes) == 1 else sizes[1]
        return [(f"{i:02} · {name}", w, h, src, taps) for i, (name, src) in enumerate(previews, 1)]
    source = previews[0][1]
    if taps:
        w, h = sizes[0] if len(sizes) == 1 else sizes[1]
        steps = [("Start", ())] + [(f"After tapping {t}", taps[:i]) for i, t in enumerate(taps, 1)]
        return [(title, w, h, source, done) for title, done in steps]
    return [(f"{w} × {h}", w, h, source, ()) for w, h in sizes]


def comparison(previews, sizes=SIZES, taps=(), text_scale=1.0, squint=False, dark=False):
    """Keep every viewport at its actual CSS dimensions, including on narrow hosts."""
    frames = frames_for(previews, sizes, taps)
    title = "Layout comparison" if len(previews) > 1 else "States" if taps else "Sizes"
    if len({(f[1], f[2]) for f in frames}) == 1:
        title += f" · {frames[0][1]} × {frames[0][2]}"
    if dark:
        title += " · dark"
    if text_scale != 1:
        title += f" · text at {text_scale:g}×"
    checked = " checked" if squint else ""
    parts = [
        HEADER,
        f"<header><strong>{title}</strong>"
        '<label><input type="checkbox" id="gray">Grayscale</label>'
        f'<label><input type="checkbox" id="squint"{checked}>Squint</label></header>',
        COLLECT,
    ]
    for i, (label, width, height, source, done) in enumerate(frames, 1):
        label = html.escape(label, quote=True)
        escaped = html.escape(instrument(source, f"frame-{i}", done, text_scale, dark), quote=True)
        parts.append(
            f'<figure><figcaption>{label}</figcaption>'
            f'<iframe id="frame-{i}" title="{label}" width="{width}" height="{height}" '
            f'sandbox="allow-scripts" srcdoc="{escaped}"></iframe></figure>\n'
        )
    return "".join(parts) + "</body></html>\n"


def find_browser():
    """Locate an installed Chromium-family browser on Linux, macOS, Windows or WSL."""
    chosen = os.environ.get("MOBILE_UI_CRAFT_BROWSER") or os.environ.get("CHROME_PATH")
    if chosen:
        return chosen if Path(chosen).is_file() else shutil.which(chosen)
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "chrome", "microsoft-edge", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    places = [f"/Applications/{app}.app/Contents/MacOS/{app}"
              for app in ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser")]
    for key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(key):
            places += [os.path.join(os.environ[key], *tail) for tail in (
                ("Google", "Chrome", "Application", "chrome.exe"),
                ("Microsoft", "Edge", "Application", "msedge.exe"))]
    home = Path.home()
    for cache in (os.environ.get("PLAYWRIGHT_BROWSERS_PATH"), home / ".cache/ms-playwright",
                  home / "Library/Caches/ms-playwright", home / "AppData/Local/ms-playwright"):
        if cache:
            for tail in ("chrome-linux*/chrome", "chrome-mac*/*.app/Contents/MacOS/*", "chrome-win*/chrome.exe"):
                places += sorted(glob.glob(os.path.join(str(cache), "chromium-*", tail)), reverse=True)
    return next((p for p in places if os.path.isfile(p)), None)


def render(browser, page, window, expected, shot):
    """Load the page once in real time, wait for every frame to report, then save the screenshot.

    The page is served to the browser from a private loopback address. The load event is held
    open until the reports arrive, so layout code and fonts have really run.
    """
    reports, finished, token = {}, threading.Event(), "/" + secrets.token_hex(12)
    # The review page on disk allows no network. This copy may reach only its own address.
    page = page.replace("default-src 'none';", "default-src 'none'; connect-src 'self';", 1)
    page = page.replace("img-src data: blob:;", "img-src data: blob: 'self';", 1)
    page = page.replace("</body></html>", f'<img src="{token}/hold" alt="" hidden></body></html>')

    class Handler(http.server.BaseHTTPRequestHandler):
        def reply(self, status, body=b"", kind="text/html; charset=utf-8"):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == token:
                self.reply(200, page.encode("utf-8"))
            elif self.path == token + "/hold":
                finished.wait(30)
                time.sleep(0.2)
                self.reply(204)
            else:
                self.reply(404)

        def do_POST(self):
            if self.path != token + "/report":
                return self.reply(404)
            reports.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.reply(204)
            if len(reports) >= expected:
                finished.set()

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    # Windows can hold profile files open briefly after the browser exits.
    options = {"ignore_cleanup_errors": True} if sys.version_info >= (3, 10) else {}
    try:
        with tempfile.TemporaryDirectory(prefix="mobile-ui-craft-", **options) as profile:
            target = shot.resolve() if shot else Path(profile) / "unused.png"
            # Letters are smoothed in gray, as on a phone. Windows would do it in color.
            command = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--disable-lcd-text", "--no-first-run",
                       "--no-default-browser-check", "--disable-extensions", "--mute-audio",
                       "--disable-background-networking", "--disable-component-update", "--disable-sync",
                       "--no-proxy-server", f"--user-data-dir={profile}",
                       f"--window-size={window[0]},{window[1]}", f"--screenshot={target}"]
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                command.append("--no-sandbox")
            command.append(f"http://127.0.0.1:{server.server_port}{token}")
            done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
            return reports, target.is_file(), done.stderr.decode("utf-8", "replace")
    finally:
        finished.set()
        server.shutdown()
        server.server_close()


def describe(frames, report):
    """Plain-text findings. A frame without a report is a failure, never a pass."""
    lines, missing = [], 0
    for i, frame in enumerate(frames, 1):
        result = report.get(f"frame-{i}")
        if result is None:
            missing += 1
            lines.append(f"{frame[0]}: NOT CHECKED. The frame did not report back.")
            continue
        total = sum(result["counts"].values())
        lines.append(f"{frame[0]}: {total} to look at" if total else f"{frame[0]}: nothing flagged")
        for f in result["findings"]:
            lines.append(f"  {f['kind']}: {f['where']} {f['detail']}".replace("  ", " ").rstrip())
        for kind, count in result["counts"].items():
            shown = sum(f["kind"] == kind for f in result["findings"])
            if count > shown:
                lines.append(f"  {kind}: {count - shown} more")
    return "\n".join(lines), missing


def parse_sizes(value):
    try:
        sizes = tuple(tuple(int(n) for n in re.split("[x×]", part.strip())) for part in value.split(","))
    except ValueError:
        sizes = ()
    if not sizes or any(len(s) != 2 or not all(200 <= n <= 3000 for n in s) for s in sizes):
        raise argparse.ArgumentTypeError("Use sizes such as 320x640,844x390,820x1180")
    return sizes


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("preview", type=Path, help="Trusted UTF-8 HTML")
    parser.add_argument("output", type=Path, help="New .html file for local review")
    parser.add_argument("--compare", type=Path, nargs="+", default=[],
                        help="Other trusted HTML previews to show at the same size")
    parser.add_argument("--sizes", type=parse_sizes, default=SIZES, metavar="WxH,...",
                        help="Viewports in CSS pixels, for example 844x390,820x1180")
    parser.add_argument("--tap", action="append", default=[], metavar="SELECTOR",
                        help="Click this element and show the result. Repeat for a sequence")
    parser.add_argument("--text-scale", type=float, default=1.0, metavar="N",
                        help="Approximate a larger system text size, for example 1.5")
    parser.add_argument("--squint", action="store_true", help="Start blurred and gray to compare structure")
    parser.add_argument("--dark", action="store_true", help="Show the prefers-color-scheme: dark version")
    parser.add_argument("--capture", type=Path, metavar="PNG", help="Save a screenshot of the page")
    parser.add_argument("--audit", action="store_true",
                        help="Print measured layout problems, including clipping, contrast and target size")
    parser.add_argument("--force", action="store_true", help="Replace earlier output files. Never replaces an input")
    args = parser.parse_args()
    inputs = [args.preview, *args.compare]
    if any(p.suffix.lower() not in {".html", ".htm"} for p in [*inputs, args.output]):
        parser.error("Use HTML files for both input and output.")
    if args.capture and (args.capture.suffix.lower() != ".png" or (args.capture.exists() and not args.force)):
        parser.error("Choose a new .png path for --capture, or add --force.")
    if args.output.resolve() in [p.resolve() for p in inputs]:
        parser.error("The output would replace an input. Choose another path.")
    if not 0.5 <= args.text_scale <= 4:
        parser.error("Use a text scale from 0.5 to 4.")
    try:
        previews = []
        for path in inputs:
            source = whole(path)
            if not source.strip():
                parser.error(f"Empty preview: {path}")
            previews.append((path.stem, source))
        page = comparison(previews, args.sizes, args.tap, args.text_scale, args.squint, args.dark)
        with args.output.open("w" if args.force else "x", encoding="utf-8") as out:
            out.write(page)
    except FileExistsError:
        parser.error("Output already exists. Choose a new path or add --force.")
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    print(args.output)
    if not (args.capture or args.audit):
        return 0

    browser = find_browser()
    if not browser:
        print("No Chrome, Chromium or Edge found. Set MOBILE_UI_CRAFT_BROWSER, or open the page "
              "yourself. Visual quality is unverified until someone looks.", file=sys.stderr)
        return 3
    frames = frames_for(previews, args.sizes, args.tap)
    window = (max(560, sum(f[1] + 22 for f in frames) + 20 * (len(frames) + 1)), max(f[2] for f in frames) + 136)
    try:
        if args.capture and args.capture.exists():
            args.capture.unlink()
        report, captured, log = render(browser, page, window, len(frames), args.capture)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"The browser did not finish: {exc}", file=sys.stderr)
        return 3
    status = 0
    if args.capture and captured:
        print(args.capture)
    elif args.capture or not report:
        print("The browser could not render the page.\n" + log[-600:], file=sys.stderr)
        status = 3
    if args.audit:
        text, missing = describe(frames, report)
        print(text)
        status = 3 if missing else status
    return status


if __name__ == "__main__":
    sys.exit(main())
