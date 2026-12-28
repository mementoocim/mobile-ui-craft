# Mobile UI Craft

Give **Codex** or **Claude Code** a mobile screen and a goal. Mobile UI Craft picks a layout from what the person needs to do, gives it a look that belongs to that product, builds it in your app's framework, and checks it on small phones, with large text and after the first tap.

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
| **Screen work** · default | “Gawan mo ako ng checkout screen” | The screen in your app, checked at three sizes and with large text |
| **Premium Design** | “premium”, “pang-App Store ang ganda” | Real apps as a basis, one art direction, the screens and their tokens, and a score from a fresh reviewer |
| **UI Kit Builder** | “Gumawa ka ng UI kit” | Components in your framework, one sheet with every state, `COMPONENTS.md` |
| **Design System** | “design system”, “tokens”, “theme” | `tokens.json`, your app's theme file, `DESIGN.md` |
| **Redesign** | “I-redesign mo ang Orders screen” | The screen changed in place, with before and after at the same size |
| **Design Audit** | “I-audit mo”, “score mo” | A scorecard and a ranked list of problems. No file is changed |

**Autopilot is the default in every mode.** The agent decides, builds and shows the result. Ask to see options first and it switches to **Design Exploration**: three concepts by default, their tradeoffs, and a stop for your choice before it edits the app.

Your app's own brand, theme and components come before the skill's advice. A fix or one more screen keeps the look you have.

## How it works

1. **Find the target.** Which app, which framework, which file draws the screen.
2. **Write the layout note.** Who is holding the phone, which words and figures stay in view on every phone, which layout fits and [which one was rejected](references/design.md#choose-a-layout-from-the-task).
3. **Write the look note.** [Seven lines before any markup](references/look.md): the world it comes from, areas of tone, the first read, type, color, depth and the one part made for this product. Without a palette, [color](references/color.md) follows 60-30-10: a white or near black ground, grays, and one full color.
4. **Build it** with your app's own parts first.
5. **Look at it** on a small phone, a common one and a wide one, with text at 1.5×, in dark and after the main tap.
6. **Finish it.** Study crops at twice the size, name the worst faults and fix them.

If the agent cannot see the result, it tells you.

## What version 2 changes

![The Orders screen of a small rice shop's app. Before, every order is the same block with a wide green button. After, the order due at 9:30 leads on light gray with its sacks drawn and the only solid button, and each later row shows what to pack.](docs/images/orders-before-after.png)

**One line, one screen, changed inside the app.** The prompt was “I-redesign mo ang Orders screen ng app na ito. Huwag baguhin ang ginagawa nito.” Both pictures show the sample app's web build at 390 × 844 with the same made-up orders. Searching, opening, packing and undo gave the same results before and after. The sample app cut its tab labels on the web, and the redesign mended that too.

Both versions of the skill then got the same seven requests, with the same data, model and screen sizes.

- Three AI judges who did not know which was which preferred version 2 in 31 of 33 looks. The one with a small phone and larger text did so in 11 of 11
- The owner of this repository found the colors of an earlier round ugly. The [color guide](references/color.md) is the answer, and the owner said yes to the new ones. No person judged the pictures of the last round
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

You get a scorecard like this one, with a place in the code and a fix for each problem.

> **Not ready.** What the screen says about money is wrong. The amount to collect is cut, and a double tap adds the cash twice.
>
> | | Problem | Where | Fix |
> | --- | --- | --- | --- |
> | 1 | The amount to collect shows as `₱5,1…`, and ₱980.00 reads as `₱98…` | `app/delivery.tsx:99` | Drop the fixed width and the one-line limit |
> | 2 | A double tap on Mark delivered counts the cash twice | `data/route.ts:28` | Lock the button while it sends, count each stop once, add Undo |
> | 3 | Cancel delivery is the strongest button, and one tap cancels | `app/delivery.tsx:76` | Make Mark delivered the main button and ask before a cancel |
>
> | Criterion | Score | Criterion | Score |
> | --- | --- | --- | --- |
> | First read | 1 | Task | 1 |
> | Composition | 2 | States | 0 |
> | Type | 1 | Pressure | 1 |
> | Color | 1 | Consistency | 1 |
> | Identity | 1 | Legible | 1 |
> | Finish | 1 | Without seeing | 1 |

*From the benchmark's audit of a sample app, shortened and translated from Filipino. Scores run from 0 to 4. The full answer lists 13 problems and what to keep.*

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
| [preview_sizes.py](scripts/preview_sizes.py) | Shows a mockup at three phone sizes, with larger text or in dark, and measures clipped text, contrast and tap targets |
| [capture_app.py](scripts/capture_app.py) | The same for an app's exported web build, such as one from Expo or Ionic. Not for Flutter, which draws on a canvas |
| [before_after.py](scripts/before_after.py) | Two versions side by side at the same size, named or blind |
| [first_screen.py](scripts/first_screen.py) | Whether the words and figures quoted in the layout note stay in view on a small phone and with larger text. What else drops off the first screen or leaves the page, marks that stand at another place in every row, amounts read out in two parts, and how much of the height stays pinned |
| [close_up.py](scripts/close_up.py) | Crops at twice the size |
| [style_census.py](scripts/style_census.py) | Counts the sizes, colors, corners and spacing in use, and how many of them lie outside your tokens |
| [color_balance.py](scripts/color_balance.py) | Says how much of a page or a screenshot is white, gray or black and how much is color, and shows it in gray and for red-green color blindness |
| [design_tokens.py](scripts/design_tokens.py) | Checks tokens and contrast, makes color ramps, writes theme files |
| [kit_check.py](scripts/kit_check.py) | Finds parts and states that a kit's sheet does not show |
| [scorecard.py](scripts/scorecard.py) | Twelve criteria with evidence and a verdict from the weakest part |
| [screens.py](scripts/screens.py) | Collects screens of real apps on numbered sheets, shows the chosen ones at reading size, and hangs yours between them |
| [check_library.py](scripts/check_library.py) | License, age and native code of a free package |

To see one yourself, run this from your app directory. The path is for Codex. Replace `.agents` with `.claude` for Claude Code, and use `python3` if needed.

```sh
python "$HOME/.agents/skills/mobile-ui-craft/scripts/detect_mobile.py" .
```

A preview sheet holds a copy of each screen, so keep it private when the mockup contains private data. The [review guide](references/verify.md#limits-of-the-preview-tool) lists what the preview cannot show.

## Update

Run the line for each Git install you have. If you used a different directory, substitute its path. What changed is in the [changelog](CHANGELOG.md).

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

[Instructions](SKILL.md) · [Design decisions](references/design.md) · [Look](references/look.md) · [Color](references/color.md) · [Premium](references/premium.md) · [Identity](references/identity.md) · [Design system](references/design-system.md) · [UI kit](references/ui-kit.md) · [Redesign](references/redesign.md) · [Audit and score](references/scoring.md) · [Exploration](references/exploration.md) · [Real apps and libraries](references/research.md) · [Platform guide](references/platforms.md) · [Typefaces](references/fonts.md) · [Review](references/verify.md)

## License

[MIT](LICENSE). Two other design skills shaped the questions this one asks. [Credits](CREDITS.md) says what each inspired. Nothing was copied from them.
