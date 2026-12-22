"""Create a local comparison page for one self-contained mobile HTML mockup."""

import argparse
import html
from pathlib import Path


SIZES = ((320, 640), (390, 844), (430, 932))
HEADER = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; frame-src about:;
  script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:;
  font-src data:; media-src data: blob:; base-uri 'none'; form-action 'none'">
<title>Mobile preview sizes</title>
<style>
body{margin:0;padding:20px;background:#eeefef;color:#252528;
     font:14px system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:20px}
figure{margin:0;max-width:100%;overflow:auto}
figcaption{font-weight:600;padding-bottom:12px;font-variant-numeric:tabular-nums}
iframe{display:block;border:none;background:white}
</style></head><body>
"""


def comparison(source):
    """Keep every viewport at its actual CSS dimensions, including on narrow hosts."""
    escaped = html.escape(source, quote=True)
    parts = [HEADER]
    for width, height in SIZES:
        label = f"{width} × {height}"
        parts.append(
            f'<figure><figcaption>{label}</figcaption>'
            f'<iframe title="{label}" width="{width}" height="{height}" '
            f'sandbox="allow-scripts" srcdoc="{escaped}"></iframe></figure>\n'
        )
    return "".join(parts) + "</body></html>\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview", type=Path, help="Trusted UTF-8 HTML with inline assets")
    parser.add_argument("output", type=Path, help="New .html file for local review")
    args = parser.parse_args()
    if any(p.suffix.lower() not in {".html", ".htm"} for p in (args.preview, args.output)):
        parser.error("Use HTML files for both input and output.")
    try:
        source = args.preview.read_text(encoding="utf-8-sig")
        if not source.strip():
            parser.error("The preview is empty.")
        with args.output.open("x", encoding="utf-8") as out:
            out.write(comparison(source))
    except FileExistsError:
        parser.error("Output already exists. Choose a new path.")
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    print(args.output)


if __name__ == "__main__":
    main()
