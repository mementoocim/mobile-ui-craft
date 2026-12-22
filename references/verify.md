# Review the experience

Pick checks that match the change. Use the project's existing commands and actual target first. Avoid modifying real data, signing, publishing, adding permanent demo switches or connecting to production to create test conditions.

## Baseline and comparison

1. Trace the task from entry to completion, including validation and back/cancel. Pick a measurable improvement such as reducing taps to fix a value or keeping the submit action visible.
2. Use a synthetic fixture and capture the same data, viewport, theme and text size before and after when possible. Inspect the rendered result, including the keyboard if input changed. A screenshot generated from mock HTML is evidence about that mockup only.
3. Run relevant build, lint and UI tests. Use [Android screenshot tests](https://developer.android.com/training/testing/ui-tests/screenshot), emulator or device for Android. Use [XCTest attachments](https://developer.apple.com/documentation/xctest/adding-attachments-to-tests-activities-and-issues), simulator or device for iOS. Use existing cross-platform tests when applicable. If one runtime is unavailable, complete the other checks and report the gap.
4. Compare primary action visibility, clipping, duplicate controls, alignment, motion and recoverability. Fix the issues found and rerun affected checks. Stop when the request and testable acceptance criteria are met or a named limitation blocks further testing.

## Checks by risk

- **Layout** Small phone, larger screen or split window where supported, rotation, safe areas and light/dark themes. Check long translated labels and large text. Scale content without hiding critical amounts or actions.
- **Interaction** Back, cancel, keyboard focus, scroll, gesture alternatives, duplicate taps and unsaved edits. Never silently change persistence or approval behavior.
- **Accessibility** Aim for [48 dp on Android](https://developer.android.com/develop/ui/compose/accessibility/api-defaults) and [44 pt default controls on iOS](https://developer.apple.com/design/human-interface-guidelines/accessibility). Test contrast, focus order, selected states, VoiceOver or TalkBack names, non-color status cues and reduced motion. Do not rely on haptics alone.
- **Data** Empty, loading, populated, partial, stale, failed request, retry, offline and permission-denied states as relevant. Avoid overlapping skeletons, reflow and fake completion.
- **Accounting and OCR** Confirm a corrected field survives asynchronous results. Preserve precision, totals, tax calculations and original files. Confirm the existing review and approval boundaries remain intact with mocks.
- **Performance** Check list scrolling and transitions. Respect low-end devices and avoid re-rendering entire lists for a local animation.

## Handoff

Say which targets and screens changed, the key usability decision, what was actually verified, and what remains untested. Include meaningful baseline differences if observed. Keep speculative findings separate from reproduced defects.
