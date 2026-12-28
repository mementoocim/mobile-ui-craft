# Audit

[Audit a screen](#audit-a-screen) · [Report](#write-the-report) · [Faults](#mend-what-the-check-lists) · [Real app](#check-the-real-app) · [By risk](#checks-by-risk) · [Tool limits](#limits-of-the-tools)

An audit delivers findings ranked by harm, and what to keep. The app's files stay exactly as they were. Pictures and any copy of the app go in a folder outside it.

## Audit a screen

1. **Name the moment.** Who holds the phone, what just happened, what they need next. Every finding is judged against that.
2. **Take the pictures**: as held, on a small phone, with text at 1.5 times, in dark when it has a dark theme, after the main tap, and each state you can reach, such as empty, failed and finished. For HTML pages or an app's exported web build:

   ```sh
   python3 "<skill>/scripts/check.py" dist --route orders --tap "[role=button]" --dark --capture orders.png > faults.txt
   ```

   Otherwise use a simulator, or the screenshots the user sent.
3. **Look before you measure.** Leave `faults.txt`, the code and the maker's notes closed, because first impressions cannot be had twice. Hang the screen between two or three [real apps](research.md) that do this job. As the person holding it: what leads, what do they still have to guess, what could they press by mistake? As the design lead of one of those apps: what looks cheap, and what exactly makes it so?
4. **Then measure and read.** Go through `faults.txt` and the code of the screen. Hold the small and the large-text picture against the usual one: what is gone, and what moved out of sight? Try the main action twice, offline and with an empty list.
5. **Ask someone fresh.** A second agent gets only the pictures, who the person is and what they want to do. What it does not understand is a finding.

## Write the report

1. **The verdict in one sentence**: could this person finish the job, would a company ship it, and what holds it back most.
2. **Findings, worst first.** Harm is what it costs the person: wrong money or a lost record, then a task that fails, then slow or hard to read, then untidy. Each says what happens, where it is (`file:line` in an app), and the fix. Several signs with one cause are one finding.
3. **What to keep**: two or three things that work and must survive the next change.
4. **What was tried and what was not**, with pictures.

These stop a release whatever the rest looks like: the main task cannot be finished. An amount, a name, a dose or the main action is cut, split or covered. Essential text fails contrast. A change lost a function, a record or an approval step.

What you saw or reproduced stands apart from guesses. When the user asks for a score, give one from 0 to 10 for use and one for looks, each with the change that would raise it most. The same eyes give another number tomorrow, so between two designs let someone choose [without knowing which is which](redesign.md#show-the-pair-blind). Fixing starts when the user asks for it.

## Mend what the check lists

| Fault | Usual fix |
| --- | --- |
| `broken-word`, `collision`, `spills-out` | Give the text its own row, stack the pair, or let the container grow |
| `cut-off`, `number` | Use minimum heights. Shorten the label. Amounts, doses, names and errors are never cut |
| `sideways-scroll` | Find the fixed width |
| `covered` | Add bottom padding equal to the pinned bar and safe area |
| `small-target` | Extend the touch area to 44 pt or 48 dp |
| `low-contrast`, `tiny-text` | Change the color role or the size. Look at text over pictures yourself |
| `no-name` | Add a localized accessible name |
| `other-name` | Who steers by voice says the words on the control. Leave the `aria-label` off, or put those words into it |
| `unheard` | Move the control out of the part around it, or take the role or `aria-hidden` off that part |
| `script-error`, `not-loaded` | Fix it. Keep every file a mockup needs beside it |

`NOT CHECKED` is not a pass. Find out why.

## Check the real app

1. Trace the task from entry to completion, including validation, back and cancel. Capture the same data, viewport, theme and text size before and after.
2. Run the project's build, lint and UI tests. Use previews, [Android screenshot tests](https://developer.android.com/training/testing/ui-tests/screenshot), [XCTest attachments](https://developer.apple.com/documentation/xctest/adding-attachments-to-tests-activities-and-issues), Flutter golden tests, or an emulator, simulator or device. A picture of mock HTML is evidence about that mockup only.
3. Check a small phone, a larger text setting and the state after the main action. Then the keyboard, the back gesture and rotation where they matter.
4. If one runtime is unavailable, complete the other checks and report the gap.

Never change real data, sign, publish, add permanent demo switches or connect to production to create a test condition.

## Checks by risk

- **Layout.** Safe areas, rotation, split window, tablet width where supported, light and dark themes, long translated labels, right-to-left when shipped.
- **Interaction.** Back, cancel, keyboard focus, gesture alternatives, duplicate taps and unsaved edits.
- **Accessibility.** [48 dp on Android](https://developer.android.com/develop/ui/compose/accessibility/api-defaults) and [44 pt on iOS](https://developer.apple.com/design/human-interface-guidelines/accessibility). Contrast, focus order, selected states, VoiceOver or TalkBack names, status without color, reduced motion. Never haptics alone.
- **Data.** Empty, loading, partial, stale, failed, retry, offline and permission-denied states as relevant.
- **Money, health and records.** Exact values, units and names in every state. Corrected fields survive late results. Existing review and approval steps stay intact.
- **Performance.** List scrolling and transitions on low-end devices.

## Limits of the tools

They open trusted pages only, and a picture holds a copy of the screen, so keep it private when the screen is. Taps are clicks. Test drags, long presses and typing in the browser. Larger text is an approximation of the phone's setting: every text grows and `body` keeps its size, so a script that fits the page reads the size from a line of text. None of them proves native behavior, screen reader output, or a real keyboard and safe area. Flutter's web build is one canvas, where nothing can be tapped or measured from outside.

They find Chrome, Chromium or Edge by themselves. `MOBILE_UI_CRAFT_BROWSER` names another path.
