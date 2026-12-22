# Mobile UI Craft

Give **Codex** or **Claude Code** a mobile screen and a goal. Mobile UI Craft picks a layout from what the person needs to do, builds it in your app's framework, and checks it on small screens, with large text and after the first tap.

![Three Home screens at 390 × 844. Recipes opens on a dish you can cook now with a shelf of ingredients at the bottom. Messaging shows five unanswered messages in full with a reply under each. Weather is an hourly list beside a rain chart that says when the rain will stop.](docs/images/fresh-sessions.png)

**Three one-line prompts, three layouts.** Each prompt ran in its own Claude Code session with this version of the skill and nothing else installed. These are the first finished results. None was changed after comparing them.

| Prompt | What Home answers |
| --- | --- |
| Gawan mo ako ng home screen para sa recipe app. | **What can I cook with what I have?** Tap an ingredient you ran out of and the suggestions change. |
| Make me a home screen for a messaging app. | **Who is waiting on me?** Read the whole message and reply without opening the chat. |
| Gawan mo ako ng home screen para sa weather app. | **Leave now or wait?** Pick an hour to see how hard it will rain. |

These are browser prototypes with fictional data. Results vary with the brief, model and available tools.

## Choose a mode

| Mode | What happens |
| --- | --- |
| **Autopilot** · default | The agent picks a direction, builds the screen, and verifies what it can. An audit stays read-only. |
| **Design Exploration** | Ask for options first. The agent compares three visual concepts by default, explains the tradeoffs, and waits for your choice before editing the app. |

Both modes follow the same steps. The agent describes the moment the screen is for, [chooses a layout](references/design.md#choose-a-layout-from-the-task) and rejects a different one, decides what gives way when space is tight, then [reviews the rendered result](references/verify.md). If it cannot see the result, it tells you.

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

**Already installed?** Keep one copy per tool. If the destination exists, check for `SKILL.md` directly inside it. For an existing Git clone, use the update commands below. For a manual or ZIP install, back up local edits before replacing files. If Codex already finds a copy in `~/.codex/skills`, you can keep using it.

## Try it without changing code

Paste one of these prompts **in the agent chat** while your mobile project is open. The `$` and `/` prefixes are part of the prompt.

**Codex**

```text
$mobile-ui-craft Audit the checkout screen. Identify the platform and UI framework,
then list the three biggest usability issues. Do not edit any files.
```

**Claude Code**

```text
/mobile-ui-craft Audit the checkout screen. Identify the platform and UI framework,
then list the three biggest usability issues. Do not edit any files.
```

Replace “checkout” with a screen or source path in your app. In a monorepo, include the app directory so the agent can distinguish shared code from platform-specific screens.

## What the review catches

A mockup can look finished at one size and fail on someone's phone. We gave the earlier version of this skill and a draft of this one the same prompt, “Make me a home screen for a medicine reminder app,” in separate sessions. This is how each result looks on a 320 px wide screen with text at 1.5×.

<p align="center">
  <img src="docs/images/large-text.png" width="560" alt="Before, the name Amoxicillin breaks inside the word and Today spills out of its box. After, every medicine name is whole and Mark all 4 taken stays on screen.">
</p>

In the first, *Amoxicillin* breaks inside the word and the button is off screen. In the second, every name stays whole and the main action stays in reach.

The [preview tool](scripts/preview_sizes.py) makes these checks repeatable. It shows a self-contained HTML mockup at three phone sizes, with larger text, in dark mode, or before and after a tap. It also measures clipped and colliding text, broken words, contrast, tap targets and content hidden behind bars. It needs Python 3.8+ and an installed Chrome, Chromium or Edge. This example uses the Codex install path.

```sh
python "$HOME/.agents/skills/mobile-ui-craft/scripts/preview_sizes.py" home.html review.html --text-scale 1.5 --capture review.png --audit
```

To compare several screens at the same size, add `--compare second.html third.html`. Add `--squint` to blur them and see whether their structure really differs. The output embeds each input, so keep it private when the prototypes contain private data. See the [review guide](references/verify.md#limits-of-the-preview-tool) for limits.

## Sample prompts

Use either tool for any example. Swap only the first token between `$mobile-ui-craft` and `/mobile-ui-craft`.

### Improve a screen in your app

```text
/mobile-ui-craft Improve the drop off screen of this app.
Couriers use it one-handed outdoors.
```

![A courier drop-off screen in four states: ready to fill in, large text with a missing recipient name, dark theme with cash collected, and delivered](docs/images/compose-states.png)

The skill edited one Kotlin file in a small Jetpack Compose sample and left the validation, theme and dependencies alone. *These are desktop renders of the actual screen code with fictional data. The sample has not run on an Android device.*

### Compare designs before coding

```text
/mobile-ui-craft Design exploration: show me options first
for the home screen of a public library app.
```

![Three library Home concepts. A lists loans and holds by due date. B shows a library card and hold shelf number for use at the desk. C browses books as spines on shelves.](docs/images/library-concepts.png)

The agent recommended A because missing a due date costs the reader something, then stopped to ask. Continue in the same conversation with your choice.

```text
Go with A. When a hold is ready, open B's shelf label from its row.
```

For standalone mockups, specify the target platform and say **mockups only**. You can do this without an app project.

### Build a Home screen like Papel B

| [A · Spending](docs/images/papel-spending.png) | [B · Review inbox](docs/images/papel-review.png) | [C · Capture](docs/images/papel-capture.png) |
| :---: | :---: | :---: |
| ![Monthly spending above a chart and recent receipts](docs/images/papel-spending.png) | ![Blue folder holding three receipts with a button to review ₱2,707.50](docs/images/papel-review.png) | ![Simulated scanner framing a coffee receipt with a reachable shutter](docs/images/papel-capture.png) |

**Why B works for Home.** Someone returning to finish their receipts can see how many are waiting, check the total and open the queue in one tap. The folder does all three jobs. A works well for checking monthly spending and C for scanning a new receipt.

*Screenshots of Papel, a fictional iOS-style prototype with sample data and a simulated camera. Select a heading to open the full-size image.*

```text
$mobile-ui-craft Redesign the receipt app's Home screen. Use Papel B as a
reference. Make the review queue the first thing I see. Show the pending
count and total on a folder that opens the queue in one tap. Keep recently
saved receipts below it. Use the app's own branding. Check the layout with
three pending receipts and again with none. Show me the rendered result.
```

For a different product, describe what the person is coming back to do.

### Set exact constraints

```text
$mobile-ui-craft Improve the Android invoice review screen. Make the total easy
to scan, align peso amounts, and keep Confirm reachable. Preserve the existing
validation and approval flow. Check light and dark themes with synthetic data.
```

<p align="center">
  <img src="docs/images/android-light.png" width="310" alt="Android invoice review in light mode with a prominent peso total and a confirmation button">
  <img src="docs/images/android-dark.png" width="310" alt="The same invoice in dark mode with aligned line item amounts">
</p>

*Android emulator screenshots of a sample screen built for this guide. Both themes show the same fictional invoice. The sample app is separate from the skill.*

### Refine a shared screen

```text
$mobile-ui-craft Fix the signup form in apps/mobile. Keep the shared brand
styles. Adapt keyboard behavior, date pickers, and back navigation to iOS
and Android. Test long names and large text. Report untested platforms.
```

### Ask in Taglish

```text
/mobile-ui-craft Pagandahin ang scan screen. Kapag may maling amount,
dapat puwedeng itama agad nang hindi nawawala ang ibang fields.
Gamitin ang existing components at huwag magdagdag ng dependencies.
```

## Fonts

The skill keeps your app's typeface, or uses the phone's own. When a product needs its own voice, the [typeface guide](references/fonts.md) lists 18 free families by what they suit.

![Twelve of the typefaces with sample text. Overpass shows a road exit, Andika a reading lesson, Newsreader a headline and IBM Plex Mono a serial number.](docs/images/fonts.png)

Each listed family had the peso sign and digits of equal width when checked on December 22, 2026. Many popular ones, such as DM Sans, Figtree and Outfit, had no `₱`. The skill includes no font files. The agent gets the font when a design needs it and checks the file again.

To ask for one, name it or describe the voice.

```text
/mobile-ui-craft Make a home screen for a jeepney route app.
Try a road sign typeface for the route names.
```

## How detection works

The skill checks the app module, build targets, declared minimum OS, dependency versions, and the code that renders the screen. It recognizes Android Views, Jetpack Compose, SwiftUI, UIKit, React Native, Expo, Flutter, Kotlin or Compose Multiplatform, Ionic, Capacitor, Cordova, NativeScript and .NET MAUI. A shared project can have more than one target.

The [read-only detector](scripts/detect_mobile.py) uses Python 3.8+ with no external packages. Without Python, the agent can [inspect the project manually](references/platforms.md#detect-by-hand). To see the evidence yourself, run this from your app directory using the Codex install path, or replace `.agents` with `.claude` for Claude Code.

```sh
python "$HOME/.agents/skills/mobile-ui-craft/scripts/detect_mobile.py" .
```

Use `python3` if needed. Append `--screen path/to/Screen.kt` to focus on a source file relative to the app directory. The script lists evidence. The agent checks which target actually owns the screen.

Visual checks of a native app depend on its build tools and an available simulator, emulator, or device. Ask the agent to distinguish source review, successful builds, mockups, and runtime tests. Use synthetic records for screenshots.

<details>
<summary>More results from earlier versions</summary>

**Ride-hailing, budget and language learning.** Three separate sessions with one-line prompts.

![Tara uses a map with a destination sheet, Pitaka compares budget categories and Nihongo opens on a picture quiz](docs/images/three-apps.png)

**Receipts and podcasts.** Papel opens a queue of receipts. Tinig resumes an episode. Playback is simulated.

![Papel's review folder beside Tinig's illustrated episode and waveform](docs/images/papel-tinig.png)

**Plant care at three sizes.** Checking off a task updates both the illustration and the list.

![Sibol showing three plant care tasks on compact, medium and wide phone viewports](docs/images/sibol-sizes.png)

**Invoice review concepts.**

![Three iOS invoice review mockups emphasizing the amount, the original invoice, or the merchant](docs/images/invoice-concepts.png)

</details>

## Update

Run the matching line for each Git-based install. If you used a different directory, substitute its path.

```sh
git -C "$HOME/.agents/skills/mobile-ui-craft" pull --ff-only
git -C "$HOME/.claude/skills/mobile-ui-craft" pull --ff-only
```

## Develop the skill

Run the tests from the skill directory. Browser tests are skipped when Chrome, Chromium or Edge is missing.

```sh
python -m unittest discover -s tests
```

## Inside the skill

[Instructions](SKILL.md) · [Design decisions](references/design.md) · [Exploration](references/exploration.md) · [Platform guide](references/platforms.md) · [Typefaces](references/fonts.md) · [Look](references/look.md) · [Premium](references/premium.md) · [Identity](references/identity.md) · [Design system](references/design-system.md) · [UI kit](references/ui-kit.md) · [Redesign](references/redesign.md) · [Audit and score](references/scoring.md) · [Real apps and libraries](references/research.md) · [Review](references/verify.md)
