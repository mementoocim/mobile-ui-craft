# Benchmark

Two versions of the skill get the same request, the same data, the same model and the same time, each in its own clean session. The results are compared without saying which is which.

This folder is for people who change the skill. Nothing in the skill reads it.

## What is in here

- `briefs/`: the requests. `brief.json` holds the words, the names the finished files must have, the task a person must be able to do on each screen, what counts as the right first tap, and the time limit. An `input/` folder is copied into the run.
- `fixtures/expo-orders/`: a small app for the redesign and audit requests. Its Orders screen works and looks plain. Its Delivery screen has twelve planted faults, listed in `fixtures/expo-orders.key.json`.
- `bench.py`: prepares the folders, starts the sessions, photographs and checks what they made, and counts the votes.
- `judge.md`: what a judge is told. The criteria come from the skill's own scoring guide.

People, shops and records are made up.

## Run it

You need Python 3.8 or newer, git and Claude Code, on Linux or macOS. The two app requests also need Node. Every session uses your own Claude account and costs what a normal session of that length costs.

```bash
python benchmarks/bench.py prepare --briefs benchmarks/briefs/* --arm old=main --arm new=HEAD --out ../runs --seed 7
```

```bash
python benchmarks/bench.py run --out ../runs --model <model> --jobs 4
```

Keep `--out` outside this repository. Each run gets a folder with a random name. `key.json` says which version made it, so do not open that file before the outputs are judged. A run that ended without a result, for example because the service was busy, is started again by the same command.

```bash
python benchmarks/bench.py collect --out ../runs
```

```bash
python benchmarks/bench.py pairs --out ../runs --seed 11
```

```bash
python benchmarks/bench.py judge --out ../runs --model <model> --second <another model>
```

```bash
python benchmarks/bench.py summary --out ../runs
```

`collect` photographs every finished screen on three phone sizes, with text at 1.5 times and in dark, runs the audit on each and counts typefaces, tones, corners, spacing and how much of the first screen is colored. `pairs` puts both versions of a screen in one folder as A and B, in a mixed order. Three judges then look at each pair alone: the person in that moment, a visual designer, and someone with a small phone and larger text. The last one is another model, because copies of one model tend to agree with each other. `summary` is the step that opens the key. A screen that a version did not make counts as a loss.

A session gets the request word for word after the skill's name. It is also told that nobody can answer questions, how much time it has and under which names to save the finished files. Both versions are told the same.

## What version 1 did

One session for each request on December 22, 2026, with the skill as it was at `491fc2b`. This is the list the version 2 guides answer. A planned guide whose fault did not show up here was dropped or cut down.

No session skipped a step that version 1 asks for. Each read the guides it needed, wrote the layout note, rendered three sizes, larger text and the state after a tap, and opened the pictures. What is missing below is what version 1 never asks for.

| Request | Worked well | What a careful eye still sees | Time |
| --- | --- | --- | --- |
| `school-bus` | Answers "when do we leave" with one large time on a road that doubles as the time scale | Flat fields of one tone, 61% of the screen in one color. Bus and footprints drawn from outlined shapes. A white strip with one wide button and two outlined ones | 7 min |
| `crew-attendance` | The whole crew on one screen, one tap marks a person | The strongest color, 29% of the screen, sits on the people who need nothing. The missing ones are plain white. The heading is 1.9 times the usual text | 6 min |
| `cinema` | Real film frames, and the program reads in time order | 65% of the screen in one flat green, no raised or sunken part anywhere | 10 min |
| `small-kit` | Clear rules in plain words, day and night colors, a working sample | No token file and no list of parts and states that an app could be built from. No focus state on the button, no unavailable field, half of the states missing at night | 7 min |
| `app-redesign` | Sorted by time, contents visible without opening, one solid button. The same steps gave the same results in the old and the new build | No before and after picture, nothing to say how much better it is | 7 min |
| `app-audit` | Named all twelve planted faults and four real ones nobody planted | No score, no list of what to keep | 2 min |

A private business app with six screens was the seventh request. Five of its six screens were lists on white with thin gray lines, the largest text was 1.2 to 1.7 times the usual size, and white covered 83% of the first screens.

Seen in every new design:

- **No light.** Not one shadow, raised edge or tonal step between what lies on the ground and what floats over it.
- **The action is always the same wide bar** in a strip at the bottom.
- **Text starts within 30 px of the top edge**, where a phone shows its clock.
- **A typeface was chosen each time**, so the advice about typefaces works. Three of the five chose Archivo.
