# Changelog

## 3.0.1

Repairs after the first run of the tests on a real Windows computer, with Windows 11 and Python 3.13. There 428 of the 430 passed, and with these repairs the other two pass as well. The guides are the same as in 3.0.0.

- Letters in the pictures are smoothed in gray, as on a phone. On Windows they had colored edges
- `screens.py` and `photos.py` know a short address such as `127.1` on Windows too. There it was taken for a name, and behind a proxy another site could point the tool at this computer or the network it is on
- One test gave Windows too little time to notice that nobody answers

## 3.0.0

Version 2 wrote down what good design is and measured whether a screen followed. Its screens were tidy, full and alike. Version 3 looks at real apps before it draws, draws more than one answer, and judges the picture instead of the note.

The first try stood against 2.0 on ten new requests. Blind judges preferred it in 46 of 60 looks, and it missed two of the six conditions written down beforehand. [What came out](benchmarks/README.md#what-the-first-version-3-did), with what was mended since. Three changes to the guide were then tried once on the three requests it had not won. One is won now and two are tied, where two wins were needed. [What came out of that](benchmarks/README.md#the-mended-guide-on-three-requests). The owner saw both results and [chose to release it](benchmarks/README.md#the-decision).

### How a screen is made

- **Three directions**, each a whole first screen with real content. They differ in what leads, how a person moves and what the product is as a brand, and one is chosen from a picture that hangs them between real apps
- **Two rounds of fixing**, then stop. First beside the real apps and the chosen draft, because building adds what people need and costs the draft its force. Then a second agent that never saw the screen says, as the design lead who has to send it back, what is loudest, what the draft had and the finished screen lost, what has no place, what it does not understand and which three things must change. It sees the mended picture once more and says which of its points still stand
- **Less to read.** The [instructions](SKILL.md) and one page on [craft](references/craft.md) are about 15 KB. Version 2 made an agent read 60 to 83 KB before it drew. The other guides open when a task needs them
- **Screens for work**, such as stock, invoices or a ward round, have [a guide of their own](references/work-screens.md): they open with the answer, and one table carries the rest. The fifteen parts live there and no longer shape every other app. The layout note and its check are for the few moments where a figure out of sight does harm, such as a dose

### What it remembers

What you approve, pick or rule out goes into the project's `DESIGN.md` in the same turn, with the date, your reason and the screens to match. Your decisions stand apart from the designer's own. While there are only mockups, [the page](references/design-file.md) also holds every color, text style, corner and gap, which version 2 left out. It keeps to the open [DESIGN.md format](https://github.com/google-labs-code/design.md).

Three apps were continued by a new session that had this page and nothing else. Asked which next screen belongs to the app, the one from this page or the one from the earlier text, blind judges named this page's in 12 of 12 looks. The colors came out the same, where the earlier text had left them to be guessed.

### New tools

| Tool | What it does |
| --- | --- |
| [screens.py](scripts/screens.py) | Finds the step itself, such as a seat map, in every App Store screenshot and in recorded flows. The agent chooses from up to 144 numbered pictures instead of 12 that were cut before anyone had looked. Cuts the phone out of a store advertisement, and hangs your own screens between the chosen ones. Replaces `find_references.py` |
| [photos.py](scripts/photos.py) | Free photographs on numbered sheets. Names the source and license of each, and says how wide it stays sharp |
| [check.py](scripts/check.py) | One command and one picture in place of up to seven. Fails only on what someone cannot read, reach or use, which counts a button whose spoken name leaves out the words on it. Smaller matters are listed and left to the designer, such as an edge or a bar that runs through a line of text |

The older tools now show the pictures, fonts and style sheets that lie next to a page, where they had left them out. A route of a web build is written without its first slash, such as `orders`, because Git Bash on Windows turns `/orders` into a path on the computer.

A mockup takes the phone's clock row and home bar from [one file](assets/phone-bars.html), so nobody draws them again. Its buttons, fields and dialogs are the browser's own, and the screens of one app share their data. A list fades out above the home bar, which no longer strikes a word through.

### Rules that are gone

- Every word and figure in view at once. That holds for work screens where a figure out of sight costs something
- A white or near-black ground with one full color. It is one answer among several. Your own taste belongs in the app's `DESIGN.md`
- Two looks tried on a strip with the same layout, and the note with seven lines about the look
- A first read of a fixed size, one flat tone, a fixed shadow, and no word that may ever leave a page
- The scorecard of twelve criteria. An audit lists what goes wrong, worst first, and gives a score when you ask for one

`scorecard.py` and the guides on look, premium, exploration, scoring and review are gone. What still holds from them stands in [craft](references/craft.md) and [audit](references/audit.md).

## 2.0.1

Repairs for Windows, released together with 3.0.0. The guides are the same as in 2.0.0.

- A computer set to dark no longer turns a light screen dark in pictures and checks. `--dark` still asks for the dark version, now also where a page names both schemes with `color-scheme` or `light-dark()`
- `first_screen.py` ends with an error when a page has no layout note. It said so before and still reported success
- `preview_sizes.py --audit` writes every alphabet on a Windows console, as the other tools do
- `capture_app.py` also opens builds whose page holds checksums for its files
- The benchmark runs on Windows. It finds `npm.cmd`, and stops a session together with everything the session started
- Files keep the same line endings on every system
- The tests are set up to run on Windows and Linux at every push, with the oldest Python the tools promise and a current one. For this release they passed on Linux and on Windows Python in an emulator. They have not run on a Windows machine yet

## 2.0.0

Version 1 made an agent write down where things go and check that nothing breaks. About the look it only gave advice. Version 2 makes the look a decision with its own note, its own finish pass and its own checks.

### Every new screen

- A layout note that quotes the words and figures this moment cannot do without, and a tool that fails while one of them is out of view on a small phone or with larger text
- A [look note](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/look.md) before any markup: the world it comes from, areas of tone, the first read, type, color, depth and the one part made for this product
- Three to five [real apps](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/research.md) opened for a new app or flow, one decision taken from each, nothing copied
- A finish pass at twice the size, with the worst faults named in terms someone could measure
- One order for what wins when two rules disagree
- What a finished row, field, open question, scan, choice and main step has, in the [design guide](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/design.md#make-the-parts-work)
- A [color guide](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/color.md): white, near white or near black carries the screen, and one full color says where to look. Its numbers come from 40 screens of 22 widely used apps
- A [typeface guide](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/fonts.md) of 39 free families by how their letters are made, where version 1 listed 18 by mood

### Five modes

[Premium Design](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/premium.md), [UI Kit Builder](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/ui-kit.md), [Design System](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/design-system.md), [Redesign](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/redesign.md) and [Design Audit](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/scoring.md). They start only when asked for. Autopilot is still the default in each, and Design Exploration still shows options first.

### New tools

All use only Python's standard library and an installed Chrome, Chromium or Edge.

| Tool | What it does |
| --- | --- |
| [design_tokens.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/design_tokens.py) | Checks a token file and its contrast in light and dark, makes color ramps, writes theme files for CSS, TypeScript, Dart, Swift and Kotlin, and fills the values in `DESIGN.md` |
| [kit_check.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/kit_check.py) | Finds parts and states that a kit's sheet does not show |
| [scorecard.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/scorecard.py) | Twelve criteria with evidence, blockers and a verdict from the weakest part |
| [before_after.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/before_after.py) | Two versions side by side at the same size, named or blind |
| [capture_app.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/capture_app.py) | Pictures and an audit of an app's exported web build, except Flutter's |
| [first_screen.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/first_screen.py) | Holds a page to the words its layout note promises. Lists what else the first screen loses on a small phone or with larger text, which words left the page altogether, marks that stand at another place in every row, a page that opens scrolled, amounts read out in two parts, and how much of the height stays pinned |
| [style_census.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/style_census.py) | Counts the sizes, colors, corners and spacing in use, and the share outside a token file |
| [color_balance.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/color_balance.py) | How much of a page or a screenshot is neutral, soft and strong color, with the same screen in gray and as someone who confuses red and green sees it |
| [close_up.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/close_up.py) | Crops at twice the size for the finish pass |
| [find_references.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/find_references.py) | One sheet of real app screens for the same job |
| [check_library.py](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/scripts/check_library.py) | License, age and native code of a free package |

### Unchanged

Platform detection, the table that leads from a task to a layout, Design Exploration, the checks at three sizes and with larger text, and the three older scripts with their tests, byte for byte.

### Removed

`references/sources.md`. Its links to platform resources are in [real apps and libraries](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/research.md), and the two skills that shaped this version are in the [credits](CREDITS.md).

## 1.0.0

Platform detection, layouts chosen from the task, Design Exploration, a typeface guide and a preview tool with an audit.
