# Changelog

## 2.0.1

Repairs for Windows. The guides are the same as in 2.0.0.

- A computer set to dark no longer turns a light screen dark in pictures and checks. `--dark` still asks for the dark version, now also where a page names both schemes with `color-scheme` or `light-dark()`
- `first_screen.py` ends with an error when a page has no layout note. It said so before and still reported success
- `preview_sizes.py --audit` writes every alphabet on a Windows console, as the other tools do
- `capture_app.py` also opens builds whose page holds checksums for its files
- The benchmark runs on Windows. It finds `npm.cmd`, and stops a session together with everything the session started
- Files keep the same line endings on every system
- The tests run on Windows and Linux at every push, with the oldest Python the tools promise and a current one

## 2.0.0

Version 1 made an agent write down where things go and check that nothing breaks. About the look it only gave advice. Version 2 makes the look a decision with its own note, its own finish pass and its own checks.

### Every new screen

- A layout note that quotes the words and figures this moment cannot do without, and a tool that fails while one of them is out of view on a small phone or with larger text
- A [look note](references/look.md) before any markup: the world it comes from, areas of tone, the first read, type, color, depth and the one part made for this product
- Three to five [real apps](references/research.md) opened for a new app or flow, one decision taken from each, nothing copied
- A finish pass at twice the size, with the worst faults named in terms someone could measure
- One order for what wins when two rules disagree
- What a finished row, field, open question, scan, choice and main step has, in the [design guide](references/design.md#make-the-parts-work)
- A [color guide](references/color.md): white, near white or near black carries the screen, and one full color says where to look. Its numbers come from 40 screens of 22 widely used apps
- A [typeface guide](references/fonts.md) of 39 free families by how their letters are made, where version 1 listed 18 by mood

### Five modes

[Premium Design](references/premium.md), [UI Kit Builder](references/ui-kit.md), [Design System](references/design-system.md), [Redesign](references/redesign.md) and [Design Audit](references/scoring.md). They start only when asked for. Autopilot is still the default in each, and Design Exploration still shows options first.

### New tools

All use only Python's standard library and an installed Chrome, Chromium or Edge.

| Tool | What it does |
| --- | --- |
| [design_tokens.py](scripts/design_tokens.py) | Checks a token file and its contrast in light and dark, makes color ramps, writes theme files for CSS, TypeScript, Dart, Swift and Kotlin, and fills the values in `DESIGN.md` |
| [kit_check.py](scripts/kit_check.py) | Finds parts and states that a kit's sheet does not show |
| [scorecard.py](scripts/scorecard.py) | Twelve criteria with evidence, blockers and a verdict from the weakest part |
| [before_after.py](scripts/before_after.py) | Two versions side by side at the same size, named or blind |
| [capture_app.py](scripts/capture_app.py) | Pictures and an audit of an app's exported web build, except Flutter's |
| [first_screen.py](scripts/first_screen.py) | Holds a page to the words its layout note promises. Lists what else the first screen loses on a small phone or with larger text, which words left the page altogether, marks that stand at another place in every row, a page that opens scrolled, amounts read out in two parts, and how much of the height stays pinned |
| [style_census.py](scripts/style_census.py) | Counts the sizes, colors, corners and spacing in use, and the share outside a token file |
| [color_balance.py](scripts/color_balance.py) | How much of a page or a screenshot is neutral, soft and strong color, with the same screen in gray and as someone who confuses red and green sees it |
| [close_up.py](scripts/close_up.py) | Crops at twice the size for the finish pass |
| [find_references.py](scripts/find_references.py) | One sheet of real app screens for the same job |
| [check_library.py](scripts/check_library.py) | License, age and native code of a free package |

### Unchanged

Platform detection, the table that leads from a task to a layout, Design Exploration, the checks at three sizes and with larger text, and the three older scripts with their tests, byte for byte.

### Removed

`references/sources.md`. Its links to platform resources are in [real apps and libraries](references/research.md), and the two skills that shaped this version are in the [credits](CREDITS.md).

## 1.0.0

Platform detection, layouts chosen from the task, Design Exploration, a typeface guide and a preview tool with an audit.
