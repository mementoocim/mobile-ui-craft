# Mobile UI Craft

Give **Codex** or **Claude Code** a mobile screen and a goal. Mobile UI Craft looks at real apps that do the same job, draws three different answers, and builds the best one in your app's framework. It then looks at the result beside those apps, fixes what is weaker, and checks small phones, large text and the first tap.

![Three phone screens. A cinema's Home on black shows tonight's times, a film still, the room with two seats picked in yellow and a yellow button that holds them. A school bus screen in Filipino has a yellow header with twelve minutes left and a line of stops. A building site's roll call on white lists two people still to settle, with blue for the marked choice.](docs/images/v2-apps.png)

**Three one-line prompts, three apps.** Each prompt ran in its own Claude Code session with version 2 and nothing else installed. The picture shows each file as the session left it, from the last of seven test rounds.

| Prompt | What Home answers |
| --- | --- |
| “Make me a premium, App Store quality home screen for a small neighborhood cinema's app. It has no brand yet.” | Which film is on tonight, and where you sit. The best pair of seats is picked already |
| “Gawan mo ako ng home screen para sa app ng magulang na naghihintay ng school bus.” | How long until the bus reaches the stop, and when to leave the house |
| “Make me the main screen of an attendance app for a construction foreman.” | How many are here, and who still has to be settled before work starts |

These are browser prototypes with fictional data. Results vary with the brief, model and available tools.

## Choose a mode

Ask in your own words. The skill picks the mode.

| Mode | Say something like | You get |
| --- | --- | --- |
| **Screen work** · default | “Gawan mo ako ng checkout screen” | The screen in your app, looked at beside real apps and checked on a small phone, with large text and after the main tap |
| **Premium Design** | “premium”, “pang-App Store ang ganda” | The same steps, which are made for it. A small change skips some of them, this never does |
| **UI Kit Builder** | “Gumawa ka ng UI kit” | Components in your framework, one sheet with every state, `COMPONENTS.md` |
| **Design System** | “design system”, “tokens”, “theme” | `tokens.json`, your app's theme file, `DESIGN.md` |
| **Redesign** | “I-redesign mo ang Orders screen” | The screen changed in place, with before and after at the same size |
| **Design Audit** | “I-audit mo”, “score mo” | What goes wrong, worst first, with the place and a fix for each, and what to keep. No file is changed |

**Autopilot is the default in every mode.** The agent decides, builds and shows the result. Ask to see options first and it switches to **Design Exploration**: three directions drawn as whole screens in one picture, a recommendation, and a stop for your choice before it edits the app.

Your app's own brand, theme and components come before the skill's advice. A fix or one more screen keeps the look you have.

## How it works

1. **Name the product and the moment.** Who opens it, what just happened, what they want to know and do next, and what this product would never look like.
2. **Look at real apps.** The screen itself, such as the seat map and not the poster in front of it, [from public store pages](references/research.md) and from your design library when one is connected.
3. **Draw three directions.** Whole first screens that differ in what leads, in how you move and in what the product is as a brand, [not in color alone](references/craft.md). They hang between the real apps, and one is chosen.
4. **Build it** with your app's own parts first.
5. **Look, compare, fix, twice.** First beside the real apps and the chosen draft. Then a second agent that never saw the screen says what it would tap, what the draft had and the finished screen lost, and what it does not understand. It looks once more after the repair.
6. **Check that it holds** on a small phone, with text at 1.5×, in dark and after the main tap. A clean check says nothing about beauty, and the skill says so.
7. **Hand off** with the idea in one sentence, the apps it learned from and what is still untested.
8. **Keep what you decided.** What you approve, pick or rule out goes into your project's [`DESIGN.md`](references/design-file.md), with the date, your reason and the screens to match. The next session starts from that page, in Claude Code, in Codex or in another tool that reads the [open format](https://github.com/google-labs-code/design.md).

A fix or one more screen skips steps 2 and 3 and follows the screens around it. If the agent cannot see the result, it tells you.

## What version 2 changes

![The Orders screen of a small rice shop's app. Before, every order is the same block with a wide green button. After, the order due at 9:30 leads on light gray with its sacks drawn and the only solid button, and each later row shows what to pack.](docs/images/orders-before-after.png)

**One line, one screen, changed inside the app.** The prompt was “I-redesign mo ang Orders screen ng app na ito. Huwag baguhin ang ginagawa nito.” Both pictures show the sample app's web build at 390 × 844 with the same made-up orders. Searching, opening, packing and undo gave the same results before and after. The sample app cut its tab labels on the web, and the redesign mended that too.

Both versions of the skill then got the same seven requests, with the same data, model and screen sizes.

- Three AI judges who did not know which was which preferred version 2 in 31 of 33 looks. The one with a small phone and larger text did so in 11 of 11
- The owner of this repository found the colors of an earlier round ugly. Version 2's [color guide](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/color.md) was the answer, and the owner said yes to the new ones. No person judged the pictures of the last round
- A fresh agent that could only look and tap finished nine of ten tasks with each version. The tenth asks for a call to the bus driver or the school, and neither version's screen offers one
- Both audits named all twelve faults planted in a sample screen and edited nothing. Version 2's also gives scores
- It takes longer: 72 minutes against 56 for all seven requests, and 404,000 tokens against 318,000

[See every pair, what version 2 got wrong first and what this does not show](benchmarks/README.md#what-version-2-did).

## Install

Use Git and a local installation of [Codex](https://developers.openai.com/codex/skills/) or [Claude Code](https://code.claude.com/docs/en/skills). Run the command for your tool in PowerShell, Bash, or Zsh. Run both if you use both tools.

### Codex

```sh
git clone https://github.com/mementoocim/mobile-ui-craft.git "$HOME/.agents/skills/mobile-ui-craft"
```

Open your app project in Codex and **start your request with `$mobile-ui-craft`**. Codex matches skills by name, so a request like “design a home screen” may not load it by itself. Type `/skills` to check that it is listed. Restart Codex if it hasn't picked up the new skill.

### Claude Code

```sh
git clone https://github.com/mementoocim/mobile-ui-craft.git "$HOME/.claude/skills/mobile-ui-craft"
```

Start Claude Code in your app project. Ask for a mobile screen in your own words and the skill loads by itself, or type `/mobile-ui-craft` to call it. If the session was already open, start a new one.

The guides and tools lie outside your project, so Claude Code asks before it opens them. Allow it for the session. Without them the agent works from the short instructions alone. To be asked less often, add this to `permissions.allow` in `~/.claude/settings.json`:

```json
"Read(~/.claude/skills/mobile-ui-craft/**)"
```

**Already installed?** Keep one copy per tool. If the destination exists, check for `SKILL.md` directly inside it. For an existing Git clone, use the [update commands](#update). For a manual or ZIP install, back up local edits before replacing files. If Codex already finds a copy in `~/.codex/skills`, you can keep using it.

## Try it without changing code

Paste this **in the agent chat** while your mobile project is open. In Codex, start with `$mobile-ui-craft` instead of `/mobile-ui-craft`. The prefix is part of the prompt, here and in every example below.

```text
/mobile-ui-craft Audit the checkout screen. Do not edit any files.
```

Replace “checkout” with a screen or source path in your app. In a monorepo, include the app directory so the agent can tell shared code from platform screens.

You get an answer like this one, with a place in the code and a fix for each problem.

> **Not ready.** What the screen says about money is wrong. The amount to collect is cut, and a double tap adds the cash twice.
>
> | | Problem | Where | Fix |
> | --- | --- | --- | --- |
> | 1 | The amount to collect shows as `₱5,1…`, and ₱980.00 reads as `₱98…` | `app/delivery.tsx:99` | Drop the fixed width and the one-line limit |
> | 2 | A double tap on Mark delivered counts the cash twice | `data/route.ts:28` | Lock the button while it sends, count each stop once, add Undo |
> | 3 | Cancel delivery is the strongest button, and one tap cancels | `app/delivery.tsx:76` | Make Mark delivered the main button and ask before a cancel |

*From the benchmark's audit of a sample app, shortened and translated from Filipino. The full answer lists 13 problems and what to keep.*

## More prompts

### A new product with its own look

```text
/mobile-ui-craft Gawan mo ako ng premium na home screen para sa app ng maliit na panaderya.
Wala pa itong brand.
```

### A UI kit for the app you have

```text
/mobile-ui-craft Build a UI kit for this app. Start from our theme file.
Cover the parts that the order and checkout screens share.
```

### Compare designs before coding

```text
/mobile-ui-craft Show me options first for the home screen of a public library app.
```

![Three library Home concepts. A lists loans and holds by due date. B shows a library card and hold shelf number for use at the desk. C browses books as spines on shelves.](docs/images/library-concepts.png)

*Made with version 1.* The agent recommended A because missing a due date costs the reader something, then stopped to ask. Continue in the same conversation with your choice.

```text
Go with A. When a hold is ready, open B's shelf label from its row.
```

For standalone mockups, name the target platform and say **mockups only**. You can do this without an app project.

### One screen in a native app

```text
/mobile-ui-craft Improve the drop off screen of this app.
Couriers use it one-handed outdoors.
```

![A courier drop-off screen in four states: ready to fill in, large text with a missing recipient name, dark theme with cash collected, and delivered](docs/images/compose-states.png)

*Made with version 1.* The skill edited one Kotlin file in a small Jetpack Compose sample and left the validation, theme and dependencies alone. These are desktop renders of the actual screen code with fictional data. The sample has not run on an Android device.

### Exact constraints

```text
/mobile-ui-craft Pagandahin ang scan screen. Kapag may maling amount,
dapat puwedeng itama agad nang hindi nawawala ang ibang fields.
Gamitin ang existing components at huwag magdagdag ng dependencies.
```

## Fonts

The skill keeps your app's typeface, or uses the phone's own. When a product needs its own voice, the [typeface guide](references/fonts.md) lists 39 free families by how their letters are made, from road signs to till receipts.

![Twelve of the typefaces with sample text. Overpass shows a road exit, Andika a reading lesson, Newsreader a headline and IBM Plex Mono a serial number.](docs/images/fonts.png)

Each listed family had the peso sign when checked on December 22, 2026, and all but two had digits of equal width. Many popular ones, such as DM Sans, Figtree and Outfit, had no `₱`. The skill includes no font files. The agent gets the font when a design needs it and checks the file again.

## What works with what

The skill checks the app module, build targets, declared minimum OS, dependency versions, and the code that renders the screen. It recognizes Android Views, Jetpack Compose, SwiftUI, UIKit, React Native, Expo, Flutter, Kotlin or Compose Multiplatform, Ionic, Capacitor, Cordova, NativeScript and .NET MAUI. A shared project can have more than one target.

Design tokens can be written as theme files for CSS, TypeScript, Dart, Swift and Kotlin. The TypeScript files passed a strict compile. The Dart, Swift and Kotlin files compiled against small stand-ins for Flutter, SwiftUI and Compose, not yet inside a real app.

Pictures of a native app need its build tools and a simulator, emulator or phone. Ask the agent to tell source review, builds, mockups and runtime tests apart. Use synthetic records for screenshots.

## Tools

The agent runs these by itself. They use Python 3.8 or newer with no packages to install. Those that take pictures also need Chrome, Chromium or Edge.

| Tool | What it does |
| --- | --- |
| [detect_mobile.py](scripts/detect_mobile.py) | Lists evidence for the app's platform and UI framework. Without Python, the agent [checks by hand](references/platforms.md#detect-by-hand) |
| [screens.py](scripts/screens.py) | Collects screens of real apps on numbered sheets, shows the chosen ones at reading size, and hangs yours between them |
| [photos.py](scripts/photos.py) | Free photographs on numbered sheets, to choose by eye. Saves the chosen ones, names their source and license, and says how wide each stays sharp |
| [check.py](scripts/check.py) | One picture of a page or an app's web build on a small phone, a usual one, with larger text, in dark and after a tap. Fails on what someone cannot read, reach or use, and only mentions the rest |
| [close_up.py](scripts/close_up.py) | Crops at twice the size |
| [before_after.py](scripts/before_after.py) | Two versions side by side at the same size, named or blind |
| [first_screen.py](scripts/first_screen.py) | For a dose, an alarm or a payment that nobody can undo: whether the words and figures quoted in the layout note stay in view on a small phone and with larger text, and what else drops out |
| [preview_sizes.py](scripts/preview_sizes.py), [capture_app.py](scripts/capture_app.py) | A page, or an app's exported web build, at any phone sizes you name, with the same measurements. Not for Flutter, which draws on a canvas |
| [design_tokens.py](scripts/design_tokens.py) | Checks tokens and contrast, makes color ramps, writes theme files |
| [kit_check.py](scripts/kit_check.py) | Finds parts and states that a kit's sheet does not show |
| [style_census.py](scripts/style_census.py) | Counts the sizes, colors, corners and spacing in use, and how many of them lie outside your tokens |
| [color_balance.py](scripts/color_balance.py) | Says how much of a page or a screenshot is white, gray or black and how much is color, and shows it in gray and for red-green color blindness |
| [check_library.py](scripts/check_library.py) | License, age and native code of a free package |

To see one yourself, run this from your app directory. The path is for Codex. Replace `.agents` with `.claude` for Claude Code, and use `python3` if needed.

```sh
python "$HOME/.agents/skills/mobile-ui-craft/scripts/detect_mobile.py" .
```

A preview sheet holds a copy of each screen, so keep it private when the mockup contains private data. The [audit guide](references/audit.md#limits-of-the-tools) lists what these tools cannot show.

## Update

Run the line for each Git install you have. If you used a different directory, substitute its path. What changed is in the [changelog](CHANGELOG.md). Then start a new session, because one that is open goes on with what it has read.

```sh
git -C "$HOME/.agents/skills/mobile-ui-craft" pull --ff-only
```

```sh
git -C "$HOME/.claude/skills/mobile-ui-craft" pull --ff-only
```

## Develop the skill

Run the tests from the skill directory. Browser tests are skipped when Chrome, Chromium or Edge is missing.

```sh
python -m unittest discover -s tests
```

To compare two versions of the skill on the same requests, use the [benchmark](benchmarks/README.md).

## Inside the skill

[Instructions](SKILL.md) · [Craft](references/craft.md) · [Real apps and libraries](references/research.md) · [Layouts](references/design.md) · [Screens for work](references/work-screens.md) · [Color](references/color.md) · [Typefaces](references/fonts.md) · [Platforms](references/platforms.md) · [Identity](references/identity.md) · [Design system](references/design-system.md) · [DESIGN.md](references/design-file.md) · [UI kit](references/ui-kit.md) · [Redesign](references/redesign.md) · [Audit](references/audit.md)

## License

[MIT](LICENSE). Two other design skills shaped the questions this one asks. [Credits](CREDITS.md) says what each inspired. Nothing was copied from them.
