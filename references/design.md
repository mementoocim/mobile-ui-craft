# Design and iteration

Use the sequence demonstrated in [Bryl Lim’s build](https://www.youtube.com/watch?v=bH-hSIvMOek&t=3085s) as a practical starting point. Adapt individual choices to evidence from the current app.

## Study the reference before styling

Open a supplied screen or screenshot when accessible. For a broad brief, look at two relevant shipped screens when available. Start with neighboring screens in the current app, user examples or the [Mobbin Home gallery](https://mobbin.com/explore/mobile/screens/home). For a specific flow, prefer examples of the same task and state. If access is limited, use available material and say what you could inspect. A page title or a search snippet tells you nothing about spacing.

For each, identify the first thing your eye lands on, the next useful tap, visible content before scrolling and one restraint worth carrying over. Decide which pattern helps this user and what would be distracting. Keep the project's own copy, brand and assets. Do not upload private screens, bypass access controls or bundle third-party captures.

## Choose a layout from the task

Ask what the person must see together and what must remain visible while they act. The same category can need opposite layouts. A commuter selecting a departure needs aligned times. A commuter finding the right exit needs landmarks and orientation. Let the task settle the choice, even when an app category suggests a familiar style.

Before styling a new screen, sketch two possible arrangements in plain blocks. Change how the main content occupies space and where the user acts. Compare how much useful information fits, which context survives the first tap, and whether the main control is reachable. Choose the simpler arrangement that serves the task. Keep this exercise internal in Autopilot.

| If the user needs to… | Consider | Check the first interaction |
| --- | --- | --- |
| Locate or manipulate something in space | A continuous surface with controls at its edges and details on selection | Selecting an object keeps it visible and preserves orientation |
| Compare many values | A shared scale, aligned columns or compact grouped rows with a persistent heading | Changing the period or sorting preserves the basis for comparison |
| Choose by appearance | A contact sheet, full-width sequence or asymmetric spread with consistent crops | Opening and dismissing detail returns to the same position |
| Follow time or sequence | A timeline, calendar or ordered path with a clear current position | The next step keeps preceding and upcoming context when needed |
| Perform one concentrated task | A working area with direct manipulation and a small set of nearby controls | The result or feedback appears where attention already is |
| Read or compose | A continuous document, intentional line length and contextual tools | Selection or the keyboard leaves the relevant text visible |

Mix only where a second need justifies the space. These are possibilities, never a lookup table by industry. A list can be the whole screen. An illustration deserves a large area when inspecting it, recognizing it or acting on it is part of the task. Avoid adding a decorative top panel, summary grid, filter chips, floating action or tab bar by reflex. Keep established platform patterns and explicit brand constraints.

Use real content shapes. Write short, specific labels. Align numbers and units. Choose a deliberate type scale, line lengths, contrast and crop. Check icon weight and optical alignment. Give a repeated collection a consistent rhythm. Save strong boundaries for things that move, act or belong together. Remove a greeting, ornamental gradient, pill, floating button or nested panel if the task works better without it. Keep native conventions where they help.

When imagery matters, use an authorized photo, illustration or a purpose-built asset at its real display size. Plan for missing media. A strong text layout or a useful control can carry the identity by itself. Preserve plain settings, error and utility screens where clarity matters most.

## How to judge craft across products

After choosing the structure, view [Papel B beside Tinig](papel-tinig.png) at phone size when a visual comparison helps. These are original prototypes with synthetic content. Use them to calibrate detail and legibility. Their aesthetics are specific to their jobs.

- **Papel B** makes the work visible. The three slips, pending count and peso total describe the same queue. Tapping the folder opens those items. Once cleared, the stack should disappear and saved receipts should move up. [Other Papel directions](papel.png) put reporting or capture first.
- **Tinig** makes an episode recognizable through a scene from its title. The waveform shows a listening position and lets the listener seek. Cover art, duration and active status should change together when another episode starts. The illustration can disappear and the player must still make sense.
- **Transfer the reasoning.** In a quiet reading app the distinguishing detail might be a typeset excerpt that resumes at the saved paragraph. In a live score it could be how four changing numbers stay aligned. Avoid importing either example's folder, sunset, accent color or navigation by habit.

## Turn a one-line request into a usable screen

Choose a representative record that could actually occur. Compose with it at final size before polishing. For a returning user, prioritize the unfinished task. For a first visit, show a useful starting point.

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
