# Redesign

[How far](#decide-how-far-to-go) · [Before](#photograph-it-before-the-first-edit) · [What stays](#write-down-what-must-stay) · [Build](#build-in-the-apps-own-framework) · [After](#photograph-it-after-and-compare) · [Blind](#show-the-pair-blind) · [Report](#report)

A redesign delivers the app's own screen, changed. Every function still works, before and after stand side by side at the same size, state and data, and someone who does not know which is new prefers the new one.

## Decide how far to go

| The user says | You may change |
| --- | --- |
| "polish", "clean up", "pagandahin", "linisin" | Type, tone, spacing, states and finish. The parts stay where people learned to find them |
| "redesign", "i-redesign mo", "baguhin ang layout" | The structure too |
| A limit, such as "huwag baguhin ang ginagawa nito" | Everything except what the limit names |

## Photograph it before the first edit

The old screen cannot be photographed once it is gone. Fix the data, the date and the state first, and note them.

- **An app with a web build.** Export it to a folder outside the project and keep that folder. Expo: `npx expo export --platform web --output-dir <scratch>/before`. Ionic and Capacitor: the project's own build command. Is a screen still loading in the picture? Add `--wait` and the seconds it needs.

  ```sh
  python3 "<skill>/scripts/capture_app.py" before /orders before.png --sizes 390x844
  python3 "<skill>/scripts/capture_app.py" before /orders before-large.png --sizes 390x844 --text-scale 1.5
  python3 "<skill>/scripts/capture_app.py" before /orders before-tap.png --sizes 390x844 --tap "[aria-label='Mark packed']"
  ```

  With one size the picture is the screen alone, after the taps, so it can stand in a pair.

- **Native or Flutter.** Use the project's screenshot tests, a simulator or an emulator at one size. Flutter's web build is one canvas, so nothing in it can be tapped or measured from outside.
- **HTML.** Keep a copy of the file.
- **Only a picture from the user.** That is the before. Crop it to the screen.

Then [score it](scoring.md#fill-the-card) as `before.json`, looking at the pictures only.

## Write down what must stay

Read the code, not only the picture. Put this list in your reply and check every item again at the end.

```text
Does: every action and where it starts, such as search, filter, open, mark packed, undo, call
Shows: every fact, with its exact format
States: loading, empty, failed, offline, after success
Rules: validation, confirmation, approval, permission
Links: routes in and out, test ids, analytics names
Brand: logo, colors, type, the words its people already know
```

## Build in the app's own framework

Write the layout note and the look note in the reply, then change the app's own files.

- Values come from the app's theme. A value the new look needs is added there, under a name that fits the others.
- Use the app's components. Change a shared one only when every screen that uses it gets better, and say so.
- Logic, data and names in code stay. When words on the screen change, list each with its old text.
- Run the project's type check, lint and tests.

## Photograph it after and compare

Export the new build to its own folder and repeat the same commands with the same data, size, text and state. Then walk the list of what must stay through both builds with the same steps, and note any difference.

```sh
python3 "<skill>/scripts/before_after.py" compare.html --capture compare.png --pair "Orders" before.png after.png --note "What is in each order can be read without opening it" --pair "Orders, larger text" before-large.png after-large.png
```

The note says what changed for the person. Open the picture. If someone would need the note to see the difference, the change is too small for a redesign, or the pair is too small to show it.

## Show the pair blind

```sh
python3 "<skill>/scripts/before_after.py" blind.html --capture blind.png --blind key.json --pair "Orders" before.png after.png --pair "Orders, larger text" before-large.png after-large.png
```

Give `blind.png` and nothing else to a [fresh reviewer](scoring.md#ask-a-fresh-reviewer). Tell them who holds the phone and what they need to do. Ask where they would tap first on each side, which side they would rather have and why, then a card for both. Open the key only after that.

When they prefer the old one, or a score fell, fix what they named and ask a new reviewer, at most twice. Then report what they said, also when the old one won. Without a second agent, say that nobody compared them blind.

```sh
python3 "<skill>/scripts/scorecard.py" compare before.json after.json
```

## Report

Show `compare.png` first. Then what changed for the person, what the blind reviewer chose and why, both verdicts, the checked list of what stayed, the changed words, and what was not tried.
