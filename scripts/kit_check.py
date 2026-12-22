"""List the components and states that a UI kit sheet is missing.

COMPONENTS.md names each component under a ## heading, with a Kind line and a States line.
The sheet is one HTML page that marks every example with data-part, data-state and, on the
element around them, data-theme. Python 3.8+, no extra package.
"""

import argparse
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

import console
import design_tokens


CONTROL = ("default", "pressed", "focus", "disabled")
LEAST = {
    "action": CONTROL + ("loading",),
    "container": ("default",),
    "control": CONTROL,
    "display": ("default",),
    "field": ("default", "focus", "filled", "error", "disabled"),
}
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


def plain(name):
    """Button-primary, button_primary and "Button primary" are the same part."""
    return re.sub(r"[\s_-]+", " ", name).strip().lower()


def contract(markdown):
    """Return {name: {"kind": str or None, "states": [str]}} for every ## section."""
    parts, name = {}, None
    for line in re.sub(r"(?ms)^(```|~~~).*?^\1", "", markdown).splitlines():
        heading = re.match(r"(#{1,2})\s+(.+?)\s*#*$", line)
        if heading:
            name = heading[2] if heading[1] == "##" else None
            if name:
                parts[name] = {"kind": None, "states": []}
            continue
        entry = re.match(r"[\s>*-]*\**(kind|states)\**\s*:\s*\**\s*(.+)", line, re.I)
        if name and entry:
            text = re.sub(r"\(.*?\)|[`*]", "", entry[2]).strip().rstrip(".").lower()
            if entry[1].lower() == "kind":
                parts[name]["kind"] = text.strip()
            else:
                parts[name]["states"] = [state.strip() for state in text.split(",") if state.strip()]
    return parts


class Sheet(HTMLParser):
    def __init__(self):
        super().__init__()
        self.open, self.found = [], {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        theme = attrs.get("data-theme") or (self.open[-1][1] if self.open else "light")
        if attrs.get("data-part"):
            self.found.setdefault((attrs["data-part"], theme), set()).add((attrs.get("data-state") or "default").strip().lower())
        if tag not in VOID:
            self.open.append((tag, theme))

    def handle_endtag(self, tag):
        # An end tag also closes whatever was left open inside it.
        for i in range(len(self.open) - 1, -1, -1):
            if self.open[i][0] == tag:
                del self.open[i:]
                break


def shown(html):
    """Return {(part, theme): {states}} for every marked example on the sheet."""
    sheet = Sheet()
    sheet.feed(html)
    sheet.close()
    return sheet.found


def gaps(contract, shown, dark=False):
    """Say in plain lines what is missing. Dark is expected when the sheet or the tokens have it."""
    seen = {}
    for (part, theme), states in shown.items():
        seen.setdefault(plain(part), {}).setdefault(theme, set()).update(states)
    themes = ["light"] + ["dark"] * bool(dark or any(theme == "dark" for _, theme in shown))
    listed, out = {plain(name) for name in contract}, []
    for name, part in contract.items():
        kind, states, on = part["kind"], part["states"], seen.get(plain(name), {})
        if not kind and not states and not on:
            continue        # prose, not a component
        if not kind or not states:
            missing = " and ".join(["a Kind line"] * (not kind) + ["a States line"] * (not states))
            out.append(f"{name} needs {missing}")
        if kind and kind not in LEAST:
            *most, last = LEAST
            out.append(f"{name}: {kind} is not a kind. Use {', '.join(most)} or {last}")
        for state in LEAST.get(kind, ()):
            if states and state not in states:
                article = "an" if kind[0] in "aeiou" else "a"
                out.append(f"{name}: {article} {kind} also needs {state}")
        for theme in themes:
            if not on.get(theme):
                out.append(f"{name} is not on the sheet in {theme}")
                continue
            out += [f"{name}: {state} is not on the sheet in {theme}" for state in states if state not in on[theme]]
        extra = set().union(*on.values()) - set(states) if states and on else set()
        out += [f"{name}: {state} is on the sheet but not in its States line" for state in sorted(extra)]
    names = {plain(part): part for part, _ in shown}
    return out + [f"{names[part]} is on the sheet but not in COMPONENTS.md" for part in seen if part not in listed]


def main():
    console.any_alphabet()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("components", type=Path, metavar="COMPONENTS.md")
    parser.add_argument("sheet", type=Path, metavar="kit.html")
    parser.add_argument("--tokens", type=Path, help="Also expect dark examples when this token file has a dark theme")
    args = parser.parse_args()
    for path in (args.components, args.sheet):
        if not path.is_file():
            parser.error(f"{path} does not exist")
    try:
        dark = bool(args.tokens and design_tokens.theme(design_tokens.load(args.tokens), "dark"))
        contents, sheet = design_tokens.text_of(args.components), design_tokens.text_of(args.sheet)
    except design_tokens.TokenError as exc:
        parser.error(str(exc))
    parts = contract(contents)
    count = sum(bool(part["kind"]) for part in parts.values())
    if not count:
        parser.error(f"{args.components} has no component: a ## heading, then a Kind line and a States line")
    examples = shown(sheet)
    if not examples:
        print(f"NOT CHECKED: {args.sheet} has no data-part mark in its markup. Examples that a script draws are not seen.")
        return 3
    found = gaps(parts, examples, dark)
    print("\n".join(found) if found else f"{count} components. Every listed state is on the sheet"
          + (" in light and dark." if dark or any(theme == "dark" for _, theme in examples) else "."))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
