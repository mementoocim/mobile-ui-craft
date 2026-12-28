# DESIGN.md

[Shape](#shape) · [Values](#values)

One page at the top of the project is all that the next session, in Claude Code, Codex or another tool, has of this one. Write it for someone who has seen neither the screens nor this conversation. It follows the open [DESIGN.md format](https://github.com/google-labs-code/design.md), so other design tools read it too.

## Shape

Start with `# ` and the app's name, then these headings in this order. Leave out one that has nothing to say.

| Heading | Answers |
| --- | --- |
| Decisions | What the user approved, picked, ruled out and likes. Nothing that you chose yourself |
| Overview | Who uses it, in what moment, the idea behind the look, what it never looks like, and the three traits if there are any |
| Colors | What each role is for, and where the accent may not go |
| Typography | The family and why, which style each kind of text takes, how amounts are set |
| Layout | The places the app has and the bar that leads to them, margins, the gaps and what each one separates, small screens and large text |
| Elevation & Depth | Where the light comes from, what is raised and what is sunk |
| Shapes | The corner of each kind of part |
| Motion & Micro-interaction | What moves, when and why, and what happens with reduced motion |
| Voice & Content Strategy | How buttons, empty states and errors are worded, with real examples |
| Components | One line each, with a link to `COMPONENTS.md` when there is a kit |
| Do's and Don'ts | The five decisions people get wrong |

Write rules that settle a question: "Felt red marks the string in hand. Alerts use `danger` and a word." A decision takes one line, with the date, the reason if the user gave one, the screens to match and the real apps they were held against:

```markdown
## Decisions

- **The strings are the screen, and the one in hand is red.** Approved 14 March 2026. Match `@mockups/tuning.html` and `@mockups/client.html`, compared with [a metronome app](https://example.com)
- **No gauge with a needle.** Ruled out 14 March 2026: "every tuner has one"
```

## Values

- **The app has a theme or a token file.** Name it and leave the values there, so that this page cannot go out of date. From a token file of your own, `python3 "<skill>/scripts/design_tokens.py" document design/tokens.json DESIGN.md` puts them on top. It replaces only its own block and keeps your text.
- **There are only mockups.** Put the values on top of the page yourself, taken from the code of the screens: every color in light and dark, each text style, the corners, gaps and durations, every size in `px`, `rem` or `em`, not as a percentage or a formula. Mockups get lost, and a color that only has a name has to be guessed. Once the app has a theme, take this block out.

```yaml
---
version: alpha
name: Stemvork
colors:
  primary: "{colors.light.accent}"
  light: {ground: "#FFFFFF", ink: "#221E1E", inkSoft: "#6A6260", line: "#E5E0DF", accent: "#C4262E", onAccent: "#FFFFFF"}
  dark: {ground: "#120F0E", ink: "#EBE7E6", inkSoft: "#A69E9C", line: "#352F2E", accent: "#F0655F", onAccent: "#2E0406"}
typography:
  figure: {fontFamily: Besley, fontSize: 88px, fontWeight: 700, lineHeight: 1, letterSpacing: -2px}
  text: {fontFamily: Besley, fontSize: 17px, fontWeight: 400, lineHeight: 1.4}
rounded: {panel: 3px}
spacing: {edge: 20px, row: 12px}
motion:
  settle: {duration: 180ms, timingFunction: ease-out}
---
```
