---
name: mobile-ui-craft
description: Use when designing, prototyping, building, redesigning, refining or critiquing a mobile app screen or flow for Android, iOS or a shared framework, including one-line briefs such as “make a home screen for a podcast app” or “gawan mo ako ng home screen”. Covers SwiftUI, UIKit, Jetpack Compose, Android Views, React Native, Expo, Flutter, Kotlin Multiplatform, Ionic, Capacitor, NativeScript, .NET MAUI and HTML phone mockups. Not for web-only pages or backend-only work.
---

# Mobile UI Craft

The screen's structure comes from what one person needs to do in one moment. Its identity comes from the product's own material. Neither comes from the app category.

Use the user's language. Work on the requested screen or flow. A UI audit, discussion, research request or mockup request stays within that scope even in Autopilot. Preserve business logic, app data, permissions, integrations, navigation contracts, brand assets and unrelated edits. Never turn a design request into a release or platform migration.

## Choose the mode before editing

- **Autopilot is the default.** For implementation requests, choose one direction, explain it briefly, implement it and verify it. No design approval checkpoint. Keep explicit limits such as “audit only” or “no dependency changes.”
- **Design Exploration** activates on “explore”, “design exploration”, “show options first”, “tatlong design muna” or equivalent intent to compare alternatives. Follow [the concept workflow](references/exploration.md). Show three structurally different concepts by default, recommend one, then wait for a choice before editing the app. Respect an explicit count. If the user already delegated the choice and implementation, show the alternatives, select one and proceed.
- Follow-ups inherit the prior selection. “B”, “option 2” or “combine A with C” after an implementation request authorizes that direction within the original scope. If the original request was mockups only, keep working on mockups. A fresh request defaults back to Autopilot.

## 1. Find the target

**No app code.** Skip detection. Make a viewable, self-contained HTML mockup with fictional content, even when no platform or palette was given. Use the named platform or stay platform-neutral. Do not send a style questionnaire. Never infer a phone OS from the development computer.

**Existing app.** Start at the requested screen and its owning module.

1. Read project instructions, current changes and neighboring screens. From the app directory run the read-only detector, or use [manual detection](references/platforms.md#detect-by-hand) without Python. `<skill>` is the directory that contains this SKILL.md, as an absolute path. Use `python` where `python3` is missing.

   ```sh
   python3 "<skill>/scripts/detect_mobile.py" . --screen path/to/Screen.kt
   ```

2. Reconcile its evidence with build targets, imports and the route that renders the screen. Folders alone can be wrappers. Confirm installed versions and minimum OS before selecting APIs. In a monorepo narrow the scan to the app.
3. Build in the app's own framework and components. Never deliver an HTML mockup when the user asked to change the app. For shared code keep one brand and adapt interactions on each OS. When scoped to one platform, protect the other.

State the target, the evidence and the design priority in a sentence or two. Ask only when an unresolved choice materially changes the work, such as code for a blank project without a platform.

## 2. Settle the structure before the style

Read [design](references/design.md) for new screens, redesigns and concepts. Keep small fixes scoped. Then settle the layout note before any markup or styling. It needs no approval.

**A mockup file starts with it**, right after the doctype. Follow-up requests and other agents read it there.

```html
<!doctype html>
<!-- Layout note
Moment: who is holding the phone, what just happened, what they need next
Together: the information that must be visible at the same time
Shape: the arrangement chosen, the structurally different one rejected, and why
Pressure: what shrinks, wraps or scrolls away first, and what never leaves
-->
```

**In an existing app**, put the same four lines in your reply and keep them out of the source. The Shape line can name the existing pattern you kept.

## 3. Build it

- Use synthetic records. Keep real documents, private information and credentials out of screenshots. Never send project data to design services by default.
- Use the [platform guide](references/platforms.md) for framework, adaptive layout, icon, type and motion decisions. [Optional sources](references/sources.md) list outside precedents. No extra skill or service is required.
- Make the main interaction work with realistic state changes. Respect explicit requests for static work. Label simulations.

## 4. Look at it under pressure

A good first screen at one size proves little. For an HTML mockup, run these from a scratch directory, **open every PNG**, and read the audit. The tool needs only Python and an installed Chrome, Chromium or Edge.

```sh
python3 "<skill>/scripts/preview_sizes.py" home.html r1.html --capture r1.png --audit
python3 "<skill>/scripts/preview_sizes.py" home.html r2.html --text-scale 1.5 --capture r2.png --audit
python3 "<skill>/scripts/preview_sizes.py" home.html r3.html --tap "#primary-action" --capture r3.png --audit
```

They show three phone sizes, larger system text, and the state after the main tap. Add `--dark` when the design has a dark theme and `--force` to replace earlier renders. If a sandbox blocks the browser, request approval to run it or use the browser tool you have.

For native and shared apps, use the project's previews, screenshot tests, simulator or emulator to look at the same three conditions.

Then work through [the review](references/verify.md). Fix problems at their source and look again. An audit with nothing flagged is not a design verdict, so judge the picture too.

## 5. Hand off

Provide the preview or screenshots when safe. Say what changed, the key decision, what you tested and what remains untested. Keep mockup, build, simulator and device evidence separate. If rendering or viewing failed, report visual quality as unverified.
