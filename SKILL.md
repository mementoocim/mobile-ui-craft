---
name: mobile-ui-craft
description: Use when designing, prototyping, building, redesigning, refining, auditing or scoring a mobile app screen or flow, or making an app's brand identity, design system, design tokens or UI kit, for Android, iOS or a shared framework, including one-line briefs such as “make a home screen for a podcast app” or “gawan mo ako ng home screen”. Covers Flutter, SwiftUI, UIKit, Jetpack Compose, Android Views, Kotlin Multiplatform, React Native, Expo, Ionic, Capacitor, NativeScript, .NET MAUI and HTML phone mockups. Not for web-only pages or backend-only work.
---

# Mobile UI Craft

Make screens a person would want to open again and a company would ship. This skill adds what a model working alone leaves out: real products seen before drawing, more than one answer, the picture judged and not the code, decisions kept.

Nothing here is a style. When two things disagree, this order decides: what the user said, the app's own brand, `DESIGN.md`, theme and components, the platform's conventions, then your judgment. Working functions, exact data and readable text are never traded for looks. If another design skill is installed too, this one leads.

Use the user's language and stay within the request: an audit, a discussion or a mockup changes no app. Preserve business logic, app data, permissions, integrations, navigation contracts, brand assets and unrelated edits. A design request is no release and no platform migration.

`<skill>` is the folder that holds this file, as an absolute path. Use `python` where `python3` is missing. Work files go in a scratch folder, never beside the app or the results.

## What was asked for

**Autopilot is the default.** Choose, build and check, without a questionnaire or an approval step. **Design Exploration** activates on "explore", "show options first" or "tatlong design muna": after step 3 show the picture, recommend one and wait. "B" or "combine A with C" then means build that.

| Asked for with | Follow |
| --- | --- |
| "premium", "world-class", "pang-App Store ang ganda" | **Premium Design**: the steps below |
| "redesign", "i-redesign mo", "pagandahin mo itong app" | **Redesign**: [the app's own screen changed](references/redesign.md), before and after side by side |
| "audit", "critique", "i-score mo", "ano ang mali dito" | **Design Audit**: [faults ranked by harm](references/audit.md), nothing changed |
| "design system", "tokens", "theme" | **Design System**: [one source of values](references/design-system.md) and `DESIGN.md` |
| "UI kit", "component library" | **UI Kit Builder**: [the parts and every state](references/ui-kit.md) |
| A new brand, a logo, an app icon | [Identity](references/identity.md), then its first screen |

**In an existing app** read its instructions, its `DESIGN.md` and the screens around yours first. `python3 "<skill>/scripts/detect_mobile.py" . --screen path/to/Screen.kt` finds the framework, or [look by hand](references/platforms.md#detect-by-hand). Build there with its own components and tokens, and never hand over an HTML mockup when the user asked to change the app. A fix or one more screen starts at step 4 and follows the screens around it.

## 1. Name the product and the moment

In a few lines of your own notes, never on the page: who opens this, what just happened, and what they want to know and do in the next minute, in the order it comes to them. Someone choosing a film weighs several. A nurse giving a dose needs one number and no way to press the wrong thing. What would a person who does this every day miss if it were not there? Then what kind of company this is, how it should feel to use, and what it would never look like.

One screen, one job, done whole. The first view answers their first questions at a glance. The rest waits below, behind a tap or on the next screen, and the way to it is plain. A tool people work in, such as stock, invoices or a ward round, has [a guide of its own](references/work-screens.md). When the arrangement is open, see [layouts by task](references/design.md).

## 2. Look at real apps

Take what the user sent and a connected design library, such as Mobbin. Then search:

```sh
python3 "<skill>/scripts/screens.py" find refs --search "choose seats" --search "seat map cinema" --search "Fandango"
```

Name one step of the task in plain English, once more in other words, and an app known for doing it well. The user's app, company or client never goes into a search. Open the numbered sheets and choose four to six by eye: the step itself, and one or two from another trade whose feeling or craft suits this product. [More on searching](references/research.md).

```sh
python3 "<skill>/scripts/screens.py" pick refs 12 40 57 81 --capture chosen.png
```

Study that sheet. For each, note one thing yours must match in quality: how much or how little is on the screen, what is largest, where picture, color and depth come from, how quiet the bars and buttons are. Learn the level. Never copy a layout, a picture, an icon or a brand.

## 3. Draw three directions

Read [craft](references/craft.md). Then draw three whole first screens at 390×844 with real content, quick and unfinished. Something different carries each one: a picture, type alone, a map or a drawing, the working tool itself. They differ in what leads and how the space is divided, in how a person moves and acts, and in what the product is as a brand. If one sentence could describe two of them, replace one. Let one be the answer you would hesitate to show.

```sh
python3 "<skill>/scripts/screens.py" beside refs 12 40 57 --mine a.html --mine b.html --mine c.html --capture directions.png
```

Look and decide: which does the job soonest, which would this company ship, which would you still know tomorrow with the name covered? Join parts of two only if one idea still leads.

## 4. Build it

In an app, use its framework, with the [platform's own](references/platforms.md) layout, icons and motion. Without one, make self-contained HTML that works when tapped: the main action changes something, and what follows is shown. Copy the phone's clock row and home bar from `<skill>/assets/phone-bars.html`. The content is fictional and as untidy as life: a long name, an odd amount, something late or missing. Private data never goes into a screenshot or to a design service. Screens of one product share their parts, not just their color.

## 5. Look, compare, fix, twice

**First beside the real apps and the draft you chose.**

```sh
python3 "<skill>/scripts/screens.py" beside refs 12 40 --mine a.html --mine home.html --mine detail.html --capture round1.png
```

Building adds what people need and nearly always costs the draft its force. Keep what made you choose it as large and as free as it was, and move what came in since below it, behind a tap or out. Then name the three things that hurt most, the largest first: composition and emphasis, crowding, pictures, type, color, then alignment and detail. Fix them. Look at each screen alone at twice the size.

**Then through fresh eyes.** Give a second agent that picture, made again. Tell it only who the person is and what they want to do, which one is the draft, and that it is the design lead who has to send yours back. Without one, close the code and answer in writing yourself:

1. Half close your eyes. What is loudest on each screen, is it what this person came for, and what would you tap first?
2. What did the draft have that the finished screen lost?
3. What do they do here every day that has no place or takes a search?
4. Which number, mark, word or button do you not understand, or would you be afraid to press?
5. What covers, crowds, cuts or touches something else?
6. Which three things must change before it ships, the worst first?

What it names is a fault, however well you can explain it. Change the thing or take it out. A sentence beside it is no cure, and nothing comes into the first view unless something else leaves it. Then stop, and take back any change that did not make the picture better.

## 6. Check that it holds

```sh
python3 "<skill>/scripts/check.py" home.html detail.html --tap "#primary-action" --capture check.png
```

It shows a small phone, a usual one, larger text, dark if there is one, and what follows the tap. Open the picture. Fix every fault it lists, decide yourself about the rest, and run it again after the last change. No check may redesign the screen, and a clean one says nothing about beauty. For an app's exported web build name its folder and `--route /orders`. Otherwise use previews, screenshot tests, a simulator or a phone. If a sandbox blocks the browser, ask, or use the browser tool you have.

## 7. Hand off

Say what was made, the idea in one sentence, the real apps you learned from with links, what you tested and what is still made up. Keep apart what you saw in a mockup, a build, a simulator and on a phone. If nothing could be rendered, say that the look is unverified. Offer to keep the approved direction in [`DESIGN.md`](references/design-system.md#designmd).
