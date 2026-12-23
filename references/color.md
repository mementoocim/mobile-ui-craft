# Color

[Shares](#the-shares) · [Accent](#choose-the-accent) · [Neutrals](#mix-the-neutrals) · [The 30](#fill-the-30) · [Status](#say-a-status) · [States](#make-the-states) · [More hues](#when-one-hue-is-not-enough) · [Dark](#mix-the-dark-theme) · [Check](#check-it)

For a product without a palette, or with only a brand color. An app that has its own palette keeps it, and takes from here how much of each color a screen shows.

Color works by being rare. When nearly everything is white, gray or near black, the one color left says "here".

## The shares

| Part | Of the first screen | What it is |
| --- | --- | --- |
| Ground | about 60 | White, near white or near black. The same on every screen of the app |
| Second area and text | about 30 | Light gray surfaces, a picture, and the ink |
| Accent | about 10, up to 25 as one solid part | The main action and the current thing |

This is what people see all day. In 40 screens of 22 widely used apps, from banks and point of sale to maps and to-do lists, the largest area was white, near white or near black every time. Strong color passed a quarter of the screen in none. Tints took under 7 percent in nine out of ten, so keep them under 15 percent.

**What is solid and the size of a button can be tapped.** A gap, a warning or a marker is a flag, a ring or a tint with `accentInk` words, so nobody presses it.

A palette is three to five colors: ground, second surface, ink, accent, and one more only when it has a job of its own. Status colors come on top and show up only where there is a status.

## Choose the accent

1. **A brand color is the accent**, at its own strength. No other color takes its place, and the World gives lines, shapes and words instead of a second color.
2. **Without one, take the vivid color its people would name first**, as every tuner knows the red of the felt. It is a real thing's own color in daylight: lamps, metal and wood do not give one. A color that needs explaining is the wrong one.
3. **Full strength.** Faded, dusty and antique tones make a screen look old. Start from the table and turn it toward the real thing. A third of those apps are blue, so take blue because the thing is blue, not because it is safe, and yellow because the thing is yellow, not because it is loud.

| Accent | Often known from | Start from | Words on it |
| --- | --- | --- | --- |
| Blue | Water, roads, tools, banks | `#1368E9` | White |
| Green | Plants, money, health, go | `#008148` | White |
| Teal | Care, cleaning, the sea | `#007979` | White |
| Red | Food, music, sport, sales | `#DB1A2B` | White |
| Orange | Building, parcels, food, safety | `#FB6C2B` | Its deepest shade |
| Yellow | Taxis, buses, rainwear | `#FCCF28` | Its deepest shade |
| Violet, pink | Beauty, games, parties | `#7038E5`, `#DB0F75` | White |
| Ink | Clothes, photographs, tools for experts | Near black | White |

4. **Not the color of bad news.** Where things can be late, lost or wrong, red belongs to them, and is the accent only when it is the brand. Ask too what a color means where the app is used: a rising price is red in China, Japan and Korea.
5. **A pale accent is a fill.** Orange and yellow are too light for lines, icons and small words on white. Those take its dark shade, `accentInk`. The filled button is known by its words and needs no outline.

## Mix the neutrals

Take them from the accent's hue, so faint that people still call them white, gray and black: chroma 0.003 to 0.008. A warm accent gets warm grays, a cool one cool grays.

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

## Fill the 30

One part carries each screen. What the person does there decides which:

| On this screen they… | It is carried by | The main button is |
| --- | --- | --- |
| Get one answer or one next step | One solid card or header in the accent, the answer large on it | White, or ink where the words on the accent are ink |
| Work down records, a queue or a form | White cards on a light gray ground, or gray parts on white | The accent, and the current row is marked |
| Read from a step away or in the dark: a timer, a weight, a sign | One near-black card | The accent |
| Choose by looking: food, places, films | The pictures, with only white around them | The accent |

Of those 40 screens, 19 were white and light gray, 16 had one solid part in the accent, 3 were dark, and 2 had a near-black part.

## Say a status

- **What is fine stays gray.** Only the row that needs something has color, so it is found without reading.
- Text at lightness 40 to 50 on a tint of 95 to 97 with chroma 0.02 to 0.04, no larger than its word. Always the word, and a sign where a mistake costs money or health.
- Green near hue 150, amber near 75, red near 25. When the accent stands within 30 degrees of one of them, that status takes a darker tone, a sign and its word on light gray.

## Make the states

Every state is a step of a color that is already there, never a new one.

| State | Made from |
| --- | --- |
| Pressed | The same color, 6 points darker. In a dark theme 6 lighter |
| Selected | Ink with white words, or a tint of the accent at step 97 with `accentInk`. One way in the whole app |
| Unavailable | Light gray with its words at 4.5 to 1, not the accent made pale |
| Focus | A 2 px ring in ink, 2 px away |

## When one hue is not enough

| On the color wheel | Good for | How much |
| --- | --- | --- |
| One hue in several steps | Tools, money, records. Start here | Everything |
| Neighbors, up to 40 degrees apart | Two parts that belong together, a chart with two calm series | The second as a tint |
| Opposites | One thing that must be found at once | A spot. Two equal fields fight |
| Three or more | Categories in data, such as routes or kinds of spending | Small, each beside its name, on a neutral screen |

## Mix the dark theme

Mix it again, from near black: navy, forest and brown grounds are colors too. Parts in front are lighter, not shadowed. The accent keeps its hue, a little weaker and at lightness 65 or more, with its deepest shade for the words on it. A solid part larger than a button would glare at night: make it a raised near-black card, with the accent on its figure or its button. Status words sit at lightness 75 to 82 on tints of 25 to 30.

The app follows the phone's own setting. In a mockup a switch for light and dark stands beside the phone, on a wide window only.

## Check it

```sh
python3 "<skill>/scripts/color_balance.py" home.html --capture colors.png
python3 "<skill>/scripts/design_tokens.py" check tokens.json
```

The first counts the shares from the picture and says what is over. It takes screenshots of any app too. The second checks the pairs of words and grounds in a token file, in both themes: words need a contrast of 4.5 to 1, large words, icons and the edge of a field 3 to 1. Then open the picture and look:

1. **Blurred or from a step away**: the accent or the solid part is found first, and it is what matters now.
2. **In gray**: the main action still stands out, and no two neighbors melt together.
3. **For someone who confuses red and green**: each status is still told by its word or sign.

A screen for a single moment, such as an incoming call, a finished payment or a lock, may be one full color from edge to edge. Say so in the look note.
