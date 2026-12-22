# Design and iteration

Use the sequence demonstrated in [Bryl Lim’s build](https://www.youtube.com/watch?v=bH-hSIvMOek&t=3085s) as a practical starting point. Adapt individual choices to evidence from the current app.

## Study the reference before styling

Open a supplied screen or screenshot when accessible. For a broad brief, look at two relevant shipped screens when available. Start with neighboring screens in the current app, user examples or the [Mobbin Home gallery](https://mobbin.com/explore/mobile/screens/home). For a specific flow, prefer examples of the same task and state. If access is limited, use available material and say what you could inspect. A page title or a search snippet tells you nothing about spacing.

For each, identify the first thing your eye lands on, the next useful tap, visible content before scrolling and one restraint worth carrying over. Decide which pattern helps this user and what would be distracting. Keep the project's own copy, brand and assets. Do not upload private screens, bypass access controls or bundle third-party captures.

## Compose around one real moment

Start with a specific situation. A commuter checking a live departure needs a platform and time. A rider planning tomorrow needs a route and date. Sketch both possible reading orders when the brief is broad, then choose by the user's immediate need. Keep existing routes intact.

| Product moment | Give space to | Remove or defer when redundant |
| --- | --- | --- |
| Returning to a podcast | Episode art, remaining time and a working resume control | Welcome banner and listening statistics |
| Finding a departure | Aligned times, platform changes and a readable line identifier | Map backdrop that hides the next departure |
| Correcting a receipt | Source crop beside the uncertain field, with a reachable correction | Decorative summary tiles above the error |
| Reading a saved article | Title, byline, text measure and a quiet place to resume | Oversized cover that forces the first sentence below the fold |

Use real content shapes. Write short, specific labels. Align numbers and units. Choose a deliberate type scale, line lengths, contrast and crop. Check icon weight and optical alignment. Give a repeated collection a consistent rhythm. Save strong boundaries for things that move, act or belong together. Remove a greeting, ornamental gradient, pill, floating button or nested panel if the task works better without it. Keep native conventions where they help.

When imagery matters, use an authorized photo, illustration or a purpose-built asset at its real display size. Plan for missing media. A strong text layout or a useful control can carry the identity by itself. Preserve plain settings, error and utility screens where clarity matters most.

## How to judge craft across products

View [Papel B beside Tinig](papel-tinig.png) at phone size when a visual example helps. These are original prototypes with synthetic content. Use them to calibrate detail and legibility. Their aesthetics are specific to their jobs.

- **Papel B** makes the work visible. The three slips, pending count and peso total describe the same queue. Tapping the folder opens those items. Once cleared, the stack should disappear and saved receipts should move up. [Other Papel directions](papel.png) put reporting or capture first.
- **Tinig** makes an episode recognizable through a scene from its title. The waveform shows a listening position and lets the listener seek. Cover art, duration and active status should change together when another episode starts. The illustration can disappear and the player must still make sense.
- **Transfer the reasoning.** In a quiet reading app the distinguishing detail might be a typeset excerpt that resumes at the saved paragraph. In a live score it could be how four changing numbers stay aligned. Avoid importing either example's folder, sunset, accent color or navigation by habit.

## Turn a one-line request into a usable screen

Choose a representative record that could actually occur. Compose with it at final size before polishing. For a returning user, prioritize the unfinished task. For a first visit, show a useful starting point. In a comparison, put alternatives on a common axis. For exploration, let the material itself take up space. Test another reading order by changing what appears before the first scroll.

Make the strongest visual element earn its space. If a picture is essential, choose or create a subject specific to the content and plan its crop. Check tiny thumbnails independently from the large cover. For text-heavy work, try alignment, editorial spacing or a distinctive control before adding art. Use a consistent icon family, optical weight and baseline. Avoid emoji substitutes for product artwork.

For the primary interaction, connect the visible data to one source of state. Check what changes, what stays fixed and how to get back. Keep titles, thumbnail, selection, totals and accessibility labels consistent. Motion can reveal where something went or confirm a change. Respect reduced motion. Do not invent a feature or production data source to justify a composition.

Before handoff, substitute a less attractive item. A long name, a missing cover or a zero count should still leave a coherent layout and an obvious next action. If only the hero looks finished, give the rows, back path and secondary state the same care.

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
