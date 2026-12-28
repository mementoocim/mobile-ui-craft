# Color

[Palette](#from-the-direction-to-a-palette) · [Neutrals](#mix-the-neutrals) · [Status](#say-a-status) · [States](#make-the-states) · [Dark](#mix-the-dark-theme) · [Check](#check-it)

Which colors, how many and how loud is decided by the [direction](craft.md#choose-the-art-direction), and by what the user and `DESIGN.md` say. This page turns them into a palette that can be read on every screen, in light and in dark. An app that has a palette keeps it.

## From the direction to a palette

- **One job for each color**, written down: "felt red: the string in hand and the next one". A color that means something never decorates.
- **The brand color keeps its own strength.** Orange, yellow and other pale colors carry their own deepest shade as text, not white, and are too light for lines, icons and small words on white. Those take a dark partner, `accentInk`.
- **Bad news needs its own color.** Where things can be late, lost or wrong, red belongs to them and is the main color only when it is the brand. A rising price is red in China, Japan and Korea.
- **What is solid and the size of a button can be tapped.** A gap, a warning or a marker is a flag, a line or a tint, so nobody presses it.

## Mix the neutrals

Take them from the main color's hue, so faint that people still call them white, gray and black: chroma 0.003 to 0.008.

```sh
python3 "<skill>/scripts/design_tokens.py" ramp "#C4262E" --chroma 0.005
```

| Job | Light | Dark |
| --- | --- | --- |
| `ground` | White or step 99, or step 97 under white cards | Lightness 15 to 18 |
| `raised` | White, with a line or a shadow | 4 to 6 points lighter than the ground |
| `sunken`, second surface | Step 97 | 3 points darker than the ground |
| `line` | Step 93 or 87 | Step 36 |
| `control`, the edge of a field or an outlined button | Step 52 | Lightness 56 |
| `inkSoft` | Step 52 | Step 70 or a little lighter |
| `ink` | Step 24 or 17 | Step 97 or 93 |

## Say a status

- What is fine stays quiet. Only what needs something has color, so it is found without reading.
- Text at lightness 40 to 50 on a tint of 95 to 97 with chroma 0.02 to 0.04. Always the word, and a sign where a mistake costs money or health.
- Green near hue 150, amber near 75, red near 25. When a color of the brand stands within 30 degrees of one of them, that status takes a darker tone, a sign and its word on light gray.

## Make the states

Every state is a step of a color that is already there, never a new one.

| State | Made from |
| --- | --- |
| Pressed | The same color, 6 points darker. In a dark theme 6 lighter |
| Selected | One way in the whole app: ink with light words, or a tint with `accentInk` |
| Unavailable | Light gray with its words at 4.5 to 1, not the accent made pale |
| Focus | A 2 px ring in ink, 2 px away |

## Mix the dark theme

Mix it again instead of inverting it. Parts in front are lighter, not shadowed. The accent keeps its hue, a little weaker and at lightness 65 or more, with its deepest shade for the words on it. A large solid part would glare at night, so it becomes a raised dark card with the color on its figure or its button. Status words sit at lightness 75 to 82 on tints of 25 to 30.

The app follows the phone's own setting. In a mockup a switch for light and dark stands beside the phone, on a wide window only.

## Check it

```sh
python3 "<skill>/scripts/design_tokens.py" check tokens.json
python3 "<skill>/scripts/color_balance.py" home.html --capture colors.png
```

The first checks the pairs of words and grounds in a token file, in both themes: words need a contrast of 4.5 to 1, large words, icons and the edge of a field 3 to 1. The second counts how much of the picture each color takes, for a page or a screenshot of any app, and shows it in gray and as someone sees it who confuses red and green. There the main action still stands out, no two neighbors melt together, and each status is told by its word or sign.
