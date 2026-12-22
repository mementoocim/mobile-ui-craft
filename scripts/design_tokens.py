"""Read, check and turn design tokens into theme files.

The source is one JSON file in the Design Tokens Community Group format (2025.10).
Python 3.8+, no extra package.
"""

import argparse
from collections import namedtuple
import colorsys
import json
import math
from pathlib import Path
import re
import sys


Token = namedtuple("Token", "type value source")     # source is the value as written, so a reference stays visible
NEEDED = ("ground", "raised", "line", "ink", "inkSoft", "accent", "onAccent", "success", "warning", "danger")
OPTIONAL = ("accentInk", "control", "sunken")
PAIRS = ([(text, under, 4.5) for text in ("ink", "inkSoft", "accentInk", "success", "warning", "danger")
          for under in ("ground", "raised")] + [("onAccent", "accent", 4.5)]
         + [(part, under, 3.0) for part in ("accent", "control") for under in ("ground", "raised")])
WEIGHTS = {"thin": 100, "extra-light": 200, "light": 300, "normal": 400, "regular": 400, "medium": 500,
           "semi-bold": 600, "bold": 700, "extra-bold": 800, "black": 900}


class TokenError(Exception):
    """The file cannot be used as it is. The message says where and why."""


def channels(color):
    """Red, green, blue and alpha from 0 to 1."""
    digits = color.lstrip("#")
    return [int(digits[i:i + 2], 16) / 255 for i in range(0, len(digits), 2)] + ([1.0] if len(digits) == 6 else [])


def to_hex(parts):
    return "#" + "".join(f"{round(min(1, max(0, part)) * 255):02X}" for part in parts)


def over(top, under):
    """The color a person sees when a partly transparent color lies on another."""
    a, b = channels(top), channels(under)
    return to_hex(a[i] * a[3] + b[i] * (1 - a[3]) for i in range(3))


def linear(part):
    return part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4


def curved(part):
    return 12.92 * part if part <= 0.0031308 else 1.055 * part ** (1 / 2.4) - 0.055


def contrast(a, b):
    """WCAG contrast of color a on color b."""
    def light(color):
        r, g, b_ = (linear(part) for part in channels(color)[:3])
        return 0.2126 * r + 0.7152 * g + 0.0722 * b_
    high, low = sorted((light(over(a, b)), light(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def to_oklch(color):
    """Lightness from 0 to 1, chroma, and hue in degrees. The numbers are the published OKLab matrices."""
    r, g, b = (linear(part) for part in channels(color)[:3])
    l, m, s = (math.copysign(abs(x) ** (1 / 3), x) for x in (
        0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
        0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
        0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    lightness = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    x = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    y = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return lightness, math.hypot(x, y), math.degrees(math.atan2(y, x)) % 360


def from_oklch(l, c, h):
    """The nearest color a normal screen can show, with the same lightness and hue."""
    def rgb(chroma):
        x, y = chroma * math.cos(math.radians(h)), chroma * math.sin(math.radians(h))
        p, q, r = ((l + i * x + j * y) ** 3 for i, j in (
            (0.3963377774, 0.2158037573), (-0.1055613458, -0.0638541728), (-0.0894841775, -1.2914855480)))
        return (4.0767416621 * p - 3.3077115913 * q + 0.2309699292 * r,
                -1.2684380046 * p + 2.6097574011 * q - 0.3413193965 * r,
                -0.0041960863 * p - 0.7034186147 * q + 1.7076147010 * r)
    def fits(chroma):
        return all(-0.0005 <= part <= 1.0005 for part in rgb(chroma))
    low, high = 0.0, c
    if fits(c):
        low = c
    else:
        for _ in range(24):
            middle = (low + high) / 2
            low, high = (middle, high) if fits(middle) else (low, middle)
    return to_hex(curved(max(0, part)) for part in rgb(low))


def number(value):
    return int(value) if float(value).is_integer() else round(float(value), 4)


def read_color(value):
    if isinstance(value, str):
        digits = value.lstrip("#")
        if not re.fullmatch(r"#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", value):
            raise ValueError(f"{value!r} is not a color. Use #RRGGBB or a color object")
        return "#" + ("".join(d * 2 for d in digits) if len(digits) < 6 else digits).upper()
    space, alpha = value["colorSpace"], value.get("alpha", 1)
    x, y, z = (0 if part == "none" else part for part in value["components"])
    if space == "srgb":
        made = to_hex((x, y, z))
    elif space == "oklch":
        made = from_oklch(x, y, z)
    elif space == "oklab":
        made = from_oklch(x, math.hypot(y, z), math.degrees(math.atan2(z, y)) % 360)
    elif space == "hsl":
        made = to_hex(colorsys.hls_to_rgb(x / 360, z / 100, y / 100))
    elif value.get("hex"):
        made = read_color(value["hex"])
    else:
        raise ValueError(f"{space} needs a \"hex\" value too, because not every platform can show it")
    return made if alpha == 1 else made + to_hex((alpha,))[1:]


def read_size(value, units=(("px", 1), ("rem", 16)), what="a size in px or rem"):
    if isinstance(value, str):
        match = re.fullmatch(r"(-?[\d.]+)\s*([a-z]+)", value)
        value = {"value": float(match[1]), "unit": match[2]} if match else {"unit": None}
    scale = dict(units).get(value["unit"]) if isinstance(value, dict) else None
    if scale is None:
        raise ValueError(f"{value!r} is not {what}")
    return number(value["value"] * scale)


def read_weight(value):
    if isinstance(value, str):
        value = WEIGHTS.get(value.lower().replace("semibold", "semi-bold"), value)
    return int(value)


def read_family(value):
    return [value] if isinstance(value, str) else list(value)


READERS = {
    "color": read_color,
    "dimension": read_size,
    "duration": lambda v: read_size(v, (("ms", 1), ("s", 1000)), "a time in ms or s"),
    "cubicBezier": lambda v: tuple(float(v[i]) for i in range(4)),
    "number": number,
    "fontWeight": read_weight,
    "fontFamily": read_family,
}
PARTS = {
    "typography": {"fontFamily": read_family, "fontSize": read_size, "fontWeight": read_weight,
                   "letterSpacing": read_size, "lineHeight": number},
    "shadow": {"color": read_color, "offsetX": read_size, "offsetY": read_size, "blur": read_size, "spread": read_size},
}


def read(kind, value):
    if kind in PARTS:
        if isinstance(value, list):
            return [read(kind, one) for one in value]
        return {part: PARTS[kind][part](inner) if part in PARTS[kind] else inner for part, inner in value.items()}
    return READERS[kind](value) if kind in READERS else value


def load(path):
    """Every token by its full name, with references resolved. Colors are hex, sizes are px, times are ms."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise TokenError(f"{path}: {exc.strerror or exc}")
    except ValueError as exc:
        raise TokenError(f"{path} is not valid JSON: {exc}")
    raw, groups = {}, set()

    def walk(group, way, kind):
        name = ".".join(way)
        if not isinstance(group, dict):
            raise TokenError(f"{name or path} is neither a group nor a token")
        for word in ("$extends", "$ref"):
            if word in group:
                raise TokenError(f"{name} uses {word}, which this script does not read. Write the tokens out")
        kind = group.get("$type", kind)
        if "$value" in group:
            raw[name] = (kind, group["$value"])
            return
        groups.add(name)
        for inner, value in group.items():
            if not inner.startswith("$") or inner == "$root":
                walk(value, way + [inner], kind)

    def follow(value, name, trail):
        """Replace references inside a value. Return the value and the type of a plain reference."""
        if isinstance(value, dict):
            return {k: follow(v, name, trail)[0] for k, v in value.items()}, None
        if isinstance(value, list):
            return [follow(v, name, trail)[0] for v in value], None
        match = re.fullmatch(r"\{([^{}]+)\}", value) if isinstance(value, str) else None
        if not match:
            return value, None
        target = match[1]
        if target in trail or target == name:
            raise TokenError(f"{target} refers back to itself")
        if target not in raw:
            why = "is a group, not a token" if target in groups else "does not exist"
            raise TokenError(f"{name} points to {{{target}}}, which {why}")
        kind, inner = raw[target]
        inner, deeper = follow(inner, target, trail + (name,))
        return inner, kind or deeper

    walk(data, [], None)
    tokens = {}
    for name, (kind, source) in raw.items():
        value, borrowed = follow(source, name, ())
        kind = kind or borrowed
        if not kind:
            raise TokenError(f"{name} has no $type")
        try:
            tokens[name] = Token(kind, read(kind, value), source)
        except (ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
            why = exc if isinstance(exc, ValueError) else f"{value!r} is not a {kind}"
            raise TokenError(f"{name}: {why}")
    return tokens


def theme(tokens, name):
    start = f"color.{name}."
    return {key[len(start):]: token.value for key, token in tokens.items() if key.startswith(start)}


def problems(tokens):
    """Missing roles and pairs that are too weak to read, one line each."""
    found, light, dark = [], theme(tokens, "light"), theme(tokens, "dark")
    if not light:
        return [f"color.light is missing. It needs {', '.join(NEEDED)}"]
    found += [f"color.light.{role} is missing" for role in NEEDED if role not in light and role not in dark]
    if dark:
        for one, other, first, second in (("dark", "light", dark, light), ("light", "dark", light, dark)):
            found += [f"color.{one}.{role} is missing. color.{other} has it" for role in second if role not in first]
    for name, roles in (("light", light), ("dark", dark)):
        for top, under, need in PAIRS:
            if top in roles and under in roles:
                ratio = math.floor(contrast(roles[top], roles[under]) * 100) / 100
                if ratio < need:
                    found.append(f"{name}: {top} on {under} is {ratio:.2f}, needs {need}")
    return found


def check(args):
    tokens = load(args.file)
    found = problems(tokens)
    themes = " and ".join(name for name in ("light", "dark") if theme(tokens, name))
    print("\n".join(found) if found else f"{len(tokens)} tokens. Every role is there and every pair is readable in {themes}.")
    return 1 if found else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = parser.add_subparsers(dest="step", required=True)
    step = steps.add_parser("check", help="Look for missing roles, broken references and weak contrast")
    step.add_argument("file", type=Path)
    step.set_defaults(run=check)
    args = parser.parse_args()
    try:
        return args.run(args)
    except (TokenError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
