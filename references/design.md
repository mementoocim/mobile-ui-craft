# Design decisions

[Moment](#start-from-one-moment) · [Layout](#choose-a-layout-from-the-task) · [Pressure](#plan-how-it-yields) · [Identity](#give-it-an-identity) · [Generic tells](#replace-the-generic-tells) · [States](#connect-the-states) · [Existing screens](#refine-an-existing-screen) · [Contexts](#priorities-by-context)

## Start from one moment

Fill in routine choices yourself. Pick one plausible user and one moment: a commuter with one free hand, a cook with wet fingers, a clerk clearing the last four items before closing. Decide what they already know, what they need now, and what changes after the first tap. For a returning user prioritize unfinished work. For a first visit show a useful starting point.

Use the user's constraints first, then the current app's screens, then any supplied reference. When you can open a reference, note the first thing your eye lands on, the next useful tap, what is visible before scrolling, and one restraint worth carrying over. A page title or search snippet tells you nothing about spacing. Do not upload private screens or copy another product's screen.

Compose with a real record at final size: actual lengths, units, dates and an awkward case.

## Choose a layout from the task

Ask what the person must see together and what must stay visible while they act. The same category can need opposite layouts. A commuter choosing a departure needs aligned times. A commuter finding the right exit needs landmarks and orientation.

First name the layout most apps in this category open with. Then sketch one that gives the space to something else. Compare how much useful information fits, which context survives the first tap, and whether the main control is reachable. Keep the category's usual layout when the task supports it. “Apps like this look that way” is not support.

| If the user needs to… | Consider | Check the first interaction |
| --- | --- | --- |
| Locate or manipulate something in space | A continuous surface with controls at its edges and details on selection | Selecting an object keeps it visible and preserves orientation |
| Compare many values | A shared scale, aligned columns or compact grouped rows with a persistent heading | Changing the period or sorting preserves the basis for comparison |
| Choose by appearance | A contact sheet, full-width sequence or asymmetric spread with consistent crops | Opening and dismissing detail returns to the same position |
| Follow time or sequence | A timeline, calendar or ordered path with a clear current position | The next step keeps preceding and upcoming context |
| Perform one concentrated task | A working area with direct manipulation and a few nearby controls | Feedback appears where attention already is |
| Read or compose | A continuous document, intentional line length and contextual tools | Selection or the keyboard leaves the relevant text visible |
| Clear a queue | One item with its evidence and decision, or dense rows with inline actions | The next item arrives without losing the count or an undo |
| Monitor something live | One changing value with its normal range, exceptions before everything normal | An update never moves the thing being read or tapped |
| Find a known item | The search field, recent items and an index as the screen itself | Results keep the query and scroll position after going back |

These are starting points, never a lookup by industry. Mix two only where a second need justifies the space. A list can be the whole screen. An illustration deserves a large area when inspecting it, recognizing it or acting on it is part of the task. A tab bar belongs when the product has three to five real destinations that people switch between.

## Plan how it yields

Decide this before writing layout code. Most attractive mockups fail here, at 320 px wide or with larger text.

1. **Rank the content.** Decoration and illustration shrink first. Secondary details wrap below or move behind a tap. The current item, its critical values and the main action stay.
2. **Let text set the height.** Use minimum heights and padding so rows grow. Stack side-by-side pairs, such as a title with a time or two buttons, once they stop fitting.
3. **Wrap between words.** Give names the full row before allowing a break. A medicine, person or address split inside a word can be misread. Reserve break-anywhere rules for URLs and codes.
4. **Keep pinned areas small.** Headers, docks and tab bars together should leave most of a small screen for content. A tall dock needs a compact form on short screens and with large text. Tab labels stay on one line.
5. **Keep the main action reachable** in all of these states. If larger text pushes it under a bar, pin it or shorten what sits above it.
6. **Use extra width.** On a tablet, foldable or landscape phone, add a second pane, more columns or a side rail. Limit line length. Stretched phone rows waste the space.

## Give it an identity

Look for material the product already owns: its objects, documents, units, notation, tools, places and words. One idea from that world, used where it helps the task, does more than a palette. It can be a control, a data display, a way of ordering things or a typographic voice. Test it by asking whether it would make sense in an unrelated app. If it would, it is decoration.

- **Type.** Use the brand or system styles first. Choose a small scale with clear jobs, and set body text at a comfortable reading size. Align numbers with tabular figures. Pick a different typeface only when it suits the subject and covers every glyph the language and currency need. [Choosing a typeface](fonts.md) has candidates by voice and the checks to run.
- **Color.** Define roles for surface, text, accent, success, warning and destructive in both themes. Use the accent for the current thing or the next action. Take it from the subject or brand.
- **Images.** Use an authorized photo, illustration or purpose-built asset at its real display size. Check small thumbnails separately. Plan for missing media. The screen must still make sense without it.
- **Icons.** Use one family with matching weight and baseline. Pair unfamiliar icons with a label.
- **Grouping.** Try alignment and space first, then a divider, then a container. Save containers for things that move, open or belong together.

## Replace the generic tells

These appear when a decision was skipped. If you find one, replace it with the answer to its question. Keep it when the user or brand asked for it, or when the answer truly calls for it.

| Tell | Ask | Usually better |
| --- | --- | --- |
| Greeting and avatar at the top | What did they open the app to see? | That thing, or the place and time it concerns |
| Large rounded panel with a gradient or a big number | Do they act on this number? | The item behind the number with its next action |
| Row of small stat tiles | Which one changes a decision today? | That one, in context, with its comparison |
| Same rounded card around every item | What do the boxes separate? | Rows on a shared alignment, one container for the active item |
| Filter pills nobody asked for | How many items are there? | Nothing, or sorting that already fits the task |
| Streaks, rings and badges | Did the product promise motivation? | Progress toward the real goal |
| Emoji or sparkles as artwork | What does this object look like? | A drawn or photographed subject, or plain text |
| Icon in a tinted circle on each row | Does it help recognition? | The real thumbnail, a value, or no icon |
| Horizontal week strip | Do they move between days here? | The current day, with other days one tap away |
| Purple, neon on black, or cream with a serif by default | Where in the subject is this color or face? | A color and typeface you can trace to it |
| Tiny uppercase labels above headings | What does the label add? | One clear heading |
| Filler names, round numbers, vague labels | What would a real record say? | Specific, uneven, plausible data |

A plain settings, error or utility screen can be entirely conventional. Clarity is the craft there.

## Connect the states

Drive the main interaction from one source of state so titles, totals, thumbnails, selection and accessibility labels change together. Show what changed, what stayed fixed, and how to go back. Offer undo for quick actions. Keep required approval, save and destructive confirmations. Motion can show where something went or confirm a change. Respect reduced motion.

Design the state after success and the empty state with the same care as the first view. Then substitute an awkward record: a long name, a missing image, zero, a late or failed item. The layout and next action should still hold. Do not invent a feature or data source to justify a composition.

## Refine an existing screen

Name one observable improvement, such as correcting a value in one tap while every other field keeps its edit. Inspect the current hierarchy with realistic data and reuse the app's type, spacing, color and components. Then make focused passes.

- Remove repeated shells, redundant menus, oversized headers and low-information chips. Keep meaningful grouping and labels.
- Put the main action where the hand and attention already are. Keep the keyboard and camera clear.
- Keep the original input visible while work runs. Show progress beside the affected content, with failure, cancel and retry. Never fake progress.
- Let people edit in place when permitted. Never overwrite an edited value when a late result arrives.
- In onboarding, help people finish their first real task. Offer a path past optional steps.

## Priorities by context

| Context | Optimize | Check |
| --- | --- | --- |
| Money, records, analytics | Scannable totals, column alignment, units and clear errors | Decimals, negatives, status in words, long names |
| Health and safety | Exact names, doses and times, visible history, easy correction | Nothing truncated or split, missed and late items, accidental taps |
| Camera or scanning | Unobstructed capture, immediate feedback, recoverable review | Permission denied, retake, offline, uncertain fields |
| Shopping and browsing | Honest images, price and condition together, keeping one's place | Sold out, missing photo, long titles, back navigation |
| Maps and logistics | Orientation, current status, the next step | No signal, denied location, glare, one-handed use |
| Messaging and social | The content, fast reply, clear audience | Long messages, right-to-left text, blocked or deleted items |
| Media and reading | The work itself, resume point, reachable controls | Interruption, missing artwork, large text |
| Productivity | Fast entry, reversible actions, useful empty state | Keyboard, duplicate submit, saved draft |
