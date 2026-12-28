# Design system

[Source](#does-this-app-already-have-a-source) · [Keep a source](#keep-the-source-it-has) · [Make one](#make-the-source) · [Roles](#roles) · [Theme file](#theme-file) · [DESIGN.md](#designmd) · [Prove it](#prove-it-on-a-real-screen)

One file holds the decisions, the app reads them from its theme, and one page explains them. Screens use roles such as `accent`, never a raw value.

## Does this app already have a source?

A source is whatever the running screens take their colors, sizes and corners from. Look before writing anything.

| What you find | What it means |
| --- | --- |
| `Theme.kt`, `Color.kt`, `themes.xml`, `ThemeData`, `ThemeExtension`, `theme.ts`, `Colors.ts`, a Tailwind or NativeWind config, `:root` variables, color sets in `Assets.xcassets` | That file is the source. [Keep it](#keep-the-source-it-has) |
| `tokens.json`, `*.tokens.json`, a Style Dictionary or Tokens Studio folder | That is the source, and the theme files are made from it. [Keep it](#keep-the-source-it-has) and change values only there |
| A brand guide, a Figma library or a `DESIGN.md`, but no theme in code | It decides the values. [Make the source](#make-the-source) from it |
| Values typed into each screen | Count them first, then [make the source](#make-the-source) from the ones used most |
| No app yet | [Make the source](#make-the-source) |

## Keep the source it has

The app ends with the same one source, now complete, checked and explained. No second token file stands beside it.

1. **Read it all.** List every color, text style, size, corner, shadow and duration with its name in the code, and the themes it covers.
2. **Check it.** In a scratch folder outside the project, copy its values into a token file under the [role names](#roles) and run `check`. The copy is thrown away after.
3. **Find what goes around it.** Search the screens for typed values: `#`, `rgb`, `Color(0x`, `fontSize:`, `.dp`, `padding(`. In a self-contained HTML page `style_census.py` counts what is drawn. It cannot open an app's web build, so there search every screen.
4. **Repair the source in its own style.** Add what its screens use and it lacks, such as a text style or a status color, with the names and format the file already uses. Fix pairs that are too weak to read. A theme the app does not have yet, such as dark, is something to offer, not to add. A change people will see goes in your summary with its before and after value.
5. **Point typed values at the source** where a role has the same value. Where it is only close, list it and leave it.
6. **Write [DESIGN.md](#designmd)** from it. Name the file and its roles, and leave the values in the code, so the page cannot go out of date.

## Make the source

When the user wants to choose between looks first, draw the same real screen in each. The options share one layout, and only the look differs.

Begin with one real screen of this product that someone has approved or that came through [the steps](../SKILL.md#3-draw-three-directions). A palette chosen without a screen fits nothing. Without a brand, do [the identity](identity.md) first. Then write down what that screen uses, in `design/tokens.json`, in the Design Tokens format (2025.10).

A start, for a piano tuner's app. The check names the roles still missing here.

```json
{
  "palette": {
    "$type": "color",
    "felt": { "$value": "#C4262E" },
    "white": { "$value": "#FFFFFF" }
  },
  "color": {
    "$type": "color",
    "light": {
      "ground": { "$value": "{palette.white}" },
      "ink": { "$value": "#221E1E" },
      "accent": { "$value": "{palette.felt}", "$description": "The string in hand and the next one, nothing else" },
      "onAccent": { "$value": "{palette.white}" }
    },
    "dark": {
      "ground": { "$value": "#120F0E" },
      "ink": { "$value": "#EBE7E6" },
      "accent": { "$value": "#F0655F" },
      "onAccent": { "$value": "#2E0406" }
    }
  },
  "type": {
    "$type": "typography",
    "figure": {
      "$value": {
        "fontFamily": ["Besley", "serif"],
        "fontSize": { "value": 88, "unit": "px" },
        "fontWeight": 700,
        "lineHeight": 1,
        "letterSpacing": { "value": -2, "unit": "px" }
      }
    }
  },
  "space": { "$type": "dimension", "row": { "$value": { "value": 12, "unit": "px" } } },
  "radius": { "$type": "dimension", "panel": { "$value": { "value": 3, "unit": "px" } } },
  "shadow": {
    "$type": "shadow",
    "raised": {
      "$value": {
        "color": "#221E1E29",
        "offsetX": { "value": 0, "unit": "px" },
        "offsetY": { "value": 1, "unit": "px" },
        "blur": { "value": 2, "unit": "px" },
        "spread": { "value": 0, "unit": "px" }
      }
    }
  },
  "motion": { "$type": "duration", "settle": { "$value": { "value": 180, "unit": "ms" } } }
}
```

- Three layers: `palette` holds raw values, `color.light` and `color.dark` give each one a job, and type, space, radius, shadow and motion are named by job too.
- Keep only what a screen uses: about five text styles, six spaces, three corners and two shadows. A value nobody uses is a question for the next person.
- `ramp` gives nine steps of one hue for hovers, tints and quiet grays. Pick from it. It does not choose the hue. [Color](color.md) says how to mix grays, status colors and the dark theme.

```sh
python3 "<skill>/scripts/design_tokens.py" check design/tokens.json
python3 "<skill>/scripts/design_tokens.py" ramp "#C4262E" --chroma 0.005
```

Repeat `check` until every role is there and every pair can be read in both themes.

## Roles

| Role | Job |
| --- | --- |
| `ground`, `raised`, `line` | What everything lies on, a part above it, a thin separation |
| `ink`, `inkSoft` | Usual text and amounts, supporting text |
| `accent`, `onAccent` | The next step or the current thing, and the text on it |
| `success`, `warning`, `danger` | Status text, readable on `ground` and `raised` |
| `accentInk` | The accent as a small word, a line or an icon. A pale accent, such as orange or yellow, always needs it |
| `control`, `sunken`, `accentEdge` | Only when needed: the edge of a field, a track or well, a line around an accent as pale as the ground |

Add a role when the product has a job of its own, such as `slack` for a string still too low. Name it after the job, not the color.

## Theme file

```sh
python3 "<skill>/scripts/design_tokens.py" export design/tokens.json --to ts --out src/theme/tokens.ts
```

`--to` also takes `css`, `dart`, `swift` and `kotlin`. The TypeScript and CSS files were run as they are, and the other three were compiled against stand-ins for Flutter, SwiftUI and Compose, so build the app once after adding one. For XML Views, UIKit, MAUI and NativeScript write that platform's own theme file from the tokens.

- Put the roles into the platform's theme as well: `ground` as background and surface, `accent` as primary, `danger` as error, `line` as outline. Date pickers, switches and dialogs take their colors from there.
- Load the font files, and use the family name exactly as the platform registers it.
- After a change to the tokens, export again. Never edit the exported file.

## DESIGN.md

Written for the next person, or agent, who opens the app. Start with `# ` and the app's name, then these headings in this order. Leave out one that has nothing to say.

| Heading | Answers |
| --- | --- |
| Overview | Who uses it, in what moment, the idea behind the look, what it never looks like, and the three traits if there are any |
| Colors | What each role is for, and where the accent may not go |
| Typography | The family and why, which style each kind of text takes, how amounts are set |
| Layout | Margins, the gaps and what each one separates, small screens and large text |
| Elevation & Depth | Where the light comes from, what is raised and what is sunk |
| Shapes | The corner of each kind of part |
| Motion & Micro-interaction | What moves, when and why, and what happens with reduced motion |
| Voice & Content Strategy | How buttons, empty states and errors are worded, with real examples |
| Components | One line each, with a link to `COMPONENTS.md` when there is a kit |
| Do's and Don'ts | The five decisions people get wrong |

Write rules that settle a question: "Felt red marks the string in hand. Alerts use `danger` and a word." With a token file of your own, put the values on top. The command replaces only its own block and keeps your text.

```sh
python3 "<skill>/scripts/design_tokens.py" document design/tokens.json DESIGN.md
```

## Prove it on a real screen

Build one screen the app needs from the theme alone, in the app's framework, or as a mockup with the CSS export inside. Look at it in light and dark, and [check that it holds](../SKILL.md#6-check-that-it-holds). For HTML, list the values that are not in the tokens:

```sh
python3 "<skill>/scripts/style_census.py" home.html --tokens design/tokens.json
```

The list starts with the most used. Get it under 5 percent: a value that comes back on every row, such as the gap under a title or the width of a cents column, gets a token named for its job, and the rest move to the nearest one. Hand over the source, the theme file, `DESIGN.md` and pictures of the screen in both themes, and say which contrast pairs you changed.
