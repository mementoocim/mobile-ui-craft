---
name: mobile-ui-craft
description: Use when designing, prototyping, building, redesigning, refining, auditing or scoring a mobile app screen or flow, or making an app's brand identity, design system, design tokens or UI kit, for Android, iOS or a shared framework, including one-line briefs such as “make a home screen for a podcast app” or “gawan mo ako ng home screen”. Covers Flutter, SwiftUI, UIKit, Jetpack Compose, Android Views, Kotlin Multiplatform, React Native, Expo, Ionic, Capacitor, NativeScript, .NET MAUI and HTML phone mockups. Not for web-only pages or backend-only work.
---

# Mobile UI Craft

The screen's structure comes from what one person needs to do in one moment. Its identity comes from the product's own material. Neither comes from the app category.

Use the user's language. Work on the requested screen or flow. An audit, discussion, research or mockup request stays within that scope even in Autopilot. Preserve business logic, app data, permissions, integrations, navigation contracts, brand assets and unrelated edits. Never turn a design request into a release or platform migration.

## Choose what to deliver and who decides

**What to deliver.** Take the mode the request names, in any language. Without one it is screen work and follows the steps below.

| Mode | Asked for with | Delivers | Guide |
| --- | --- | --- | --- |
| **Premium Design** | "premium", "world-class", "pang-App Store ang ganda" | The screens, their tokens, the real apps behind them, a fresh reviewer's scorecard | [premium](references/premium.md) on top of [the look](references/look.md) |
| **UI Kit Builder** | "UI kit", "component library", "gawan mo ng components" | The parts, a sheet with every state, `COMPONENTS.md` | [UI kit](references/ui-kit.md) |
| **Design System** | "design system", "tokens", "theme", "style guide" | One source of values, the theme file, `DESIGN.md` | [design system](references/design-system.md), and [identity](references/identity.md) without a brand |
| **Redesign** | "redesign", "i-redesign mo", "pagandahin mo itong app" | The app's own screen changed, before and after side by side, both scored | [redesign](references/redesign.md) |
| **Design Audit** | "audit", "critique", "ano ang mali dito", "i-score mo" | A scorecard, findings ranked by harm, what to keep. No edits | [scoring](references/scoring.md) |

One mode leads. It may use the steps of another, and hands over only its own results.

**Who decides.**

- **Autopilot is the default.** For implementation requests, choose one direction, explain it briefly, implement it and verify it. No design approval checkpoint. Keep limits such as "audit only" or "no dependency changes".
- **Design Exploration** activates on "explore", "design exploration", "show options first", "tatlong design muna" or a similar wish to compare. Follow [the concept workflow](references/exploration.md). Show three structurally different concepts by default, recommend one, then wait for a choice before editing the app. Respect an explicit count. If the user already left the choice and the build to you, show the alternatives, pick one and proceed.
- Follow-ups inherit the prior selection. "B", "option 2" or "combine A with C" after an implementation request authorizes that direction within the original scope. If it was mockups only, keep working on mockups. A fresh request defaults back to Autopilot.

**What wins when two rules disagree.** Working functions, exact data, readable text and touch size are never traded for looks. Then, in this order: what the user asked for, the app's own brand, documents, theme and components, the platform's conventions, the layout note, the look guide, and last anything from outside. If another design skill is installed too, this one leads and the other supplies ideas.

## 1. Find the target

**No app code.** Skip detection. Make a self-contained HTML mockup with fictional content, even when no platform or palette was given. Use the named platform or stay platform-neutral. Do not send a style questionnaire. Never infer a phone OS from the development computer.

**Existing app.** Start at the requested screen and its owning module.

1. Read project instructions, current changes and neighboring screens. From the app directory run the read-only detector, or use [manual detection](references/platforms.md#detect-by-hand) without Python. `<skill>` is the directory that contains this SKILL.md, as an absolute path. Use `python` where `python3` is missing.

   ```sh
   python3 "<skill>/scripts/detect_mobile.py" . --screen path/to/Screen.kt
   ```

2. Reconcile its evidence with build targets, imports and the route that renders the screen. Folders alone can be wrappers. Confirm installed versions and minimum OS before selecting APIs. In a monorepo narrow the scan to the app.
3. Build in the app's own framework and components. Never hand over an HTML mockup when the user asked to change the app. For shared code keep one brand and adapt interactions on each OS. When scoped to one platform, protect the other.

Briefly state the target, the evidence and the design priority. Ask only when an open choice changes the work itself, such as code for a blank project without a platform.

## 2. Settle the structure before the style

For a new app, a new flow, Premium Design or a Redesign, first open [three to five real screens](references/research.md) for the same job. A fix, or one more screen in an existing app, takes its pattern from the screens around it.

Read [design](references/design.md) for new screens, redesigns and concepts. Keep small fixes scoped. Settle the layout note before any markup or styling. It needs no approval.

**A mockup file starts with it**, right after the doctype. Later requests read it there.

```html
<!doctype html>
<!-- Layout note
Moment: who is holding the phone, what just happened, what they need next
Together: the facts that must be visible at the same time, the next step, and the way out of it, such as call, change or undo
Shape: the arrangement chosen, the structurally different one rejected, and why
Pressure: what shrinks, wraps or scrolls away first, and the facts and actions that never leave
-->
```

**In an existing app**, put the same four lines in your reply and keep them out of the source. The Shape line can name the existing pattern you kept.

## 3. Settle the look before the build

Read [the look](references/look.md) for new screens, redesigns and concepts. A small fix keeps the app's own look and skips this step and step 6.

1. **No look yet?** Find two in the life of the product. Set a few parts of the screen in each, in two small files, and choose by looking at them at twice the size.

   ```sh
   python3 "<skill>/scripts/close_up.py" strip.png a.html b.html --size 390x420
   ```

2. **Write the look note**, the seven lines from the guide, right below the layout note. An app that has its own type, colors and parts keeps them, and the note says how this screen uses them.

## 4. Build it

- In a mockup, draw the phone's own clock row and gesture bar in the screen's colors, about 6 and 4 percent of its height. Keep content clear of both.
- Use synthetic records. Keep real documents, private information and credentials out of screenshots. Never send project data to design services by default.
- Use the [platform guide](references/platforms.md) for framework, adaptive layout, icon, type and motion decisions. Add a package only for a gap you can name, after [the library check](references/research.md#add-a-free-library). No extra skill or service is required.
- Make the main interaction work with realistic state changes. Respect explicit requests for static work. Label simulations.

## 5. Look at it under pressure

For an HTML mockup, run these from a scratch directory, **open every PNG**, and read the audit. They need Python and an installed Chrome, Chromium or Edge.

```sh
python3 "<skill>/scripts/preview_sizes.py" home.html r1.html --capture r1.png --audit
python3 "<skill>/scripts/preview_sizes.py" home.html r2.html --text-scale 1.5 --capture r2.png --audit
python3 "<skill>/scripts/preview_sizes.py" home.html r3.html --tap "#primary-action" --capture r3.png --audit
python3 "<skill>/scripts/first_screen.py" home.html
```

They show three phone sizes, larger text and the state after the main tap, then list what a small phone or larger text loses, the height pinned parts take, lines a bar cuts, and controls that look like plain text. Bring back every fact and action your notes keep there, shorten pinned parts to the printed limit, move cut lines clear of the bar, and give those controls an edge, a surface, an underline or an arrow. Add `--dark` for a dark theme and `--force` to replace earlier renders. If a sandbox blocks the browser, ask to run it or use the browser tool you have.

For an app with a web build, [`capture_app.py`](references/redesign.md#photograph-it-before-the-first-edit) takes the same pictures. Otherwise use the project's previews, screenshot tests, simulator or emulator.

Then work through [the review](references/verify.md). Fix problems at their source and look again. An audit with nothing flagged is not a verdict, so judge the picture too.

## 6. Finish it

For new screens, redesigns and concepts, make the [finish pass](references/look.md#finish). These show the screen as held, blurred and at twice the size, and count the sizes, tones and corners in use. Compare both with the look note, fix the three places that look cheapest, and go round once more.

```sh
python3 "<skill>/scripts/close_up.py" finish.png home.html
python3 "<skill>/scripts/style_census.py" home.html
```

## 7. Hand off

Provide the preview or screenshots when safe. Say what changed, the key decision, the real screens you looked at with their links, what you tested and what remains untested. Keep mockup, build, simulator and device evidence separate. If rendering or viewing failed, report visual quality as unverified.
