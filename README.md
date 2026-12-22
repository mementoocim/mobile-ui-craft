# Mobile UI Craft

Give **Codex** or **Claude Code** a mobile screen and a goal. Mobile UI Craft detects the platform and framework, builds on your existing components, and reviews the result at phone size when it can render the screen.

![Three independent Home screens at 390 × 844. Tara uses a map with a destination sheet, Pitaka compares budget categories and Nihongo opens on a picture quiz.](docs/images/three-apps.png)

**Three short prompts, three layouts.** We ran each prompt in a separate session with the same skill. The design brief changed only the kind of app. Each session produced an interactive HTML prototype with sample data and a 390 × 844 preview. No screen was redesigned after comparing them.

| Prompt | What you can do on Home |
| --- | --- |
| Gawan mo ako ng home screen para sa ride-hailing app. | **Tara** keeps the pickup visible while you choose a destination and preview a simulated fare. |
| Gawan mo ako ng home screen para sa budget tracker app. | **Pitaka** aligns spent and remaining amounts by category. Adding an expense updates the figures and gauge. |
| Gawan mo ako ng home screen para sa language learning app. | **Nihongo** starts with a Japanese word and four illustrated answers. Tap one to get feedback. |

The skill chooses a layout from what the person needs to see and do together. It checks the result against the same standards for readability, reachability, detail and feedback across products. These examples are browser prototypes. Results will vary with the brief, model and available tools.

## Choose a mode

| Mode | What happens |
| --- | --- |
| **Autopilot** · default | For implementation requests, the agent picks a direction, edits the screen, and verifies what it can. An audit stays read-only. |
| **Design Exploration** | Ask for options first. The agent compares three visual concepts by default, explains the tradeoffs, and waits for your choice before editing the app. |

Both modes use the [visual review process](references/design.md). The agent studies available references, picks a layout around the user's next action, then [checks the rendered screen](references/verify.md) for hierarchy, clipping and generic elements. If it cannot inspect the result, it reports that gap.

## Install

Use Git and a local installation of [Codex](https://developers.openai.com/codex/skills/) or [Claude Code](https://code.claude.com/docs/en/skills). Run the command for your tool in PowerShell, Bash, or Zsh. Run both if you use both tools.

### Codex

```sh
git clone https://github.com/mementoocim/mobile-ui-craft.git "$HOME/.agents/skills/mobile-ui-craft"
```

Open your app project in Codex. In the CLI, type `/skills` and look for **Mobile UI Craft**, or type `$` and select `mobile-ui-craft`. Restart Codex if it hasn't picked up the new skill.

### Claude Code

```sh
git clone https://github.com/mementoocim/mobile-ui-craft.git "$HOME/.claude/skills/mobile-ui-craft"
```

Start Claude Code in your app project. Type `/mobile-ui-craft` to find the command. If the session was already open, start a new one.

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

## Sample prompts

Use either tool for any example. Swap only the first token between `$mobile-ui-craft` and `/mobile-ui-craft`.

### Start with a short brief

```text
$mobile-ui-craft Gawan mo ako ng home screen para sa podcast app.
```

![Papel's review folder beside Tinig's illustrated episode and waveform](references/papel-tinig.png)

Papel opens a queue of receipts. Tinig lets listeners resume an episode at 12:34. The two mockups illustrate how the same skill can use different layouts, visual details and controls. Playback is simulated. A short prompt leaves those design decisions to the agent. Add constraints when they matter to your product.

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

For a different product, describe what the person is coming back to do. A podcast player might put the current episode, time remaining and resume button together.

### Improve a screen in Autopilot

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

### Compare designs before coding

```text
/mobile-ui-craft Design Exploration. Show three iOS invoice review concepts.
Use teal and the same merchant, date, and peso amount in each. Compare an
amount-first layout, a document preview, and a merchant-first layout.
Recommend one and wait for my choice before changing the app.
```

![Three iOS invoice review mockups emphasizing the amount, the original invoice, or the merchant](docs/images/invoice-concepts.png)

Continue in the same conversation with your selection.

```text
Implement B with the total from A. Keep the existing confirmation step.
```

For standalone mockups, specify the target platform and say **mockups only**. You can do this without an app project.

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

## How detection and verification work

The skill checks the app module, build targets, dependency versions, and the code that renders the screen. It recognizes Android Views, Jetpack Compose, SwiftUI, UIKit, React Native, Expo, Flutter, and Kotlin or Compose Multiplatform. A shared project can have more than one target.

The optional [read-only detector](scripts/detect_mobile.py) uses Python 3.8+ with no external packages. Without Python, the agent can [inspect the project manually](references/platforms.md). To see the evidence yourself, run this from your app directory using the Codex install path, or replace `.agents` with `.claude` for Claude Code.

```sh
python "$HOME/.agents/skills/mobile-ui-craft/scripts/detect_mobile.py" .
```

Use `python3` if needed. Append `--screen path/to/Screen.kt` to focus on a source file relative to the app directory. The script lists evidence. The agent checks which target actually owns the screen.

Visual checks depend on the project's build tools and an available simulator, emulator, or device. Ask the agent to distinguish source review, successful builds, mockups, and runtime tests. Use synthetic records for screenshots.

For a self-contained HTML mockup, ask the agent to compare phone sizes. The optional [size viewer](scripts/preview_sizes.py) builds a local page with three independently interactive frames at 320, 390 and 430 CSS pixels wide. See the [review instructions](references/verify.md#compare-standalone-mockups) for limits and usage.

To compare several trusted, self-contained mockups at **the same size**, pass the first file, a new output path and the other files. This example uses the Codex install path. The viewer works with any project and includes a grayscale toggle.

```sh
python "$HOME/.agents/skills/mobile-ui-craft/scripts/preview_sizes.py" ride.html comparison.html --compare budget.html language.html
```

Open `comparison.html` locally. Check whether the screens still differ in structure and interaction with color removed. The file embeds each input, so keep it private when the prototypes contain private data.

<details>
<summary>See the same plant care screen at three sizes</summary>

The brief was “Gawan mo ako ng home screen para sa plant care app.” In this standalone trial, tapping a plant opens its care task. Checking it off updates both the illustration and the list. Notice how the longest instruction wraps on the smallest screen.

![Sibol showing three plant care tasks on compact, medium and wide phone viewports](docs/images/sibol-sizes.png)

</details>

## Update

Run the matching line for each Git-based install. If you used a different directory, substitute its path.

```sh
git -C "$HOME/.agents/skills/mobile-ui-craft" pull --ff-only
git -C "$HOME/.claude/skills/mobile-ui-craft" pull --ff-only
```

## Inside the skill

[Instructions](SKILL.md) · [Design workflow](references/design.md) · [Exploration](references/exploration.md) · [Platform and library choices](references/platforms.md) · [Verification checklist](references/verify.md) · [Design resources](references/sources.md)
