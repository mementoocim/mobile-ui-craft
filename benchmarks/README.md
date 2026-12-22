# Benchmark

Two versions of the skill get the same request, the same data, the same model and the same time, each in its own clean session. The results are compared without saying which is which.

This folder is for people who change the skill. Nothing in the skill reads it.

## What is in here

- `briefs/`: the requests. `brief.json` holds the words, the names the finished files must have, the task a person must be able to do on each screen, what counts as the right first tap, and the time limit. An `input/` folder is copied into the run.
- `fixtures/expo-orders/`: a small app for the redesign and audit requests. Its Orders screen works and looks plain. Its Delivery screen has twelve planted faults, listed in `fixtures/expo-orders.key.json`.
- `bench.py`: prepares the folders and starts the sessions.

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

A session gets the request word for word after the skill's name. It is also told that nobody can answer questions, how much time it has and under which names to save the finished files. Both versions are told the same.
