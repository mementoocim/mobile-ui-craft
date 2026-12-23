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

import console


Token = namedtuple("Token", "type value source")     # source is the value as written, so a reference stays visible
NEEDED = ("ground", "raised", "line", "ink", "inkSoft", "accent", "onAccent", "success", "warning", "danger")
OPTIONAL = ("accentInk", "accentEdge", "control", "sunken")
PAIRS = ([(text, under, 4.5) for text in ("ink", "inkSoft", "accentInk", "success", "warning", "danger")
          for under in ("ground", "raised")] + [("onAccent", "accent", 4.5)]
         + [(part, under, 3.0) for part in ("accent", "accentEdge", "control") for under in ("ground", "raised")])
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
    """The roles of one theme by the name they get in code: chart-1 is chart1, status.paid is statusPaid."""
    start, roles, written = f"color.{name}.", {}, {}
    for key, token in tokens.items():
        if key.startswith(start):
            role = camel(key[len(start):])
            if role in roles:
                raise TokenError(f"{written[role]} and {key} would both be {role} in code. Rename one")
            roles[role], written[role] = token.value, key
    return roles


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
            # A pale accent, such as yellow, is a fill that its words explain. Its dark shade draws the lines and icons.
            if top in roles and under in roles and not (top == "accent" and {"accentInk", "accentEdge"} & set(roles)):
                surface = over(roles[under], roles.get("ground", roles[under]))     # a see-through one shows the ground
                ratio = math.floor(contrast(roles[top], surface) * 100) / 100
                if ratio < need:
                    found.append(f"{name}: {top} on {under} is {ratio:.2f}, needs {need}"
                                 + (", or an accentInk for its lines, icons and small words" if top == "accent" else ""))
    return found


STEPS = (99, 97, 93, 87, 70, 52, 36, 24, 17)


def ramp(color, chroma=None):
    """One hue from nearly white to nearly black. A low chroma makes quiet grays that still belong to the color."""
    _, own, hue = to_oklch(color)
    return {str(step): from_oklch(step / 100, own if chroma is None else chroma, hue) for step in STEPS}


MARK = "Generated from the design tokens by design_tokens.py. Change the tokens, not this"
GENERIC = {"system-ui", "-apple-system", "system", "sans-serif", "serif", "monospace", "ui-sans-serif", "ui-serif",
           "ui-rounded", "ui-monospace", "blinkmacsystemfont"}
RESERVED = set("""as assert associatedtype break case catch class const continue default defer deinit do else enum extends
extension fallthrough false fileprivate final finally for fun func guard if import in init inout interface internal is let
new nil null object open operator package private protocol public repeat rethrow rethrows return self static struct
subscript super switch this throw throws true try typealias typeof val var void when where while with""".split())
ANDROID = (("CubicBezierEasing", "animation.core.CubicBezierEasing"), ("Color(", "ui.graphics.Color"),
           ("TextStyle(", "ui.text.TextStyle"), ("FontFamily", "ui.text.font.FontFamily"),
           ("FontWeight(", "ui.text.font.FontWeight"), (": Dp", "ui.unit.Dp"), (".dp", "ui.unit.dp"), (".sp", "ui.unit.sp"))
SWIFT_WEIGHTS = ("ultraLight", "thin", "light", "regular", "medium", "semibold", "bold", "heavy", "black")
SWIFT_STYLES = ((34, "largeTitle"), (28, "title"), (22, "title2"), (20, "title3"), (17, "body"), (16, "callout"),
                (15, "subheadline"), (13, "footnote"), (12, "caption"), (0, "caption2"))


def num(value):
    return f"{value:g}"


def camel(name):
    first, *rest = [part for part in re.split(r"[^0-9A-Za-z]+", name) if part] or ["value"]
    return first[0].lower() + first[1:] + "".join(part[0].upper() + part[1:] for part in rest)


def kebab(name):
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", name).lower()


def word(name, group):
    """A name that Dart, Swift and Kotlin accept."""
    name = group[0].lower() + name if name[0].isdigit() else name
    return name + "_" if name in RESERVED else name


def title(name):
    return name[0].upper() + name[1:]


def hundreds(weight):
    """React Native, Flutter and SwiftUI take weights in hundreds only."""
    return min(9, max(1, int(weight / 100 + 0.5)))


def own_family(value):
    """The first typeface that is not simply the phone's own."""
    first = (value.get("fontFamily") or ["system-ui"])[0]
    return None if first.lower() in GENERIC else first


def groups(tokens):
    """What screens use besides the two themes: {"space": {"md": Token}}. Raw palette values stay in the token file."""
    made = {}
    for name, token in tokens.items():
        first, _, rest = name.partition(".")
        if first != "palette" and not name.startswith(("color.light.", "color.dark.")):
            made.setdefault(camel(first) if rest else "other", {})[camel(rest or first)] = token
    return made


def layers(value):
    return value if isinstance(value, list) else [value]


def blocks(tokens, wrap, write, comment):
    """One block of code for each group. Kinds a platform has no word for are named, not dropped silently."""
    out, left = [], []
    for group, members in groups(tokens).items():
        lines = []
        for name, token in members.items():
            line = write(group, name, token)
            if line is None:
                left.append(f"{group}.{name} ({token.type})")
            else:
                lines.append(line)
        if lines:
            out.append(wrap(group, lines))
    if left:
        out.append(f"{comment} Not exported: {', '.join(left)}")
    return out


def css(tokens):
    def families(names):
        return ", ".join(n if n.lower() in GENERIC else f'"{n}"' if " " in n else n for n in names)

    def write(group, name, token):
        value, label = token.value, f"  --{kebab(group)}-{kebab(name)}"
        if token.type == "typography":
            size = f"{num(value['fontSize'])}px" + (f"/{num(value['lineHeight'])}" if "lineHeight" in value else "")
            line = f"{label}: {value.get('fontWeight', 400)} {size} {families(value.get('fontFamily', ['system-ui']))};"
            return line + (f"\n{label}-spacing: {num(value['letterSpacing'])}px;" if value.get("letterSpacing") else "")
        text = {
            "color": lambda: value, "dimension": lambda: f"{num(value)}px", "duration": lambda: f"{num(value)}ms",
            "number": lambda: num(value), "fontWeight": lambda: str(value), "fontFamily": lambda: families(value),
            "cubicBezier": lambda: f"cubic-bezier({', '.join(map(num, value))})",
            "shadow": lambda: ", ".join(("inset " if v.get("inset") else "") + " ".join(
                f"{num(v.get(k, 0))}px" for k in ("offsetX", "offsetY", "blur", "spread")) + f" {v['color']}" for v in layers(value)),
        }.get(token.type)
        return f"{label}: {text()};" if text else None

    light, dark = ([f"  --color-{kebab(role)}: {color};" for role, color in theme(tokens, name).items()] for name in ("light", "dark"))
    rest = blocks(tokens, lambda group, lines: "\n".join(lines), write, "  /*")
    rest = [part + " */" if part.startswith("  /*") else part for part in rest]
    scheme = "light dark" if dark else "light"
    text = f"/* {MARK} file. */\n:root {{\n  color-scheme: {scheme};\n" + "\n".join(light + rest) + "\n}\n"
    if dark:
        text += '@media (prefers-color-scheme: dark) {\n:root:not([data-theme="light"]) {\n' + "\n".join(dark) + "\n}\n}\n"
        # On any element, so that one page can hold both themes, as the sheet of a UI kit does.
        text += "".join(f'[data-theme="{name}"] {{\n  color-scheme: {name};\n' + "\n".join(colors) + "\n}\n"
                        for name, colors in (("light", light), ("dark", dark)))
    return text


def ts(tokens):
    def key(name):
        return name if re.fullmatch(r"[A-Za-z_$][\w$]*", name) else f"'{name}'"

    def quote(text):
        return "'" + text.replace("\\", "\\\\").replace("'", "\\'") + "'"

    def write(group, name, token):
        value = token.value
        if token.type == "typography":
            parts = [f"fontFamily: {quote(own_family(value))}"] if own_family(value) else []
            parts.append(f"fontSize: {num(value['fontSize'])}")
            if "fontWeight" in value:
                parts.append(f"fontWeight: '{hundreds(value['fontWeight'])}00'")
            if "lineHeight" in value:       # React Native wants pixels, not a multiple
                parts.append(f"lineHeight: {round(value['fontSize'] * value['lineHeight'])}")
            if value.get("letterSpacing"):
                parts.append(f"letterSpacing: {num(value['letterSpacing'])}")
            return f"  {key(name)}: {{ {', '.join(parts)} }},"
        text = {
            "color": lambda: quote(value), "dimension": lambda: num(value), "duration": lambda: num(value),
            "number": lambda: num(value), "fontWeight": lambda: f"'{hundreds(value)}00'", "fontFamily": lambda: quote(value[0]),
            "cubicBezier": lambda: f"[{', '.join(map(num, value))}]",
            "shadow": lambda: quote(", ".join(("inset " if v.get("inset") else "") + " ".join(
                f"{num(v.get(k, 0))}px" for k in ("offsetX", "offsetY", "blur", "spread")) + f" {v['color']}" for v in layers(value))),
        }.get(token.type)
        return f"  {key(name)}: {text()}," if text else None

    themes = [f"  {name}: {{\n" + "\n".join(f"    {key(r)}: '{c}'," for r, c in theme(tokens, name).items()) + "\n  },"
              for name in ("light", "dark") if theme(tokens, name)]
    parts = [f"// {MARK} file.", "export const colors = {\n" + "\n".join(themes) + "\n} as const;",
             "export type Colors = { [Role in keyof typeof colors.light]: string };"]
    parts += blocks(tokens, lambda group, lines: f"export const {word(group, 'x')} = {{\n" + "\n".join(lines) + "\n} as const;", write, "//")
    return "\n\n".join(parts) + "\n"


def argb(color):
    digits = color.lstrip("#")
    return f"0x{digits[6:] or 'FF'}{digits[:6]}"


def dart(tokens):
    def write(group, name, token):
        value, start = token.value, f"  static const {word(name, group)} = "
        if token.type == "typography":
            parts = [f"fontFamily: '{own_family(value)}'"] if own_family(value) else []
            parts.append(f"fontSize: {num(value['fontSize'])}")
            if "fontWeight" in value:
                parts.append(f"fontWeight: FontWeight.w{hundreds(value['fontWeight'])}00")
            if "lineHeight" in value:
                parts.append(f"height: {num(value['lineHeight'])}")
            if value.get("letterSpacing"):
                parts.append(f"letterSpacing: {num(value['letterSpacing'])}")
            return f"{start}TextStyle({', '.join(parts)});"
        text = {
            "color": lambda: f"{start}Color({argb(value)});",
            "dimension": lambda: f"  static const double {word(name, group)} = {num(value)};",
            "number": lambda: f"  static const double {word(name, group)} = {num(value)};",
            "duration": lambda: f"{start}Duration(milliseconds: {num(value)});",
            "fontWeight": lambda: f"{start}FontWeight.w{hundreds(value)}00;",
            "cubicBezier": lambda: f"{start}Cubic({', '.join(map(num, value))});",
            "fontFamily": lambda: f"{start}'{value[0]}';",
            "shadow": lambda: f"{start}<BoxShadow>[" + ", ".join(
                f"BoxShadow(color: Color({argb(v['color'])}), offset: Offset({num(v.get('offsetX', 0))}, {num(v.get('offsetY', 0))}), "
                f"blurRadius: {num(v.get('blur', 0))}, spreadRadius: {num(v.get('spread', 0))})" for v in layers(value)) + "];",
        }.get(token.type)
        return text() if text else None

    light, dark = theme(tokens, "light"), theme(tokens, "dark")
    roles = [word(role, "c") for role in light]
    parts = [f"// {MARK} file.", "import 'package:flutter/material.dart';",
             "/// Colors by role. Read them with AppColors.of(context).\n@immutable\nclass AppColors {\n  const AppColors({\n"
             + "\n".join(f"    required this.{r}," for r in roles) + "\n  });\n\n"
             + "\n".join(f"  final Color {r};" for r in roles) + "\n\n"
             + "\n".join(f"  static const {name} = AppColors(\n" + "\n".join(
                 f"    {word(r, 'c')}: Color({argb(c)})," for r, c in values.items()) + "\n  );\n"
                 for name, values in (("light", light), ("dark", dark)) if values)
             + "\n  static AppColors of(BuildContext context) =>\n      "
             + ("Theme.of(context).brightness == Brightness.dark ? dark : light;" if dark else "light;") + "\n}"]
    parts += blocks(tokens, lambda group, lines: f"abstract final class App{title(group)} {{\n" + "\n".join(lines) + "\n}", write, "//")
    return "\n\n".join(parts) + "\n"


def swift(tokens):
    def rgba(color):
        digits = color.lstrip("#")
        return f"0x{digits[:6]}{digits[6:] or 'FF'}"

    def write(group, name, token):
        value, start = token.value, f"    static let {word(name, group)}"
        if token.type == "typography":
            size, family = value["fontSize"], own_family(value)
            style = next(style for least, style in SWIFT_STYLES if size >= least)
            font = f'.custom("{family}", size: {num(size)}, relativeTo: .{style})' if family else f".system(.{style})"
            weight = SWIFT_WEIGHTS[hundreds(value.get("fontWeight", 400)) - 1]
            return (f"{start} = AppTextStyle(font: {font}.weight(.{weight}), tracking: {num(value.get('letterSpacing', 0))}, "
                    f"lineHeight: {num(size * value.get('lineHeight', 1.4))})")
        text = {
            "color": lambda: f"{start} = Color(light: {rgba(value)}, dark: {rgba(value)})",
            "dimension": lambda: f"{start}: CGFloat = {num(value)}", "number": lambda: f"{start}: Double = {num(value)}",
            "duration": lambda: f"{start}: Double = {num(value / 1000)}", "fontFamily": lambda: f'{start} = "{value[0]}"',
            "fontWeight": lambda: f"{start} = Font.Weight.{SWIFT_WEIGHTS[hundreds(value) - 1]}",
            "cubicBezier": lambda: f"    static func {word(name, group)}(_ seconds: Double) -> Animation {{\n"
                                   f"        .timingCurve({', '.join(map(num, value))}, duration: seconds)\n    }}",
            "shadow": lambda: f"{start} = [" + ", ".join(
                f"AppShadowLayer(color: Color(light: {rgba(v['color'])}, dark: {rgba(v['color'])}), radius: {num(v.get('blur', 0) / 2)}, "
                f"x: {num(v.get('offsetX', 0))}, y: {num(v.get('offsetY', 0))})" for v in layers(value)) + "]",
        }.get(token.type)
        return text() if text else None

    light, dark, kinds = theme(tokens, "light"), theme(tokens, "dark"), {t.type for t in tokens.values()}
    parts = [f"// {MARK} file.", "import SwiftUI",
             "extension UIColor {\n    fileprivate convenience init(rgba: UInt32) {\n"
             "        self.init(red: CGFloat(rgba >> 24 & 0xFF) / 255, green: CGFloat(rgba >> 16 & 0xFF) / 255,\n"
             "                  blue: CGFloat(rgba >> 8 & 0xFF) / 255, alpha: CGFloat(rgba & 0xFF) / 255)\n    }\n}",
             "extension Color {\n    fileprivate init(light: UInt32, dark: UInt32) {\n"
             "        self.init(UIColor { $0.userInterfaceStyle == .dark ? UIColor(rgba: dark) : UIColor(rgba: light) })\n    }\n}",
             "/// Colors by role. They follow light and dark by themselves.\nenum AppColors {\n" + "\n".join(
                 f"    static let {word(r, 'c')} = Color(light: {rgba(c)}, dark: {rgba(dark.get(r, c))})" for r, c in light.items()) + "\n}"]
    if "typography" in kinds:
        parts.append("struct AppTextStyle {\n    let font: Font\n    let tracking: CGFloat\n    let lineHeight: CGFloat\n}")
    if "shadow" in kinds:
        parts.append("struct AppShadowLayer {\n    let color: Color\n    let radius: CGFloat\n    let x: CGFloat\n    let y: CGFloat\n}")
    parts += blocks(tokens, lambda group, lines: f"enum App{title(group)} {{\n" + "\n".join(lines) + "\n}", write, "//")
    return "\n\n".join(parts) + "\n"


def kotlin(tokens):
    fonts = {}
    for token in tokens.values():
        if token.type == "typography" and own_family(token.value):
            fonts[own_family(token.value)] = word(camel(own_family(token.value)), "f")

    def write(group, name, token):
        value, start = token.value, f"    val {word(name, group)} = "
        if token.type == "typography":
            family = own_family(value)
            parts = [f"fontFamily = {fonts[family]}"] if family else []
            parts.append(f"fontSize = {num(value['fontSize'])}.sp")
            if "fontWeight" in value:
                parts.append(f"fontWeight = FontWeight({value['fontWeight']})")
            if "lineHeight" in value:
                parts.append(f"lineHeight = {num(value['fontSize'] * value['lineHeight'])}.sp")
            if value.get("letterSpacing"):
                parts.append(f"letterSpacing = ({num(value['letterSpacing'])}).sp")
            return f"{start}TextStyle({', '.join(parts)})"
        text = {
            "color": lambda: f"Color({argb(value)})", "dimension": lambda: f"{num(value)}.dp", "number": lambda: f"{num(value)}f",
            "duration": lambda: num(value), "fontWeight": lambda: f"FontWeight({value})",
            "cubicBezier": lambda: f"CubicBezierEasing({', '.join(num(v) + 'f' for v in value)})",
            "shadow": lambda: "listOf(" + ", ".join(
                f"AppShadowLayer(Color({argb(v['color'])}), " + ", ".join(f"({num(v.get(k, 0))}).dp" for k in ("offsetX", "offsetY", "blur", "spread")) + ")"
                for v in layers(value)) + ")",
        }.get(token.type)
        return start + text() if text else None

    def wrap(group, lines):
        head = f"object App{title(group)}"
        if any("TextStyle(" in line for line in lines) and fonts:
            names = ", ".join(f"{name}: FontFamily = FontFamily.Default" for name in fonts.values())
            example = next(iter(fonts.values()))
            head = f"/** Pass the app's fonts, for example {example} = FontFamily(Font(R.font.{kebab(example).replace('-', '_')})). */\nclass App{title(group)}({names})"
        return head + " {\n" + "\n".join(lines) + "\n}"

    light = theme(tokens, "light")
    body = ["/** Colors by role. */\ndata class AppColors(\n" + "\n".join(f"    val {word(r, 'c')}: Color," for r in light) + "\n)"]
    body += [f"val {title(name)}Colors = AppColors(\n" + "\n".join(f"    {word(r, 'c')} = Color({argb(c)})," for r, c in theme(tokens, name).items()) + "\n)"
             for name in ("light", "dark") if theme(tokens, name)]
    if any(t.type == "shadow" for t in tokens.values()):
        body.append("data class AppShadowLayer(val color: Color, val x: Dp, val y: Dp, val blur: Dp, val spread: Dp)")
    body = "\n\n".join(body + blocks(tokens, wrap, write, "//"))
    imports = "\n".join(f"import androidx.compose.{path}" for needle, path in ANDROID if needle in body)
    return f"// {MARK} file.\n// Add your package line above the imports.\n\n{imports}\n\n{body}\n"


EXPORTS = {"css": css, "ts": ts, "dart": dart, "swift": swift, "kotlin": kotlin}


def export(tokens, target):
    """Source code for one platform. Role names are the same everywhere, except CSS, which writes --color-ink-soft."""
    if not theme(tokens, "light"):
        raise TokenError("color.light is missing, so there is nothing to export")
    return EXPORTS[target](tokens)


def document(tokens, text):
    """The prose of a DESIGN.md with a fresh token block on top. Everything below the block stays as written."""
    old = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if old and MARK not in old[1]:
        raise TokenError("DESIGN.md already has a block that someone wrote by hand. Keep it as the source, or take it out first")
    prose = (text[old.end():] if old else text).lstrip("\n")
    heading = re.search(r"(?m)^# +(.+?) *$", prose)
    if not heading:
        raise TokenError("DESIGN.md needs a # heading with the app's name")
    lines = ["---", f"# {MARK} block.", "version: alpha", f"name: {json.dumps(heading[1], ensure_ascii=False)}", "colors:"]
    if "accent" in theme(tokens, "light"):
        lines.append('  primary: "{colors.light.accent}"')
    for name in ("light", "dark"):
        roles = theme(tokens, name)
        lines += [f"  {name}:"] * bool(roles) + [f'    {role}: "{color}"' for role, color in roles.items()]
    typography, rounded, spacing, motion = [], [], [], []
    for group, members in groups(tokens).items():
        for name, token in members.items():
            value = token.value
            if token.type == "typography":
                typography += [f"  {name}:", f"    fontFamily: {json.dumps(', '.join(value.get('fontFamily', ['system-ui'])), ensure_ascii=False)}",
                               f"    fontSize: {num(value['fontSize'])}px"]
                typography += [f"    fontWeight: {value['fontWeight']}"] if "fontWeight" in value else []
                typography += [f"    lineHeight: {num(value['lineHeight'])}"] if "lineHeight" in value else []
                typography += [f"    letterSpacing: {num(value['letterSpacing'])}px"] if value.get("letterSpacing") else []
            elif token.type == "dimension" and re.search("radius|round|corner", group, re.I):
                rounded.append(f"  {name}: {num(value)}px")
            elif token.type == "dimension" and re.search("spac|gap|inset", group, re.I):
                spacing.append(f"  {name}: {num(value)}px")
            elif token.type == "duration":
                motion += [f"  {name}:", f"    duration: {num(value)}ms"]
            elif token.type == "cubicBezier":
                motion += [f"  {name}:", f"    timingFunction: \"cubic-bezier({', '.join(map(num, value))})\""]
    for name, part in (("typography", typography), ("rounded", rounded), ("spacing", spacing), ("motion", motion)):
        lines += [f"{name}:"] * bool(part) + part
    return "\n".join(lines) + "\n---\n\n" + prose


def check(args):
    tokens = load(args.file)
    found = problems(tokens)
    themes = " and ".join(name for name in ("light", "dark") if theme(tokens, name))
    print("\n".join(found) if found else f"{len(tokens)} tokens. Every role is there and every pair is readable in {themes}.")
    return 1 if found else 0


def show_ramp(args):
    try:
        color = read_color(args.color)[:7]
    except ValueError as exc:
        raise TokenError(str(exc))
    for step, made in ramp(color, args.chroma).items():
        print(f"{step}  {made}")
    return 0


def save_export(args):
    text = export(load(args.file), args.to)
    if not args.out:
        print(text, end="")
        return 0
    if args.out.exists() and not args.force and MARK not in args.out.read_text(encoding="utf-8", errors="replace")[:200]:
        raise TokenError(f"{args.out} was not made by this script. Choose another path or add --force")
    args.out.write_text(text, encoding="utf-8")
    print(args.out)
    return 0


def text_of(path):
    """What a text file says, or one line that names the file."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeError:
        raise TokenError(f"{path} is not UTF-8 text. Save it as UTF-8 and try again") from None


def update_document(args):
    tokens = load(args.file)
    if not args.design.is_file():
        raise TokenError(f"{args.design} does not exist. Write the prose first, starting with a # heading")
    args.design.write_text(document(tokens, text_of(args.design)), encoding="utf-8")
    print(args.design)
    return 0


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    steps = parser.add_subparsers(dest="step", required=True)
    step = steps.add_parser("check", help="Look for missing roles, broken references and weak contrast")
    step.add_argument("file", type=Path)
    step.set_defaults(run=check)
    step = steps.add_parser("ramp", help="Nine steps of one hue, from nearly white to nearly black")
    step.add_argument("color", help="The color to start from, for example the accent")
    step.add_argument("--chroma", type=float, help="Strength of the color. About 0.01 gives quiet grays of the same hue")
    step.set_defaults(run=show_ramp)
    step = steps.add_parser("export", help="Write a theme file for one platform")
    step.add_argument("file", type=Path)
    step.add_argument("--to", choices=sorted(EXPORTS), required=True)
    step.add_argument("--out", type=Path, help="Where to save it. Without this it is printed")
    step.add_argument("--force", action="store_true", help="Replace a file this script did not make")
    step.set_defaults(run=save_export)
    step = steps.add_parser("document", help="Refresh the token block on top of DESIGN.md. The prose stays")
    step.add_argument("file", type=Path)
    step.add_argument("design", type=Path)
    step.set_defaults(run=update_document)
    args = parser.parse_args()
    try:
        return args.run(args)
    except (TokenError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
