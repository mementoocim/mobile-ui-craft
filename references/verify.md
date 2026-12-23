# Review the experience

[Look](#look-at-the-picture) · [Audit](#read-the-audit) · [Several screens](#compare-layouts) · [Real apps](#check-the-real-app) · [By risk](#checks-by-risk) · [Tool limits](#limits-of-the-preview-tool) · [Report](#report)

Pick checks that match the change. Avoid modifying real data, signing, publishing, adding permanent demo switches or connecting to production to create test conditions.

## Look at the picture

Open the actual screenshots at phone size. Answer each question from what you see, not from what the code intends.

1. **First glance.** Can you name the task and the next tap before reading helper copy? If a greeting or illustration dominates, give that space to the content.
2. **Swap test.** Replace the logo and labels in your mind. Would this serve three unrelated apps? If so, return to the [layout note](../SKILL.md#2-settle-the-structure-before-the-style) and the [generic tells](design.md#replace-the-generic-tells). Standard controls and familiar layouts are fine for routine forms and settings.
3. **Undecorated.** Ignore shadows and the accent color. Check reading order, aligned baselines, grouping and status cues. Hold every row, field, choice and button against [the parts](design.md#make-the-parts-work). Fix structure before adding effects.
4. **Smallest screen.** At 320 px wide, is the current item visible and the main action reachable? Do pinned areas leave most of the height for content?
5. **Larger text.** Use `--text-scale`, which enlarges every text as the phone does. A larger root size leaves px sizes as they were. At 1.5×, does any word split, collide or leave its container? Is the main action still on screen or clearly reachable by scrolling? Does the first screen still hold every fact that decides the next step, and every action this moment needs? For an HTML page `first_screen.py` holds it to the words quoted in the layout note and lists what else it lost. In an app, find each quoted word in every picture yourself. Someone with large text gets every fact the others get, so bring that back below or behind a tap that says so.
6. **After the tap.** Did every related value change together? Is there a way back? Does the state after success look designed?
7. **Awkward record.** Try a long name, a missing image, zero or a failure. Scroll to the last item and check that it clears pinned bars.
8. **Finish.** Make the [finish pass](look.md#finish). Is each value shown once, where it is needed? Merge the type sizes and accent uses without a job.
9. **Color.** Run [`color_balance.py`](color.md#check-it) on the page, or on a screenshot of the app. In its gray and its red-green view, can you still tell the main action and every status?

Compare a finished draft with neighboring screens or a reference the user supplied, at the same scale. Look for differences in care: type sizes, optical alignment, crop, density and spacing. Then fix visible failures at their source and capture the same state again.

## Read the audit

`--audit` measures the rendered page. Every line needs a look. Some can be explained, but cut or broken text is a fault at every size. Fix it and run the same command again.

| Finding | Usual fix |
| --- | --- |
| `broken-word`, `collision`, `spills-out` | Give the text its own row, stack the pair, or let the container grow |
| `cut-off`, `truncated` | Use minimum heights. Shorten the label. Never truncate amounts, doses, names or errors |
| `sideways-scroll` | Find the fixed width |
| `covered` | Add bottom padding equal to the pinned bar and safe area |
| `small-target` | Extend the hit area to 44 pt or 48 dp. Seven days across 320 px cannot reach it, which is a reason to reconsider the pattern |
| `low-contrast`, `tiny-text` | Change the color role or size. Text over images is not measured, so inspect it |
| `no-name` | Add a localized accessible name |
| `emoji` | Replace interface art. User-written content can keep it |
| `script-error` | Fix it. A blocked network or storage call means the file is not self-contained |

`NOT CHECKED` means the frame never reported. Investigate it. It is not a pass.

## Compare layouts

For a batch of screens or a request for variety, view the first screens together at equal size, then blurred. Use `--compare` and `--squint` as shown in [exploration](exploration.md#produce-a-fair-comparison). Trace the largest occupied area, the pattern of repeated items, and the location and effect of the main control. Can someone tell the jobs apart by structure and interaction alone?

If unrelated tasks converged on the same stack of blocks, revisit the weaker fit. Change how the person handles the content, then render again. A new gradient or a button moved a few pixels does little. Keep shared conventions where the jobs truly match. Inside one product, consistency matters more than variety.

When reporting a test, distinguish initial outputs from revisions made after seeing the other results.

## Check the real app

1. Trace the task from entry to completion, including validation, back and cancel. Capture the same data, viewport, theme and text size before and after.
2. Run the project's build, lint and UI tests. Use previews, [Android screenshot tests](https://developer.android.com/training/testing/ui-tests/screenshot), [XCTest attachments](https://developer.apple.com/documentation/xctest/adding-attachments-to-tests-activities-and-issues), Flutter golden tests, or an emulator, simulator or device. A screenshot from mock HTML is evidence about that mockup only.
3. Check a small phone, a larger text setting and the state after the main action. Then use the keyboard, back gesture and rotation where they matter.
4. If one runtime is unavailable, complete the other checks and report the gap. Stop when the testable acceptance criteria are met or a named limitation blocks more testing.

## Checks by risk

- **Layout.** Safe areas, rotation, split window, tablet width where supported, light and dark themes, long translated labels, right-to-left when shipped.
- **Interaction.** Back, cancel, keyboard focus, gesture alternatives, duplicate taps and unsaved edits. Never silently change persistence or approval behavior.
- **Accessibility.** [48 dp on Android](https://developer.android.com/develop/ui/compose/accessibility/api-defaults) and [44 pt on iOS](https://developer.apple.com/design/human-interface-guidelines/accessibility). Contrast, focus order, selected states, VoiceOver or TalkBack names, status without color, reduced motion. Do not rely on haptics alone.
- **Data.** Empty, loading, partial, stale, failed, retry, offline and permission-denied states as relevant.
- **Money, health and records.** Exact values, units and names in every state. Corrected fields survive late results. Existing review and approval boundaries stay intact.
- **Performance.** List scrolling and transitions on low-end devices. Avoid re-rendering a whole list for a local animation.

## Limits of the preview tool

Run `preview_sizes.py --help` for every option, including `--sizes 844x390,820x1180` for landscape and tablet. Use it only with trusted, self-contained HTML. It embeds each input in the output, so keep the page private when an input is private. Its sandbox blocks network access and storage. Tapping sends a click, so test drags, long presses and typing in the browser. Text scaling approximates system settings. It sets the size of every element and leaves `body` alone, so a script that fits the page reads the size from a line of text. A script that measures the page while it loads finds a width of 0, so let it measure again on `resize`. It cannot prove native behavior, screen reader output or real keyboard and safe area handling.

It finds Chrome, Chromium or Edge by itself. Set `MOBILE_UI_CRAFT_BROWSER` to use another path. Without a browser it still writes the page for someone to open.

When artwork extends behind a header, inspect the pixels under the title and controls at both width extremes. A fixed-height crop can move busy detail under text as the screen widens.

## Report

Say which targets and screens changed, the key decision, what was verified and what was not. Name concrete observations. Score only in Premium Design, Redesign, Design Audit or on request, with [the scorecard](scoring.md), and keep measurements apart from judgment. Keep speculative findings separate from reproduced defects.
