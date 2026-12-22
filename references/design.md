# Design and iteration

Use the sequence demonstrated in [Bryl Lim’s build](https://www.youtube.com/watch?v=bH-hSIvMOek&t=3085s) as a practical starting point. Adapt individual choices to evidence from the current app.

## First pass

- Name the user's immediate job and one observable success condition. For example, correcting an extracted total takes one tap to start editing and preserves all other values.
- Inspect the existing visual hierarchy with realistic data. Reuse type, spacing, colors, shapes and surface states. If the product has no system, define a small set of semantic roles and one recognizable visual decision. Build the most important state first.
- Keep the main action where the user needs it. In [Stream's capture flow](https://www.youtube.com/watch?v=bH-hSIvMOek&t=4334s) the input moved from a toolbar action to the tab area. In a scan app that principle might mean a reachable capture action. Keep the camera preview and keyboard clear.

## Refinement passes

- [Remove visual noise](https://www.youtube.com/watch?v=bH-hSIvMOek&t=3802s). Inspect repeated card shells, generic sparkle decorations, redundant menus, gradients, oversized headers and low-information chips. Keep meaningful grouping, navigation labels and existing colors. Use whitespace, alignment and contrast before adding decoration.
- [Establish identity](https://www.youtube.com/watch?v=bH-hSIvMOek&t=4620s). Start with brand assets and a legible type hierarchy. A neutral draft can reveal contrast problems. Define surface, text, accent, success, warning and destructive roles in both themes. Keep primary actions distinct from informational badges.
- [Onboarding](https://www.youtube.com/watch?v=bH-hSIvMOek&t=7083s) should help a new user complete their first task. Prefer optional examples to unnecessary typing. Provide a direct path past nonessential steps and accessible alternatives to gestures. Put branded animation in the app experience rather than blocking startup.
- [Show immediate feedback](https://www.youtube.com/watch?v=bH-hSIvMOek&t=7694s). Keep the original note, photo or input visible. Show work in progress next to the affected content. Provide clear failure, cancellation and retry states where relevant. Avoid fabricated progress. Announce state changes once to screen readers.
- [Reduce steps](https://www.youtube.com/watch?v=bH-hSIvMOek&t=8020s). Let users edit review fields directly when permitted. Keep required approval, save and destructive confirmations. Never overwrite an edited value when async results arrive.
- [Review populated states](https://www.youtube.com/watch?v=bH-hSIvMOek&t=11217s). Use fixtures or previews before adding demo mode. Compare the same state before and after.

## Product-specific priorities

| Context | Optimize | Check |
| --- | --- | --- |
| Accounting, invoices, analytics | Scannable totals, stable column alignment, units and clear errors | Amounts, decimals, negatives, status plus text, long supplier names |
| Camera or OCR | Unobstructed capture, immediate feedback and recoverable review | Permission denied, retake, offline, uncertain fields, rotation |
| Productivity | Fast entry, useful empty state and reversible actions | Keyboard, one-handed reach, duplicate submit, saved draft |
| Consumer onboarding | Fast first success, clear narrative and restrained brand motion | Returning users, skip paths, reduced motion and slow devices |

## Useful refinement requests

Use these as decision prompts during a pass. No need to ask the user to send them.

- “Which visual element attracts attention first? Does it help the primary task?”
- “Remove one redundant step while preserving validation, undo and confirmation.”
- “Try long localized text, a large amount and an error in the same viewport. What clips or becomes unreachable?”
- “Show the same interaction with motion reduced. Is status still understandable?”
