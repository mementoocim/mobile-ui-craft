"""Compare one mobile HTML mockup at three sizes or several at the same size."""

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
<title>Mobile UI Craft · Preview</title>
<style>
body{margin:0;padding:20px;background:#eeefef;color:#252528;
     font:14px system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:20px}
figure{margin:0;max-width:100%;overflow:auto}
figcaption{font-weight:600;padding-bottom:12px;font-variant-numeric:tabular-nums}
iframe{display:block;border:none;background:white}
header{flex-basis:100%;display:flex;align-items:center;justify-content:space-between;
       gap:10px;flex-wrap:wrap;color:#505153}
header label{display:flex;align-items:center;gap:6px;cursor:pointer;min-height:36px}
header input{accent-color:#17181a;width:18px;height:18px}
body:has(header input:checked){filter:grayscale(1)}
header ~ figure{border-radius:14px;background:#fff;border:1px solid #d9dbdc}
header ~ figure figcaption{padding:10px 16px;border-bottom:1px solid #e5e5e5}
@media(max-width:460px){body{padding:8px;justify-content:center}}
</style></head><body>
"""


def comparison(previews):
    """Keep every viewport at its actual CSS dimensions, including on narrow hosts."""
    parts = [HEADER]
    if len(previews) == 1:
        frames = [(f"{w} × {h}", w, h, previews[0][1]) for w, h in SIZES]
    else:
        w, h = SIZES[1]
        parts.append(
            f'<header><strong>Layout comparison · {w} × {h}</strong>'
            '<label><input type="checkbox">Grayscale</label></header>'
        )
        frames = [(f"{i:02} · {name}", w, h, src)
                  for i, (name, src) in enumerate(previews, 1)]
    for title, width, height, source in frames:
        label = html.escape(title, quote=True)
        escaped = html.escape(source, quote=True)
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
    parser.add_argument("--compare", type=Path, nargs="+", default=[],
                        help="Other trusted HTML previews to show at the same size")
    args = parser.parse_args()
    inputs = [args.preview, *args.compare]
    if any(p.suffix.lower() not in {".html", ".htm"} for p in [*inputs, args.output]):
        parser.error("Use HTML files for both input and output.")
    try:
        previews = []
        for path in inputs:
            source = path.read_text(encoding="utf-8-sig")
            if not source.strip():
                parser.error(f"Empty preview: {path}")
            previews.append((path.stem, source))
        page = comparison(previews)
        with args.output.open("x", encoding="utf-8") as out:
            out.write(page)
    except FileExistsError:
        parser.error("Output already exists. Choose a new path.")
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    print(args.output)


if __name__ == "__main__":
    main()
