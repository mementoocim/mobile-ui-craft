---
name: mobile-ui-craft
description: Design, prototype, build, redesign or critique Android and iOS screens and flows, including short briefs like “gawan mo ako ng home screen para sa podcast app.” Detect SwiftUI, UIKit, Compose, Android Views, React Native, Expo, Flutter and shared mobile UI. Refine typography, assets and motion and review rendered screens. Autopilot by default. Excludes web-only and backend-only work.
---

# Mobile UI Craft

Use the user's language. Work on the requested screen or flow. A UI audit, discussion, research request or mockup request stays within that scope even in Autopilot. Preserve business logic, app data, permissions, integrations, navigation contracts, brand assets and unrelated edits. Never turn a design request into a release or platform migration.

## Choose the mode before editing

- **Autopilot is the default.** For implementation requests, choose one direction, explain it briefly, implement it and verify it. No design approval checkpoint. Keep explicit limits such as “audit only” or “no dependency changes.”
- **Design Exploration** activates on “explore”, “design exploration”, “show options first”, “tatlong design muna” or equivalent intent to compare alternatives. Use [the concept workflow](references/exploration.md). Show three distinct visual concepts by default, recommend one, then wait for a choice before editing the app. Respect an explicit count. If the user already delegated the choice and implementation, show the alternatives, select one and proceed.
- Follow-ups inherit the prior selection. “B”, “option 2” or “combine A with C” after an implementation request authorizes that direction within the original scope. If the original request was mockups only, keep working on mockups. A fresh request defaults back to Autopilot.

## Detect the target automatically

For standalone concepts or a new app with no existing code, skip the scan. Use the specified platform or label a platform-neutral mockup. Distinguish supplied functionality from proposed ideas. Ask about the target only if required to implement the request.

1. For an existing app, start at the requested screen and its owning app module. Inspect project instructions, current changes and existing UI examples. From the app directory run `python "<skill-directory>/scripts/detect_mobile.py" .` or use `python3`. Resolve the skill directory from the loaded SKILL.md, using an absolute path. Optional `--screen path/to/Screen.kt` is relative to the app directory. The helper reads local files only. If unavailable, use [manual detection](references/platforms.md).
2. Reconcile the helper's evidence with active build targets, dependencies, imports and the route that renders the screen. Folders alone can be wrappers. Confirm the installed versions, min OS and project conventions before selecting APIs. In a monorepo narrow the scan to the app. For shared targets, keep one brand and adapt interactions on each supported OS. When explicitly scoped to one platform, protect the other.
3. Infer product, primary user action and constraints from real UI, strings and design tokens. State your target, evidence and design priority briefly. Ask only when unresolved choices materially affect the work, such as a blank project without a specified platform. Do not infer a phone OS from the development computer.

## Design from a short brief

For new screens, redesigns and concepts, read [design and iteration](references/design.md). Use this process in both modes. Keep small fixes scoped.

- Fill in routine visual choices yourself. Infer one plausible user moment, the content that matters now and what changes after the first tap. Use the user's constraints first. For a standalone request to see a screen, make a viewable mockup with fictional content, even if no platform or palette was specified. Do not request a style questionnaire.
- Inspect the app and supplied references first. Before picking colors or looking at the bundled examples, use [layout selection](references/design.md#choose-a-layout-from-the-task) to choose an arrangement from the task. Consider a structurally different alternative. In Autopilot decide quietly and deliver one result per requested app. In Design Exploration compare alternatives for the same task.
- For a quality benchmark, compare the finished draft to [Papel and Tinig](references/papel-tinig.png) when image viewing is available. Borrow standards for legibility, craft and useful interactions. Their shared pattern of large artwork above rows is a poor default for unrelated jobs.
- For multiple products, check [layout differences](references/verify.md#compare-layouts) at the same viewport. Derive each independently. Inside one product retain its visual language and familiar navigation.

## Build, inspect and refine

- Use synthetic records for previews. Keep real invoices, private information and credentials out of screenshots. Never send project data to design services by default.
- Preserve the app's components and typography where they work. Use the [platform catalog](references/platforms.md) for framework, library, icon, font and motion decisions. See [optional sources](references/sources.md) for precedents. No extra skill or service is required.
- In an existing app, address the main friction in its actual framework. Preserve edits, confirmation steps and recovery. For standalone previews, prefer a self-contained file with the main interaction and realistic state changes. Respect explicit requests for static work. Label simulations.
- For self-contained HTML mockups, use the [size viewer](scripts/preview_sizes.py) described in the verification guide when available. Exercise the layout at actual viewport widths. Scaling down one screenshot hides reflow problems.
- Use the [verification checklist](references/verify.md). Inspect the rendered result at phone size, including a less flattering state. Revise visible issues and recheck. Provide the preview or screenshots when safe. State what you tested, assumptions and gaps. Keep mockup, build, simulator and device evidence separate. If rendering or viewing fails, report visual quality as unverified.
