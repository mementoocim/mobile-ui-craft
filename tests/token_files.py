"""A small token file in the 2025.10 format, shared by the token tests."""
import copy
import json


def color(value):
    return {"$value": value}


GOOD = {
    "palette": {"$type": "color", "leaf": color("#0B6E4F"),
                "paper": color({"colorSpace": "srgb", "components": [0.9608, 1, 0.9804], "hex": "#F5FFFA"})},
    "color": {
        "$type": "color",
        "light": {"ground": color("{palette.paper}"), "raised": color("#FFFFFF"), "line": color("#D5E0DA"),
                  "ink": color("#14201B"), "inkSoft": color("#4C5A53"), "accent": color("{palette.leaf}"),
                  "onAccent": color("#FFFFFF"), "success": color("#1E7A45"), "warning": color("#8A5200"),
                  "danger": color("#B3261E")},
        "dark": {"ground": color("#0F1613"), "raised": color("#18211D"), "line": color("#2C3833"),
                 "ink": color("#EAF3EE"), "inkSoft": color("#A9B8B0"), "accent": color("#5FC79F"),
                 "onAccent": color("#06281B"), "success": color("#6FD08F"), "warning": color("#F0B458"),
                 "danger": color("#FF8A80")},
    },
    "type": {
        "$type": "typography",
        "title": {"$value": {"fontFamily": ["Archivo", "sans-serif"], "fontSize": {"value": 22, "unit": "px"},
                             "fontWeight": 700, "letterSpacing": {"value": -0.2, "unit": "px"}, "lineHeight": 1.2}},
        "body": {"$value": {"fontFamily": ["Archivo", "sans-serif"], "fontSize": {"value": 1, "unit": "rem"},
                            "fontWeight": 400, "letterSpacing": {"value": 0, "unit": "px"}, "lineHeight": 1.5}},
    },
    "space": {"$type": "dimension", "sm": {"$value": {"value": 8, "unit": "px"}}, "md": {"$value": {"value": 16, "unit": "px"}}},
    "radius": {"$type": "dimension", "control": {"$value": {"value": 10, "unit": "px"}}},
    "motion": {"quick": {"$type": "duration", "$value": {"value": 150, "unit": "ms"}},
               "out": {"$type": "cubicBezier", "$value": [0.2, 0, 0, 1]}},
}


def changed(path, value):
    """GOOD with one place changed. A value of None takes it out."""
    made = copy.deepcopy(GOOD)
    *way, last = path.split(".")
    place = made
    for step in way:
        place = place.setdefault(step, {})
    if value is None:
        del place[last]
    else:
        place[last] = value
    return made


def saved(folder, tokens, name="tokens.json"):
    path = folder / name
    path.write_text(json.dumps(tokens), encoding="utf-8")
    return path
