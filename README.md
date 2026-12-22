# Mobile UI Craft

Give **Codex** or **Claude Code** a mobile screen and a goal. Mobile UI Craft identifies the framework, works with your existing components, and checks the result against the task a user needs to complete.

| Mode | What happens |
| --- | --- |
| **Autopilot** · default | For implementation requests, the agent picks a direction, edits the screen, and verifies what it can. An audit stays read-only. |
| **Design Exploration** | Ask for options first. The agent compares three visual concepts by default, explains the tradeoffs, and waits for your choice before editing the app. |

![Three iOS invoice review mockups emphasizing the amount, the original invoice, or the merchant](docs/images/invoice-concepts.png)

*Design Exploration with synthetic data. These are iOS mockups. For a quick total check, choose A. For comparison with the source document, choose B. For identifying the supplier first, choose C.*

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

## Update

Run the matching line for each Git-based install. If you used a different directory, substitute its path.

```sh
git -C "$HOME/.agents/skills/mobile-ui-craft" pull --ff-only
git -C "$HOME/.claude/skills/mobile-ui-craft" pull --ff-only
```

## Inside the skill

[Instructions](SKILL.md) · [Design workflow](references/design.md) · [Exploration](references/exploration.md) · [Platform and library choices](references/platforms.md) · [Verification checklist](references/verify.md) · [Design resources](references/sources.md)
