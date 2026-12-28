# What the judges were asked

Word for word. The words in curly brackets were filled in for each request. No judge was told which design came from which version, or that a skill is being compared.

## Which looks better

```text
You are the design director of a respected product studio. {n} designers answered the same brief for a mobile app:

"{brief}"

The person using it: {task}

Each picture shows one designer's two screens, as a phone shows them before any scrolling: {files}. The products and data are fictional. Nobody can answer questions. Look at every picture with the Read tool first.

Judge as you would before a client: how good it looks, whether it feels like a real product with a character of its own, whether the person gets the job done, and how well the details are made. Do not reward effort, amount of content or cleverness for its own sake, and do not punish a design for being quiet or for being bold.

Then answer with one JSON object and nothing else:
{"rank": ["best file name", "...", "worst file name"],
 "ship": ["file names you would put in front of a client as they are, may be empty"],
 "scores": {"<file name>": {"visual": 1-10, "original": 1-10, "polish": 1-10, "type": 1-10, "composition": 1-10, "usable": 1-10, "brand": 1-10, "consistent": 1-10}},
 "why": {"<file name>": "one sentence with its greatest strength and its greatest fault"}}
```

## Beside a shipped app

```text
You are the design director of a respected product studio. Each picture shows {what}, before any scrolling: {files}. Every picture is from another app. Some may be shipped products, some may be concepts, by people or by machines. You are not told which. How far down a picture reaches and the shape of its corners say nothing. Look at every picture with the Read tool first.

For each one judge how good the design is, and how likely it is that a professional team really shipped it. Judge the work, not whether you know the name.

Answer with one JSON object and nothing else:
{"rank": ["file name of the best design", "...", "worst"],
 "quality": {"<file name>": 1-10},
 "shipped": {"<file name>": 0-100, how likely in percent that this is a real shipped app},
 "tells": {"<file name>": "what in the picture makes you think it is shipped or a concept, one sentence"}}
```

## One template or several designs

```text
You are the design director of a respected product studio. Three teams each designed the same five unrelated mobile apps. Each picture shows one team's five first screens, always in this order: {apps}. The pictures are P.png, Q.png and R.png. The products and data are fictional. Look at every picture with the Read tool first.

You are asked one thing: does each app have a look that belongs to its own product, or did the team dress five products in the same template? Do not judge which team is better.

Answer with one JSON object and nothing else:
{"habits": {"<file name>": ["a visual habit that returns in three or more of the five apps although the products have nothing to do with each other, with the number of apps it appears in", "... up to five"]},
 "template": {"<file name>": 1-10, where 1 means every product has a world of its own and 10 means one template five times},
 "widest": "file name with the widest range", "narrowest": "file name with the narrowest range"}
```

## Two errands on each request

The tester's browser refused every page outside the design, so a link to a map opened as a blank page there.

```text
You are this person: {moment}

You hold a phone with an app you have never seen. You cannot see its code. You see it only in pictures and touch it with one command. Start with ./phone look and open the picture it names with the Read tool. After every command open the new picture.

./phone look
./phone tap X Y                 X and Y are pixels in the picture, which is 702 wide and 1519 high
./phone swipe X1 Y1 X2 Y2       move a finger from one point to the other, so swipe 350 1100 350 500 scrolls down
./phone hold X Y
./phone type WORDS              types into the field you tapped
./phone key Backspace           also Enter
./phone back                    the phone's own way back

Your errand: {errand}

Do it as this person would, with little patience: tap what looks right to you, and do not explore for its own sake. If the app speaks a language you know little of, take it as your own. Stop when the errand is done, or when a real person would give up, at the latest after 25 commands. Do not talk yourself into it: it is done only if the screen shows it.

Then answer with one JSON object and nothing else:
{"done": true or false, "proof": "what on the screen shows that it is done, or what stopped you", "learned": "what you found out, if the errand asked for that",
 "surprises": ["each tap that did nothing or something else than you expected, with what you had expected"], "unclear": ["each word, number or sign you did not understand"], "ease": 1-10}
```

## The code

```text
You are a senior front-end engineer. Three designers each handed over the same two screens of a mobile app as HTML mockups, in the folders P, Q and R. Your team will build the real app from one of them. The request was:

"{words}"

Read the code of all three with the Read tool: {files}. Large files come in parts, so read them to the end. The pictures and fonts are left out, and paths to them may look broken. That is no fault. Looks do not count here, only the code.

Score each folder from 1 to 10:
structure      colors, sizes and spacing kept in one place, parts built once and used again, no dead or repeated code
semantics      the right elements, names for controls and pictures, headings, order of reading, announcements of what changed
behavior       what a touch changes is real: states follow from data, can be undone where it matters, and agree with each other on the screen
robustness     long names, larger text, a small phone, dark setting, less motion, empty and failed cases
handover       how far you could take it as the base of the real app

Answer with one JSON object and nothing else:
{"rank": ["best folder", "...", "worst folder"],
 "scores": {"P": {"structure": 1-10, "semantics": 1-10, "behavior": 1-10, "robustness": 1-10, "handover": 1-10}, "Q": {...}, "R": {...}},
 "bugs": {"P": ["each real bug you found, with the line that causes it"], "Q": [], "R": []},
 "why": {"P": "one sentence with its greatest strength and its greatest fault", "Q": "...", "R": "..."}}
```
