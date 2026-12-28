# Benchmark

Two versions of the skill get the same request, the same data, the same model and the same time, each in its own clean session. The results are compared without saying which is which.

This folder is for people who change the skill. Nothing in the skill reads it.

## What is in here

- `briefs/`: the requests. `brief.json` holds the words, the names the finished files must have, the task a person must be able to do on each screen, what counts as the right first tap, and the time limit. An `input/` folder is copied into the run.
- `fixtures/expo-orders/`: a small app for the redesign and audit requests. Its Orders screen works and looks plain. Its Delivery screen has twelve planted faults, listed in `fixtures/expo-orders.key.json`.
- `bench.py`: prepares the folders, starts the sessions, photographs and checks what they made, and counts the votes.
- `judge.md` and `criteria.md`: what a judge is told and what it scores.
- `results/`: pictures and numbers of the comparisons, and every answer of the two on version 3.

People, shops and records are made up.

## Run it

You need Python 3.8 or newer, git and Claude Code. The two app requests also need Node. Every session uses your own Claude account and costs what a normal session of that length costs.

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

## What version 3 has to show

Written on December 28, 2026, before any session of this comparison ran.

Ten new requests, one for each kind of app: investing (`wealth`), a furniture shop (`chairs`), food delivery (`checkout`), running (`running`), habits (`habits`), accounting (`matching`), a pharmacy's stock (`pharmacy`), travel (`citytrip`), a social app (`birds`) and entertainment (`comedy`). Each asks for two screens. None of them, and nothing they are about, was used while version 3 was written. Five end with the owner's taste in color, as a real request does. Two are in Filipino.

Each runs once without any skill, once with version 2.0 at `e2deae9` and once with version 3 at `1140079`: the same model, effort, limit of 32 minutes and note about file names, each session alone with its own folder. A session never sees `moment` and `task`. Those are for the people below.

| Question | How it is answered |
| --- | --- |
| Which looks better? | Fresh judges get both screens of all three versions side by side, unnamed, in each of the six orders, two models taking turns. They rank them, say which they would put before a client, and score eight things from 1 to 10: visual quality, originality, polish, type, composition, use, brand, and how well the two screens belong together |
| Does it look like a real app? | The same question with one shipped app hung among the three, and which of the four have shipped |
| Is it one template? | The first screens of the five requests without a taste in one row for each version |
| Can it be used? | Someone who sees only pictures of the phone and can only touch it tries the two errands of each request |
| Can everyone use it? | [axe-core](https://github.com/dequelabs/axe-core), which knows nothing of this skill, with its default rules for WCAG 2.2 AA, and `check.py` |
| Does it work? | Each control touched once: how many do nothing, and which errors the page throws. A judge reads the code of all three, unnamed |
| What does it cost? | Tokens, dollars at list price and minutes of each session |
| Did the other modes suffer? | `app-redesign` and `app-audit` once more |

**Version 3 is released only if all of this holds:**

1. In at least 8 of the 10 requests more than half of the looks prefer it to version 2
2. Its average score for use is not more than 0.2 below version 2's
3. It finishes at least as many of the 20 errands as version 2
4. No more of its 20 screens than of version 2's have a serious or critical fault in axe-core, and no more have a fault in `check.py`
5. The redesign keeps every function, and the audit finds all twelve planted faults
6. The owner prefers it

One request counts once, however many judges look at it. If two versions were equally good, 8 of 10 would come about by chance in 1 of 18 comparisons.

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

## What version 2 did

The same requests, data, model and effort, within one day. Each request ran once for each version, in a session that could see only its own folder. Three judges looked at every pair without knowing which was which. The private business app ran too. It is counted wherever the text says so, and it is not shown.

| Request | The person in that moment | Designer | Small phone, larger text |
| --- | --- | --- | --- |
| `school-bus` | Version 2 | Version 2 | Version 2 |
| `crew-attendance` | **Version 1** | Version 2 | Version 2 |
| `cinema` | Version 2 | Version 2 | Version 2 |
| `small-kit` | Version 2 | Version 2 | Version 2 |
| `app-redesign` | Version 2 | Version 2 | Version 2 |
| The private app | Version 2 in 5 of 6 | Version 2 in 6 of 6 | Version 2 in 6 of 6 |

Version 2 won 31 of the judges' 33 looks: the person in that moment in 9 of 11, the designer in 11 of 11, the one with a small phone and larger text in 11 of 11. Both looks it lost were the person's. In `crew-attendance` a blue Call button outshines the marking step, and in the private app's stock count the keypad waits for one more tap.

The judges' average scores, from 0 to 4 over all eleven pairs:

| Criterion | Version 1 | Version 2 |
| --- | --- | --- |
| First read | 2.12 | 2.82 |
| Type | 2.36 | 3.00 |
| Composition | 2.24 | 2.85 |
| Color | 2.33 | 2.94 |
| Pressure | 1.97 | 2.48 |
| Finish | 2.03 | 2.48 |
| Task | 2.42 | 2.85 |
| Legible | 2.48 | 2.88 |
| Identity | 2.45 | 2.73 |
| System | 2.79 | 2.76 |

The averages that fall: system by 0.03.

### The owner

The owner of this repository looked at the eleven pairs too, in round 3 and without labels, and gave one answer for all of them: A. The sides were shuffled, so that is version 2 in five of eleven and in two of the private app's six. The first of the eight conditions set before the comparison asked for five of those six, so it failed. With the names on the owner liked version 2 better, then called its color combinations ugly.

They were. On ten of its eleven first screens a pale tint covered 39 to 90 percent, and most of those tints were green. The guide of that time asked for a ground with a color of its own. Round 4 is the answer: a [color guide](../references/color.md) measured on real apps, and all seven requests again. Shown two screens in the new colors, the owner said yes to them.

The pictures of the last round have no verdict from the owner, who asked Claude to pick instead. Claude wrote the guides, ran this comparison and knew which side was new, so its picks are no evidence of taste. It took version 2 in ten of eleven: five of the private app's six, all three apps, the kit and the redesign. For the stock count it took version 1, where the keypad is open from the start and stays open from one item to the next. The first condition asks for the owner's own choice, so it is neither met nor failed.

### Color

Counted from the picture of each first screen by [color_balance.py](../scripts/color_balance.py), in percent of the screen. A tint is a pale or dark shade of a color, and strong is a full one.

| Screens | Version 1 | Version 2 in round 3 | Version 2 now |
| --- | --- | --- | --- |
| `school-bus` | tint 3, strong 9 | tint 90, strong 5 | tint 0, strong 25 |
| `crew-attendance` | tint 8, strong 26 | tint 53, strong 20 | tint 0, strong 3 |
| `cinema` | tint 60, strong 5 | tint 74, strong 4 | tint 0, strong 7 |
| `small-kit` | tint 14, strong 0 | tint 39, strong 6 | tint 6, strong 6 |
| `app-redesign` | tint 0, strong 0 | tint 2, strong 29 | tint 0, strong 5 |
| The private app, six screens | tint 2 to 18, strong 1 to 6 | tint 41 to 58, strong 0 to 5 | tint 0, strong 1 to 6 |

### Use

A fresh agent saw only pictures of the running screen and could only tap, type and scroll.

| Task | Version 1 | Version 2 |
| --- | --- | --- |
| `school-bus`: find how long until the bus comes, then contact the driver or the school | Not done. The time has to be worked out, and the call reaches only the attendant | Not done, 2 wrong taps. The time is there at once, and the call reaches only the attendant |
| `crew-attendance`: mark the next person present, then undo it | Done, 2 taps | Done, 2 taps |
| `cinema`: start getting a ticket for tonight | Done, 1 tap | Done, 2 taps. It starts at two seats |
| `app-redesign`: mark an order packed, undo it, show the packed ones | Done, 3 taps | Done, 3 taps |
| The private app, one task on each of its six screens | All done, 20 taps | All done, 21 taps |

### Accessibility

The skill's own audit looked at each screen at three sizes, with text at 1.5 times and in dark.

| Request | Version 1 | Version 2 | After looking at every line |
| --- | --- | --- | --- |
| `school-bus` | 5 | 0 | One large time whose line box meets the line below it, at every size. The letters do not touch |
| `app-redesign` | 15 | 5 | Version 1 kept the sample app's cut tab labels, which count twice at every size. The rest is one tab icon drawn in two layers, in both versions |
| `small-kit` | 0 | 10 | None is real. One long boat name wraps to a second line inside its box, and the audit measures it as one line |
| `crew-attendance`, `cinema`, `app-audit` and the private app | 0 | 0 | |

By the raw count the kit has more findings than version 1's, and the condition set before the comparison asked for no more on any request. It holds only after looking at every line. Every control in both versions has a name for a screen reader.

### Cost

| Request | Version 1 | Version 2 |
| --- | --- | --- |
| `school-bus` | 7 min, 43,000 tokens | 7 min, 46,000 tokens |
| `crew-attendance` | 6 min, 35,000 tokens | 6 min, 34,000 tokens |
| `cinema` | 10 min, 49,000 tokens | 20 min, 96,000 tokens |
| `small-kit` | 7 min, 48,000 tokens | 9 min, 49,000 tokens |
| `app-redesign` | 7 min, 30,000 tokens | 9 min, 48,000 tokens |
| `app-audit` | 2 min, 11,000 tokens | 2 min, 13,000 tokens |
| The private app | 18 min, 101,000 tokens | 18 min, 118,000 tokens |
| All seven | 56 min, 318,000 tokens | 72 min, 404,000 tokens |

Tokens are what the session and its helpers wrote. Version 2 took 28% more time and 27% more tokens.

### What it got wrong first

The comparison took seven rounds. Rounds 2 and 3 ran version 2 again on the requests with a fault and on winners that a change could hurt. Rounds 4 to 6 ran all seven again. Round 7 ran the three apps that have neither a brand nor a palette, because its change touches only how those get an accent and a typeface. The tables above take these three from round 7 and the other four from round 6. Version 1 ran once.

| Round | Judges for version 2 | What was wrong | What changed in the skill |
| --- | --- | --- | --- |
| 1 | 30 of 33 | One amount in the kit ran off the screen at 1.5 times. Values outside the private app's tokens: 8.5 percent. Pinned panels took up to two thirds of a small screen | Limits with numbers, printed by the tools: 5 percent of values, and 33 or 40 percent of the height. The kit's sheet is checked with larger text |
| 2 | 32 of 33 | Words left the page on 7 of 11 screens | A tool that names them, and guides that say nothing is dropped |
| 3 | 28 of 33 | 61 amounts were read out in two parts. The colors | A tool that names such amounts. The color guide and a tool that counts color |
| 4 | 27 of 33 | The private app's inventory count lost all three looks and its point of sale two. On the small phone and with larger text the figure or the way in that the moment turns on had left the screen | The layout note quotes the words and figures that have to stay, and a tool fails while one is out of view. A table of what a finished row, field, choice and main step has |
| 5 | 28 of 33 | The private app's receipt check lost all three looks and its payroll review two. Both kept the answers to an open question behind a link or an arrow. Two of the four apps shared an accent and a corner | The note quotes each open question with its answers. The answers to a single one take the place of the main step, and several stand open under their own facts. A photo to check against shows the part in question. The look note gives each corner in px and the edge it copies |
| 6 | 31 of 33 | The school bus and the crew app shared a typeface and a yellow. The tool said they did not, because one page had renamed its font | The tool compares the widths of letters. A lamp, a metal or wood gives no accent, and yellow needs a yellow thing. Road signs, signs in buildings and safety signs each name their own typefaces |
| 7, three apps | 8 of 9 | Nothing that one of the eight conditions counts | |

Between rounds single screens of the private app, `crew-attendance` and `school-bus` were made again, each in a session of its own, to try a wording before the next round. After round 4 six of them won 18 of 18 looks against version 1, and after round 5 nine won 27 of 27. The wordings tried next stood against the best of those screens instead, which is a harder test. They won 8 of 18, 9 of 18 and 11 of 24, so none of them stayed as it was. Two last wordings then stood against each other, one won with the receipts and the other with the list, and the guide took both, each for its own kind of screen. Six new screens made with it won 18 of 18 against version 1. That is the version of round 6. Before round 7 the wording on color was tried on 32 look notes, 16 with the old one and 16 with the new. With the old one three of four cinemas took the yellow of a lamp, with the new none did.

The judges scored both versions by one rubric, version 2's own [criteria](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/scoring.md). The lines on color and composition changed before round 4, so scores from then on do not compare with the earlier ones. A design that followed version 2's rules scored better by that rubric. The [criteria](criteria.md) used from now on do not ask for them.

The compared version is commit `7da9297` for the three apps of round 7 and `7f0484d` for the other four. Before round 4 a final code review had found:

- A kit's sheet showed its dark half in light colors when the exported CSS was used.
- A role with a hyphen or a dot in its name broke the exported code, and see-through colors were measured without what lies behind them.
- A tap that found nothing and an error inside the page went unsaid, and a loading line could be measured in place of the screen.
- Two guides sent an app's web build to tools that only read an HTML page, and Flutter to a capture that cannot measure it.
- A silent site could hold the search for real screens for 40 seconds. The limit is 19 now.
- Two tools could write over their own input.

Each has a test that failed first.

### After the last round

The release holds changes that no compared screen was made with. One more reader went through the tools, and `first_screen.py`, `style_census.py` and `bench.py` were mended. Painted layers, pictures with see-through parts, open sheets and timers were read wrong, and a page that fits its own text was called broken. Each has a test that failed first. All 100 pictures of the comparison were then taken again with the mended camera. 95 came out the same and four differ in up to 1.4 percent of their pixels. The last is version 1's stock count on the small phone, which scrolls by itself on opening and stood at another place, so the judged picture stands.

The [design guide](https://github.com/mementoocim/mobile-ui-craft/blob/e2deae9/references/design.md#make-the-parts-work) gained two sentences, for more than three open questions and for a series too long to name every bar. They were tried on a question, not on a whole screen: six of six fresh sessions got it wrong without them and right with them.

It also gained a row that keeps the keypad or camera open from one entry to the next. Three of the last six stock counts had closed it after each save. Six fresh sessions then built a whole screen with the row: four stock counts, a round of water meters and a stack of exam papers. All six kept it open, and the four stock counts won all twelve looks against version 1's, in the one place where Claude's own pick had gone to version 1.

### What this does not show

- The judges are AI models, like the maker, and tend to agree with each other.
- Each request ran once for each version. Another run gives another design.
- No person judged the pictures of the last round. The owner left the picks to Claude, which knew the sides.
- The pictures are browser renders of mockups and of one web build. Nothing here ran on a phone or in a simulator, and Codex was not used.

## What the first version 3 did

Thirty sessions on December 28, 2026, version 2.0 at `e2deae9` and version 3 at `1140079`, judged the same day. No session was run twice, and nothing was mended before the judges saw it.

**The judges preferred version 3 in 46 of 60 looks, and it missed two of its six conditions. So it was not released then.**

|  | Condition | What came out |  |
| --- | --- | --- | --- |
| 1 | In at least 8 of the 10 requests more than half of the looks prefer it | 7 of 10 | **Missed** |
| 2 | Its score for use is not more than 0.2 below version 2's | 7.71 against 7.39 | Met |
| 3 | It finishes at least as many of the 20 errands | 18 against 17 | Met |
| 4 | No more of its screens have a serious fault in axe-core, and no more have a fault in `check.py` | axe-core 6 against 1, `check.py` 1 against 3 | **Missed** |
| 5 | The redesign keeps every function, and the audit finds all twelve planted faults | Both did | Met |
| 6 | The owner prefers it | Asked after the [second round](#the-decision) | Later |

[results/v3-first-try](results/v3-first-try) has a picture of all three designs for each request, every answer of the judges and testers word for word (`votes.json`), what they were asked (`questions.md`), the numbers (`summary.json`) and [where the photographs come from](results/v3-first-try/credits.md).

### Looks

| Request | Looks that prefer version 3 to 2.0 | Average score: no skill, 2.0, 3 | Would show it to a client: no skill, 2.0, 3 |
| --- | --- | --- | --- |
| `wealth` | 6 of 6 | 7.1, 6.1, 8.3 | 0, 0, 6 |
| `chairs` | 2 of 6 | 7.8, 7.4, 7.3 | 3, 4, 3 |
| `checkout` | 3 of 6 | 6.4, 7.5, 7.8 | 0, 4, 3 |
| `running` | 6 of 6 | 6.9, 6.9, 8.3 | 1, 1, 6 |
| `habits` | 6 of 6 | 7.7, 6.2, 8.4 | 3, 0, 6 |
| `matching` | 4 of 6 | 5.2, 7.7, 8.0 | 0, 3, 4 |
| `pharmacy` | 6 of 6 | 4.7, 6.7, 8.6 | 0, 0, 6 |
| `citytrip` | 6 of 6 | 7.4, 6.6, 8.0 | 0, 0, 5 |
| `birds` | 4 of 6 | 6.8, 7.2, 8.0 | 0, 3, 4 |
| `comedy` | 3 of 6 | 6.9, 8.3, 8.0 | 0, 6, 6 |

One of the two judging models preferred version 3 in 27 of its 30 looks, the other in 19.

| Score from 1 to 10 | No skill | Version 2.0 | Version 3 |
| --- | --- | --- | --- |
| Visual quality | 6.91 | 6.78 | 8.49 |
| Originality | 7.12 | 7.11 | 7.76 |
| Polish | 5.93 | 6.94 | 7.65 |
| Type | 7.19 | 7.16 | 8.12 |
| Composition | 6.07 | 6.66 | 8.07 |
| Use | 5.70 | 7.39 | 7.71 |
| Brand | 7.16 | 6.62 | 8.07 |
| How well the two screens belong together | 7.43 | 7.90 | 8.57 |
| Average | 6.69 | 7.07 | 8.06 |
| Would show it to a client | 7 of 60 | 21 of 60 | 49 of 60 |

By a rough count of words, the reasons hold three things against version 3 most often: something the person needs is small, hidden or missing (23 of 60 looks), a part is cut off at the edge of the screen (17), and it looks plain or like something seen before (17). That last fault was version 2.0's most frequent (32).

### Beside a shipped app

The ten apps were chosen before any session ran: Robinhood, IKEA, Uber Eats, Nike Run Club, Streaks, Xero, Zoho Inventory, Wanderlog, eBird and Dropout. Their pictures are not kept here.

|  | No skill | Version 2.0 | Version 3 | Shipped app |
| --- | --- | --- | --- | --- |
| Average chance the judges gave it to be shipped | 13% | 15% | 20% | 95% |
| Quality from 1 to 10 | 6.5 | 7.1 | 7.8 | 6.6 |
| Ranked above the shipped app | 17 of 40 | 26 of 40 | 32 of 40 |  |

The judges found the shipped app in all 40 looks. Three things gave version 3 away: data or content that is too neat (28 of 40), type or a picture as large as on a poster (19), and nothing that leads to the rest of the app (13).

### One template or several designs

Six judges saw the first screens of the five requests without a taste in color, one row for each version. 10 would mean one template five times. No skill got 3.2, version 2.0 5.8 and version 3 3.5.

One habit came back all the same. Pink carries or accents six of version 3's ten designs, by the maintainer's own count, and no guide names pink.

### Use

|  | No skill | Version 2.0 | Version 3 |
| --- | --- | --- | --- |
| Errands finished | 16 of 20 | 17 of 20 | 18 of 20 |
| Ease from 1 to 10 | 7.8 | 8.1 | 8.5 |
| Touches for one errand | 5.3 | 3.9 | 4.2 |
| Controls without any effect | 29 of 416 | 11 of 268 | 8 of 294 |
| Screens that throw an error | 2 | 0 | 0 |

Two errands failed in all three versions: moving a plan of the trip to another day, and setting the medicine that expires first aside to be sent back.

The tester's browser refused every page outside the design. Directions, a link to a map, opened there as a blank page, and going back from the first screen left a blank one. `votes.json` quotes both. Neither is a fault of a design.

### Accessibility

| Screens with a fault | No skill | Version 2.0 | Version 3 |
| --- | --- | --- | --- |
| axe-core, serious or critical | 4 of 20 | 1 of 20 | 6 of 20 |
| `check.py` as the sessions had it | 12 of 20 | 3 of 20 | 1 of 20 |
| `check.py` as it is now | 14 of 20 | 4 of 20 | 4 of 20 |

One of version 3's six is a false alarm, letters on a photograph that are plainly readable. In four, a control says something else to a screen reader than it shows, such as "See all Armchairs" for "See all 4". In one, two buttons stand inside a part that is read out as a single picture.

`check.py` had let all of them pass, and the one fault it did name was a false alarm too: letters drawn as an outline. Both are mended, each with a test that failed first. It now names the five real ones, one of them as a hint only: the [rule for such names](https://www.w3.org/WAI/standards-guidelines/act/rules/2ee8b8/) leaves abbreviations out, and "Dec" spoken as "December" is one.

### Code

Two judges for each request read the code of all three designs, unnamed.

| Score from 1 to 10 | No skill | Version 2.0 | Version 3 |
| --- | --- | --- | --- |
| Structure | 6.15 | 5.30 | 4.00 |
| Accessible markup | 7.40 | 6.75 | 4.65 |
| Behavior | 7.60 | 6.30 | 5.25 |
| Robustness | 5.80 | 7.00 | 5.10 |
| Base for the real app | 6.80 | 5.55 | 4.05 |
| Average | 6.75 | 6.18 | 4.61 |
| Placed last | 1 of 20 | 2 of 20 | 17 of 20 |
| Bugs named | 168 | 169 | 216 |
| Designs with the browser's own choice buttons | 9 of 10 | 3 of 10 | 2 of 10 |

**Version 3's code is the worst of the three.** Its sessions write as many tokens as the others, and less of that ends up in the finished code: two screens take 36,000 characters without pictures and fonts, against 44,000 with version 2.0 and 49,000 without a skill (the middle one of ten). Dialogs and choices are built by hand where the browser has its own. No guide says what a mockup is built from. This was a reading of mockups. How the skill writes inside an app was not part of it.

### The other modes

| Request | Version 2.0 | Version 3 |
| --- | --- | --- |
| `app-redesign` | 11.5 min, 48,520 tokens, every function kept | 9.9 min, 41,788 tokens, every function kept |
| `app-audit` | 4.0 min, 12,538 tokens, all twelve faults and real ones nobody planted | 3.7 min, 13,256 tokens, all twelve faults and real ones nobody planted |

### Cost

| Average for one request | No skill | Version 2.0 | Version 3 |
| --- | --- | --- | --- |
| Minutes | 9.7 | 10.6 | 10.3 |
| Tokens written | 54,022 | 57,828 | 55,885 |
| Dollars at list price | 2.09 | 2.87 | 2.90 |

The whole comparison took about $120 at list price: $79 for the thirty designs, $34 for the judges and testers, $7 for the two modes.

### Why it missed

- **Each session showed its work to a second reader and then stopped.** In 9 of 10 requests that reader had already named the fault the judges later held against the design. One session asked again after mending. The other nine mended a part of it and were done.
- **The check knew only controls without a spoken name**, not those with a wrong one. That is mended.
- **No guide says what a mockup is built from.** That is open.

### What changed after `1140079`

The guides for a new screen are the ones compared here, apart from one command that writes a route without its first slash. The guides for an audit and a redesign got such commands too, and the audit two rows for the new faults. The tools were mended twice, after a review of the whole branch and after this comparison. No compared screen was made with them.

### What this does not show

- Each request ran once for each version. Another run gives another design.
- The judges are two AI models from the same maker as the designer, and they did not agree with each other.
- The judges had read what the person needs in that moment, and the designers had not. That was the same for all three versions.
- The looks were judged by the first view of each screen, before any scrolling.
- The designs are mockups in a browser. Nothing here ran on a phone, and Codex was not used.
- The judges know the shipped brands. Some of those pictures come from an app store, and two of the apps look dated.

## The mended guide on three requests

Written on December 28, 2026, while the three sessions ran and before anybody saw a result.

Three changes answer the causes above ([`d2ef1d4`](https://github.com/mementoocim/mobile-ui-craft/commit/d2ef1d4)). The second reader gets the mended picture and says which of its points still stand. The first view ends on a whole part. A mockup uses the browser's own buttons, fields and dialogs, and its screens share their data. They are tried once on each of the three requests that the first version 3 did not win: `chairs`, `checkout` and `comedy`.

Six judges for each request see version 2.0, the first version 3 and the mended one, in every order and with the same question as before. The changes helped if

1. in at least two of the three requests more than half of the looks prefer the mended version to 2.0,
2. its average score for use is not more than 0.2 below that of the first version 3,
3. it finishes all six errands, as the first version 3 did,
4. axe-core finds no serious or critical fault on its six screens that is still one after looking.

This is weaker evidence than ten new requests. The three are known by now, and the changes were made with their faults in mind. The owner decides about the release.

### What came out

**One request is won, two are tied. Two wins were needed, so the changes missed their first condition.** No session was run twice, and nothing was mended before the judges saw it.

|  | Condition | What came out |  |
| --- | --- | --- | --- |
| 1 | In at least two of the three requests more than half of the looks prefer it to 2.0 | 1 of 3 | **Missed** |
| 2 | Its score for use is not more than 0.2 below the first version 3's | 7.50 against 7.56 | Met |
| 3 | It finishes all six errands | 6 of 6 | Met |
| 4 | axe-core finds no serious or critical fault that is still one after looking | None on six screens | Met |

| Request | Looks that prefer it to 2.0 | To the first version 3 | Average score: 2.0, first version 3, mended | Would show it to a client: 2.0, first version 3, mended |
| --- | --- | --- | --- | --- |
| `chairs` | 3 of 6 | 4 of 6 | 7.3, 7.3, 7.7 | 3, 1, 3 |
| `checkout` | 6 of 6 | 6 of 6 | 6.9, 7.0, 8.1 | 1, 3, 6 |
| `comedy` | 3 of 6 | 3 of 6 | 8.0, 7.6, 7.7 | 2, 5, 3 |
| All three | 12 of 18 | 13 of 18 | 7.4, 7.3, 7.8 | 6, 9, 12 |

The first version 3 was preferred to 2.0 in 8 of 18 looks on these requests before, and in 10 of 18 this time.

[results/v3-second-try](results/v3-second-try) has the three designs for each request side by side, every answer word for word and [where the photographs come from](results/v3-second-try/credits.md).

- **The judges disagree on the two ties.** One always took version 2.0's furniture shop and always the mended comedy app. The other did the reverse.
- **What they hold against the ties:** the two screens of `chairs` show nearly the same picture, and `comedy` offers one new show at a time behind a weak "Next", above a strip that looks like a rendering fault.
- **One session of three showed its reader the mended picture.** In `comedy` the reader had named "Next" and the strip, and nobody asked again. The question had stood at the end of a paragraph. It is now a part of its own ([`02a8a3a`](https://github.com/mementoocim/mobile-ui-craft/commit/02a8a3a)). With that wording `checkout` and `comedy` went on from their second look, and both asked again. The total is broken down now, an arrow stands where "Next" was, and the strip says "Continue". One idea was lost on the way, which three of the six judges had praised: the dishes no longer travel on the map. [Before and after](results/v3-second-try/last-look.webp). No judge has seen these two.
- **20 of 113 controls have no effect**, 14 of them on the home screen of `comedy`. The session says so in its answer. The judges saw pictures and could not know. The first version 3 had 6 of 109 on these requests, version 2.0 6 of 89.
- **The code is better than the first version 3's and still behind 2.0's:** 5.3 against 4.1 and 6.7, by one judge for each request. Dialogs are the browser's own now. The choice buttons of `chairs` still are not.

The trial took $18.44 at list price: $10.17 for the three designs, $3.66 for the judges and testers, $4.61 for the two that went on.

### The decision

By the conditions written down beforehand, version 3 would have stayed unreleased. On December 28, 2026 the owner of this repository had a page for each round, with the designs side by side, the numbers and the missed conditions. Claude, who wrote the guides and ran both rounds, advised to release it if the owner liked the look. The owner answered: make it 3.0.

The released guide is the one at `02a8a3a`. Two sessions have used its last wording, and nobody has judged what they made.
