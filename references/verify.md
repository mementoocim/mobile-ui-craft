# Review the experience

Pick checks that match the change. Use the project's existing commands and actual target first. Avoid modifying real data, signing, publishing, adding permanent demo switches or connecting to production to create test conditions.

## Baseline and comparison

1. Trace the task from entry to completion, including validation and back/cancel. Pick a measurable improvement such as reducing taps to fix a value or keeping the submit action visible.
2. Use a synthetic fixture and capture the same data, viewport, theme and text size before and after when possible. Inspect the rendered result, including the keyboard if input changed. A screenshot generated from mock HTML is evidence about that mockup only.
3. Run relevant build, lint and UI tests. Use [Android screenshot tests](https://developer.android.com/training/testing/ui-tests/screenshot), emulator or device for Android. Use [XCTest attachments](https://developer.apple.com/documentation/xctest/adding-attachments-to-tests-activities-and-issues), simulator or device for iOS. Use existing cross-platform tests when applicable. If one runtime is unavailable, complete the other checks and report the gap.
4. Compare primary action visibility, clipping, duplicate controls, alignment, motion and recoverability. Fix the issues found and rerun affected checks. Stop when the request and testable acceptance criteria are met or a named limitation blocks further testing.

## Visual checks at phone size

Inspect the actual screenshot without the surrounding presentation. Compare the same state against the best relevant reference you could see. Use these checks for visual changes.

1. **First glance.** Can you name the task and next tap before reading the helper copy? If a greeting or illustration dominates, give that space to the user's content.
2. **Hide the logo.** Could the same layout serve three unrelated apps with just new labels? For a generic home screen, rebuild around the actual work, such as the active journey or the next correction. Keep standard controls and familiar layouts for routine forms and settings.
3. **Remove decoration.** Mentally flatten the shadows and remove the accent color. Check reading order, aligned baselines, item grouping and status cues. Fix structure before adding effects.
4. **Stress the layout.** Inspect a compact viewport and a second relevant state such as zero pending items, long text or a missing image. Check what falls under the tab bar, camera frame, keyboard and safe areas. Verify the primary tap leads to the expected state when interactive.
5. **Revise and recheck.** Fix visible failures at their source. Capture the changed state again and compare it at the same scale. Report a concrete observation and remaining gaps. Skip arbitrary quality scores. If rendering is unavailable, report source checks separately and leave visual review open.

## Compare layouts

For a batch of screens or a request for variety, view the actual first screens side by side at equal size. Ignore the illustrations, words, colors and logos. Trace the largest occupied area, the pattern of repeated items, and the location and effect of the primary control. Can a user tell these jobs apart by their structure and interaction?

If unrelated tasks have converged on the same stack of blocks, revisit the weaker fit. Change how the user handles the content, then re-render. Switching gradients, adding a mascot or moving a button a few pixels does little. Keep shared conventions where the jobs truly match. Preserve consistency within a single app.

Apply the same quality checks to every result. Inspect the typography, optical alignment, density, asset quality, reachability and feedback after the main action. A quiet data screen deserves the same care as an illustrated one. When reporting a test, distinguish initial outputs from revisions made after seeing the other results.

For trusted, self-contained mockups, the [size viewer](../scripts/preview_sizes.py) can also show different files together. Use descriptive filenames. It labels each frame with its filename and uses 390 × 844 CSS pixels for all of them. Toggle Grayscale to check whether hierarchy survives the loss of color.

```sh
python "<skill-directory>/scripts/preview_sizes.py" first.html comparison.html --compare second.html third.html
```

## Compare standalone mockups

For a trusted, self-contained HTML preview with inline assets, use the [optional size viewer](../scripts/preview_sizes.py) if Python is available. Run from a scratch directory, resolving the script from the installed skill. Use a new output filename for each pass.

```sh
python "<skill-directory>/scripts/preview_sizes.py" home.html sizes.html
```

Open the result in a browser. Inspect the actual rendered frames at 320 × 640, 390 × 844 and 430 × 932 CSS pixels. Look for clipped controls, surprising crops, collisions, unreadable text and excessive gaps. Scroll to the last item and check that it clears fixed navigation. Try the primary action in one frame and compare it to the untouched state in another. Correct visible failures and render again.

When artwork extends behind a header, inspect the pixels under the logo, status indicators and controls at both extremes. A fixed-height crop can move busy details under the text as the screen gets wider. Adjust the crop, focal point or reserved space, then recheck the neighboring content.

The viewer embeds each input in the output. Keep the file private if any input is private. The sandbox limits network resources and storage. Use the original preview for features that need them. A blank frame needs investigation. Generating the file alone verifies no visual behavior. For native UI, test the real target with its keyboard, dynamic text and safe areas.

## Checks by risk

- **Layout** Small phone, larger screen or split window where supported, rotation, safe areas and light/dark themes. Check long translated labels and large text. Scale content without hiding critical amounts or actions.
- **Interaction** Back, cancel, keyboard focus, scroll, gesture alternatives, duplicate taps and unsaved edits. Never silently change persistence or approval behavior.
- **Accessibility** Aim for [48 dp on Android](https://developer.android.com/develop/ui/compose/accessibility/api-defaults) and [44 pt default controls on iOS](https://developer.apple.com/design/human-interface-guidelines/accessibility). Test contrast, focus order, selected states, VoiceOver or TalkBack names, non-color status cues and reduced motion. Do not rely on haptics alone.
- **Data** Empty, loading, populated, partial, stale, failed request, retry, offline and permission-denied states as relevant. Avoid overlapping skeletons, reflow and fake completion.
- **Accounting and OCR** Confirm a corrected field survives asynchronous results. Preserve precision, totals, tax calculations and original files. Confirm the existing review and approval boundaries remain intact with mocks.
- **Performance** Check list scrolling and transitions. Respect low-end devices and avoid re-rendering entire lists for a local animation.

## Handoff

Say which targets and screens changed, the key usability decision, what was actually verified, and what remains untested. Include meaningful baseline differences if observed. Keep speculative findings separate from reproduced defects.
