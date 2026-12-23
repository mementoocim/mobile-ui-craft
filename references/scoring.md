# Audit and score

[Audit](#audit-a-screen) · [Card](#fill-the-card) · [Criteria](#the-twelve-criteria) · [Verdict](#blockers-and-verdict) · [Report](#write-the-report) · [Fresh reviewer](#ask-a-fresh-reviewer)

An audit delivers three things: a scorecard, the findings ranked by harm, and what to keep. The app's files stay exactly as they were. Pictures, the card and any copy of the app go in a folder outside it.

## Audit a screen

1. **Name the moment.** Who holds the phone, what just happened, what they need next. Every finding is judged against that.
2. **Take the pictures**: the screen as held, on a small phone, with text at 1.5 times, in dark when it has a dark theme, after the main tap, and each state you can reach, such as empty, failed and finished. For HTML use the commands of [step 5](../SKILL.md#5-look-at-it-under-pressure). For an app with a web build, export it and photograph the route:

   ```sh
   python3 "<skill>/scripts/capture_app.py" dist /orders orders.png --audit
   python3 "<skill>/scripts/capture_app.py" dist /orders orders-large.png --text-scale 1.5 --audit
   python3 "<skill>/scripts/capture_app.py" dist /orders orders-tap.png --tap "[role=button]" --audit
   ```

   Otherwise use a simulator, or the screenshots the user sent.
3. **Look and score** before you open the audit, the code or the maker's notes. First impressions cannot be had twice.
4. **Then measure and read.** Go through the audit and the code of the screen, and run `first_screen.py` and `style_census.py` on an HTML page. In an app, hold the small and the large-text picture against the usual one: what is gone, and what moved out of sight? Try the main action twice, offline and with an empty list. What this adds becomes a finding. It changes a score only when `see` says what was found.
5. **Fill the card and check it**, then [write the report](#write-the-report).

## Fill the card

```sh
python3 "<skill>/scripts/scorecard.py" new card.json --screen Orders --judge fresh
python3 "<skill>/scripts/scorecard.py" check card.json
```

- `see` names what is visible, `where` its place on the screen, `fix` the change for any score under 3.
- A **2** is what a careful developer ships from a platform kit. A **3** shows deliberate decisions for this product and no flaw at normal size. Most good work is a 2 or a 3.
- A **4** names in `beside` the finished app it would stand next to for this job, and holds at twice the size. Without a name it is a 3.
- The phone's own font is not a fault. How it is set is what counts.
- What was not looked at stays `null`. It is named, and it holds the verdict at Works.
- `judge` is `fresh` when the reviewer did not make the screen, and `self` otherwise.

## The twelve criteria

| Criterion | A 2 looks like | A 4 looks like |
| --- | --- | --- |
| `first_read` | The main item is largest, but others compete | Blurred, one thing leads, and it is what the person needs now |
| `composition` | Aligned and even, every part as strong as the next | Clear areas of tone and size, gaps that follow meaning, density that suits the job |
| `type` | Readable, but the levels differ little | A fitting voice, clear jumps between levels, amounts set with care |
| `color` | Nothing clashes, but color sits on several things, or tints the whole screen | White, gray or near black carries it, one full color leads to the next step, status is small and in words, dark holds as well |
| `identity` | The logo says whose app it is | One element could belong only to this product, and it makes the task faster |
| `finish` | No flaw at normal size | Baselines, centering, corners, icons and crops hold at twice the size |
| `task` | The main task can be finished | The first tap is obvious to someone new, and back and undo work |
| `states` | Loading, empty and error exist | Each state keeps its context and offers a next step, and success is designed too |
| `pressure` | Nothing is lost at 320 px, at 1.5× text or with a long name | The content rearranges itself and still looks intended |
| `system` | The same part looks the same on this screen | Every value comes from the tokens, and parts match across screens |
| `legible` | Contrast and touch sizes pass | Also in dark, at large text and with one hand |
| `nonvisual` | Controls have names and status has words | Reading order, grouping and announcements tell the same story as the picture |

The first six are looks.

## Blockers and verdict

A blocker is one of these, whatever the scores say: the main task cannot be finished. An amount, name, dose or main action is cut, split or covered. Essential text fails contrast. A redesign lost a function, a record or an approval step.

The weakest part decides, not an average.

| Verdict | Needs |
| --- | --- |
| Not ready | Any blocker, or any 0 or 1 |
| Works | No blocker, and nothing under 2 |
| Strong | Works, everything checked, and all six looks at 3 or more |
| Premium | Everything at 3 or more, at least two looks at 4, one of them `first_read` or `identity`, and a fresh reviewer |

## Write the report

1. **The verdict in one sentence**, with the one thing that holds it back most.
2. **Findings, worst first.** Harm is what it costs the person: wrong money or a lost record, then a task that fails, then slow or hard to read, then untidy. Each one says what happens, where it is (`file:line` in an app), and the fix. Several signs with one cause are one finding.
3. **What to keep**: two or three things that work and must survive the next change.
4. **The scorecard**, as the check prints it.
5. **What was tried and what was not**, with pictures.

Findings that were seen or reproduced stand apart from guesses. Stop there. Fixing starts when the user asks for it.

A score finds what to fix and follows one screen over time. It does not choose between two designs. For that, show the pair [without saying which is which](redesign.md#show-the-pair-blind).

## Ask a fresh reviewer

Someone who made a screen sees what they meant. Start a separate agent when the tool can, in a folder that holds only the pictures and this page's criteria. Tell it who the person is and what they need to do, and nothing about how the screen was made, which version it is or what you hope for.

```text
You are reviewing pictures of a phone screen. The person: <who, where, what just happened>.
The task: <what they need to finish>. Open every picture. Say where you would tap first.
Then score the twelve criteria in criteria.md from 0 to 4 and write card.json in its format.
Judge only what you can see. Name the blockers.
```

Without a second agent, fill the card yourself with `--judge self` and say so in the report.
