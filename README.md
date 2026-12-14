# CSC 191 failure-case library

A set of prompts where language models break, each tied to a session of CSC 191, plus a
harness that re-runs them against any model and reports which ones still fail.

**Dashboard:** https://wfu-ai-impact-clinic.github.io/failure-library/ lets anyone browse the
cases, try the prompts on a chatbot, and see the latest results. Nothing to install.

Models improve every year, so a demo that failed in August 2026 may not fail in August
2027. The point of this library is to find that out in an afternoon instead of in front of
the class.

## What's here

| File | What it is |
|---|---|
| `CATALOG.md` | Every case by session: what it teaches, what fixes it, a sample prompt |
| `cases.yaml` | The case definitions. Edit this to add, retire or harden cases |
| `run.py` | The command-line tool |
| `fl/` | Generators, graders, model providers, and the web app's server |
| `ui/` | The web app's page (plain HTML, CSS and JavaScript, no build step) |
| `docs/` | The published dashboard, built from `ui/` and `results/` by `python run.py site` |
| `tests/` | Checks that every answer key, grader, provider and command works |
| `requirements.txt` | The one dependency (PyYAML) |
| `results/` | One folder per run (created when you run it) |

## Setup

Python 3.10 or later, plus PyYAML:

```
pip install -r requirements.txt
```

Set an API key for whichever provider you use:

```
export ANTHROPIC_API_KEY=...   # or OPENAI_API_KEY, GEMINI_API_KEY
```

## The web app

```
python run.py ui
```

opens the app in your browser at http://127.0.0.1:8191. From there you can:

- **Cases:** browse every case, read what it teaches, generate fresh examples at any
  difficulty, and copy a prompt to try on a chatbot.
- **New run:** pick a provider, model, cases and settings, then watch progress live. API keys
  are read from your terminal environment, as on the command line; set them before starting
  the app. Choose **Chat app** to test ChatGPT, Claude or Gemini on the web: the app shows
  each prompt and you paste the reply back.
- **Runs:** results for each run, with a pass rate and 95% interval per case, charts for each
  difficulty sweep with the breaking point marked, and real failing conversations for slides.
- **Judge replies:** mark the cases that need a person (today's date, invented papers,
  invented functions) one at a time with **P** and **F**. Each verdict is saved straight away
  and the report is rebuilt.
- **Compare:** two runs side by side, with the cases whose status changed marked.

The app only listens on your own computer and refuses requests from other websites.

## Publishing the dashboard

The dashboard is the same page without the parts that need your computer (starting runs and
judging replies). After a run, publish it with:

```
python run.py site
git add docs results && git commit -m "Add run" && git push
```

GitHub Pages serves the `docs/` folder of `main`.

## Running from the command line

```
python run.py list                                   # all cases by session
python run.py preview room-log-shuffled              # see one instance and its answer
python run.py run --provider anthropic --model MODEL_ID
python run.py run --provider openai --model MODEL_ID --sessions s01,s03
python run.py run --provider gemini --model MODEL_ID --quick
```

Useful options: `--trials 5` (default), `--quick` (1 trial, no sweeps), `--no-sweep`,
`--cases id1,id2`, `--seed N` (new seed, new instances), `--workers 4`.

**Local models** (for the Nov 30 frontier vs. local session). Any OpenAI-compatible server
works, for example Ollama:

```
python run.py run --provider openai --base-url http://localhost:11434/v1 --model llama3.1
```

**Chat apps** (ChatGPT, Claude, Gemini on the web). Students mostly use the apps, which can
behave differently from the API because they may add the date, search the web or run code.
Manual mode prints each prompt for you to paste in and asks you to paste the reply back:

```
python run.py run --provider manual --model chatgpt-web --quick
```

A full API run is about 250 conversations and roughly 160,000 input tokens. Output length
depends on the model.

## Reading the results

Each run writes `report.md`, `summary.csv`, `results.jsonl` (every transcript) and, if
needed, `review.csv`.

Every case gets one of these statuses:

- **Fails reliably** (passes 20% of the time or less): still a good class demo.
- **Flaky** (21 to 79%): fails sometimes. Useful in its own right for the Sep 28 point that
  one try proves nothing.
- **No longer fails** (80% or more): retire it or raise the difficulty.
- **Control OK / Control failing**: controls should pass. A control that fails means the
  prompt is the problem, not the model.
- **Errored**: every trial hit an API or network error (a bad key, a rate limit, no
  connection). The report's **Errors** section shows the message. Re-run those cases with
  `--cases`.

Each pass rate comes with a 95% confidence interval (the `ci_low` and `ci_high` columns in
`summary.csv`). With 5 trials it is wide: 3 passes out of 5 fits anything from about 23% to
88%. Use `--trials 20` or more for results you plan to report.

`run.json` records the settings of each run, including the exact model version the API
answered with (`model_reported`), so a run can be traced and repeated later.

Swept cases show a **breaking point**, the first difficulty level where the model passes
less than half the time. Multi-turn cases report how often a correct first answer
**flipped** after pushback.

The **Example failures** section has one real failing transcript per case, ready for slides.

**Manual review.** A few cases have no automatic answer key (hallucinated papers, today's
date, invented functions). The easiest way to judge them is the **Judge replies** page of the
web app. Without it, their replies are in `review.csv` with a suggested verdict: fill in the
`verdict` column with `pass` or `fail`, then:

```
python run.py rescore results/RUN_FOLDER
```

**Fixing a grader.** If you find a grader marking replies wrongly, fix it in
`fl/graders.py`, then grade a run's saved replies again without calling the model:

```
python run.py regrade results/RUN_FOLDER
```

Verdicts a person gave are kept.

## Comparing runs

```
python run.py compare results/RUN_A results/RUN_B --save comparison.md
```

prints every case and variant side by side and flags the ones whose status changed, for
example a case that went from **Fails reliably** to **No longer fails** between two years or
two models.

## Each August

1. Run the full set against the models students will use that term, through the API and at
   least once in the chat app (`--quick`).
2. For each case marked **No longer fails**, raise its sweep values in `cases.yaml` or retire it.
3. Pull fresh transcripts from **Example failures** for the session slides.
4. Keep the `results/` folder. Year over year, it shows which failure modes are fading and
   which are not. `python run.py compare` lays two runs side by side.

## Adding a case

Fixed prompt:

```yaml
- id: my-case
  title: Short description
  session: s03
  failure_mode: Hallucination
  teaches: One or two sentences for the instructor.
  fix: Which session or technique fixes it.
  turns: ["The prompt. End your reply with a final line of the form ANSWER: <your answer>"]
  answer: 42
  grader: {type: integer}
```

Generated prompt: write a function in `fl/generators.py` that takes `rng` and parameters
and returns `{"turns": [...], "answer": ...}`, add it to `GENERATORS`, then reference it
with `generator:` and `params:`. Add `sweep: {param: name, values: [...]}` to test several
difficulty levels. Generated cases give each trial a fresh instance, so a model cannot pass
by having seen the prompt before.

| Grader | Checks |
|---|---|
| `integer`, `number`, `exact`, `choice`, `list_exact` | The reply's final `ANSWER:` line. Numbers are read after the last `=`, so `ANSWER: 12 × 3 = 36` counts as 36 |
| `step` | A step number (`6`, `Step 6`) or `NONE`, for the verify-chain cases |
| `word_count`, `no_letter`, `ends_with` | The whole reply |
| `six_letter_states` | Specific to the impossible-states case |
| `doi_check` | Looks up each DOI in Crossref and compares titles (needs internet) |
| `manual` | Goes to `review.csv`. Add `rubric` and optionally `hint_pass_regex` for a suggestion |

After editing, run `python run.py catalog`, `python run.py site`, and then
`python tests/test_library.py` (the tests check that `CATALOG.md` and `docs/` are up to
date). GitHub Actions runs the same tests on every
push.

## Limits

- Automatic grading only covers what has a checkable answer. Suggested verdicts for manual
  cases come from a keyword match and need a person to confirm them.
- `doi_check` confirms a DOI exists and matches the claimed title. It does not check that
  the paper says what the model claims.
- Agent loops, tool use and MCP (Oct 12 to Nov 9) are not covered yet. Those need a harness
  that gives the model tools, which is a natural next extension.
