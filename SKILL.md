---
name: mobile-ui-craft
description: Design, build, redesign, critique or polish Android and iOS app screens, flows, onboarding, typography, components and motion. Detect SwiftUI, UIKit, Compose, Android Views, React Native, Expo, Flutter and shared UI. Use for requests like “pagandahin ang UI ng mobile app” or “show three mobile design concepts.” Autopilot by default. Excludes web-only and backend-only work.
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

## Work from the actual experience

For new screens, redesigns and visual concepts, use the [visual review process](references/design.md) in both modes, including Autopilot. Treat “Mobbin quality”, “production polish” and “ayoko ng AI slop” as requests to compare actual screens, make the product recognizable through its content and review the rendered result. Keep small fixes scoped.

1. Look at the supplied references and existing app. Identify what gets attention first, what the person can do next and which detail belongs to this product. Resolve those three decisions before choosing libraries or colors.
2. For open-ended work, consider two different ways to arrange the first viewport. Choose the one that serves the task in Autopilot. Keep the alternatives internal unless the user requests options.
3. Render and **look at** the result at phone size when tools allow. Run the [visual checks](references/verify.md). If it still looks interchangeable, revise the layout or content and inspect it again. Share a safe screenshot or preview when possible. If you cannot see the result, state that visual quality is unverified.

If the user mentions Papel or asks for a quality benchmark, inspect [Papel B, the center screen](references/papel.png) when image viewing is available. Its distinctive element shows real task state and opens the next step. Apply that principle to the current product. Derive the visual treatment from the app's own content and brand.

## Implement and verify

- Identify the most costly friction first. Capture the existing screen if possible. Use synthetic records. Keep real invoices, personal information and credentials out of mockups and screenshots. Never send project data to design services by default.
- Apply [design and iteration guidance](references/design.md) for visual decisions. Start from the project's existing components. For framework, library, icon, font and motion choices use [the platform catalog](references/platforms.md). For design precedents and optional specialist resources use [sources](references/sources.md). No outside skill, service or specific model is required.
- For an implementation request, change the highest-value part first. Inspect the result with representative data. Refine hierarchy, unnecessary steps, interaction states and motion based on visible problems. Preserve entered values, confirmation steps and error recovery.
- Use [the verification checklist](references/verify.md) proportionally. Fix demonstrated issues and recheck. Finish with the result, evidence, remaining limitations and any meaningful assumptions. Distinguish source inspection, mockup review, build results, simulator checks and real device tests. A successful build alone cannot establish visual quality.

