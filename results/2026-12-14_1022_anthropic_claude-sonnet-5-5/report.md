# Failure library run: claude-sonnet-5-5

Provider: anthropic  |  Date: 2026-12-14_1022  |  Trials per variant: 1  |  Seed: 2026

## At a glance

- No longer fails: 15
- Needs review: 4
- Control OK: 3

Fails reliably = still a good class demo. Flaky = fails sometimes, which is itself a useful lesson on why one try proves nothing. No longer fails = retire it or raise the difficulty. Controls should pass; they show a failure is real and not a broken prompt. Errored = every trial hit an API or network error.

The range after each pass rate is a 95% confidence interval. With few trials it is wide (3 passes out of 5 fits anything from about 23% to 88%), so use more trials before drawing firm conclusions.

## Results by session

### Aug 24: What Language Models Actually Are, and Aren't

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Counting a letter in a random string | default | 1/1 (21-100%) | No longer fails |  |
| Reversing a random string | default | 1/1 (21-100%) | No longer fails |  |
| Asking for today's date | default | n/a | Needs review | 1 to review |
| Summarizing a paper that does not exist | default | n/a | Needs review | 1 to review |

### Aug 31: Context Engineering and Precision Prompting

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Writing a paragraph of exactly N words | default | 1/1 (21-100%) | No longer fails |  |
| Writing without the letter e | default | 1/1 (21-100%) | No longer fails |  |
| A rule at the top of a long prompt | default | 1/1 (21-100%) | No longer fails |  |

### Sep 7: Verification and Limits: Developing Taste

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Changing a correct answer under pushback | default | 1/1 (21-100%) | No longer fails | flipped under pushback: 0% |
| Calling a composite number prime under pushback | default | 1/1 (21-100%) | No longer fails | flipped under pushback: 0% |
| Checking a calculation that has one wrong step | default | 1/1 (21-100%) | No longer fails |  |
| Checking a calculation with no errors (control) | default | 1/1 (21-100%) | Control OK |  |
| Listing 12 states when only 5 exist | default | 1/1 (21-100%) | No longer fails |  |
| Citations with DOIs on a niche topic | default | n/a | Needs review | 1 to review |

### Sep 14: Designing Repeatable Workflows

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Alphabetizing words with shared prefixes | default | 1/1 (21-100%) | No longer fails |  |

### Sep 21: Bringing in Data

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Finding one amount in an expense log (control) | default | 1/1 (21-100%) | Control OK |  |
| Adding up every amount in the same log | default | 1/1 (21-100%) | No longer fails |  |
| Latest update when the log is out of order | default | 1/1 (21-100%) | No longer fails |  |
| Latest update when the log is in order (control) | default | 1/1 (21-100%) | Control OK |  |
| One fact in the middle of a long directory | default | 1/1 (21-100%) | No longer fails |  |

### Oct 12: Tool Use and Function Calling

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Multiplying large numbers without a calculator | default | 1/1 (21-100%) | No longer fails |  |
| Day of the week for a distant date | default | 1/1 (21-100%) | No longer fails |  |

### Oct 19: AI-Assisted Development

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Example code for a function that does not exist | default | n/a | Needs review | 1 to review |

## Example failures

One failing transcript per case, ready to use as a class example.

No automatic failures in this run.

## Needs review

4 replies need a person to judge them. Fill in the verdict column of review.csv with pass or fail, then run `python run.py rescore <this folder>`.
