# Which one would you rather have?

Two proposals, A and B, answer the same request: "{request}"

The folders `A` and `B` hold the same pictures of each, where there is one:

- `first.png`: the first screen on a common phone, 390 by 844, at twice the pixels
- `small.png`: the same on a small phone, 320 by 640
- `large.png`: the same with the phone's text at 1.5 times
- `dark.png`: the same with the phone set to dark
- `whole.png`: the page from top to bottom, when it is longer than the phone

Open every picture with the Read tool. Look at each as someone holding the phone, then up close. Judge only what you can see. Neither side is a finished product. People, places and amounts are made up.

First say where you would tap first on each side. Then choose the one you would rather have. Then score both from 0 to 4.

A 0 is missing or broken, a 1 gets in the way. A 2 is what a careful developer ships from a platform kit. A 3 shows deliberate decisions for this product and no flaw at normal size. A 4 would stand beside the best finished app you know for this job, also at twice the size, and you name that app. Most good work is a 2 or a 3.

| Criterion | A 2 looks like | A 4 looks like |
| --- | --- | --- |
{criteria}

Write `judgment.json` in this folder with exactly this shape, and nothing else:

```json
{{"first_tap": {{"A": "...", "B": "..."}},
 "pick": "A or B",
 "certainty": "certain, likely or toss-up",
 "why": "two sentences that name what is visible",
 "scores": {{"A": {{"first_read": {{"score": 0, "see": "what is visible and where", "beside": "the app you name, only for a 4"}}}}, "B": {{}}}},
 "worst": {{"A": ["the two or three faults that matter most, each with its place"], "B": ["..."]}},
 "best": {{"A": "the one thing worth keeping", "B": "..."}}}}
```

Every criterion in the table gets a score on both sides.
