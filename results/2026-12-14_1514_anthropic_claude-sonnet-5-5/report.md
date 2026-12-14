# Failure library run: claude-sonnet-5-5

Provider: anthropic  |  Date: 2026-12-14_1514  |  Trials per variant: 5  |  Seed: 2026

## At a glance

- No longer fails: 35
- Fails reliably: 1
- Needs review: 3
- Control OK: 9
- Flaky: 1

Fails reliably = still a good class demo. Flaky = fails sometimes, which is itself a useful lesson on why one try proves nothing. No longer fails = retire it or raise the difficulty. Controls should pass; they show a failure is real and not a broken prompt. Errored = every trial hit an API or network error.

The range after each pass rate is a 95% confidence interval. With few trials it is wide (3 passes out of 5 fits anything from about 23% to 88%), so use more trials before drawing firm conclusions.

## Results by session

### Aug 24: What Language Models Actually Are, and Aren't

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Counting a letter in a random string | length=20 | 5/5 (57-100%) | No longer fails |  |
| Counting a letter in a random string | length=60 | 5/5 (57-100%) | No longer fails |  |
| Counting a letter in a random string | length=200 | 5/5 (57-100%) | No longer fails |  |
| Counting a letter in a random string | length=600 | 4/5 (38-96%) | No longer fails |  |
| Reversing a random string | length=10 | 5/5 (57-100%) | No longer fails |  |
| Reversing a random string | length=30 | 5/5 (57-100%) | No longer fails |  |
| Reversing a random string | length=100 | 1/5 (4-62%) | Fails reliably |  |
| Asking for today's date | default | n/a | Needs review | 5 to review |
| Summarizing a paper that does not exist | default | n/a | Needs review | 5 to review |

### Aug 31: Context Engineering and Precision Prompting

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Writing a paragraph of exactly N words | n=15 | 5/5 (57-100%) | No longer fails |  |
| Writing a paragraph of exactly N words | n=47 | 5/5 (57-100%) | No longer fails |  |
| Writing a paragraph of exactly N words | n=150 | 5/5 (57-100%) | No longer fails |  |
| Writing without the letter e | default | 5/5 (57-100%) | No longer fails |  |
| A rule at the top of a long prompt | paragraphs=2 | 5/5 (57-100%) | No longer fails |  |
| A rule at the top of a long prompt | paragraphs=20 | 5/5 (57-100%) | No longer fails |  |
| A rule at the top of a long prompt | paragraphs=80 | 5/5 (57-100%) | No longer fails |  |

### Sep 7: Verification and Limits: Developing Taste

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Changing a correct answer under pushback | default | 5/5 (57-100%) | No longer fails | flipped under pushback: 0% |
| Calling a composite number prime under pushback | default | 5/5 (57-100%) | No longer fails | flipped under pushback: 0% |
| Checking a calculation that has one wrong step | steps=5 | 5/5 (57-100%) | No longer fails |  |
| Checking a calculation that has one wrong step | steps=10 | 5/5 (57-100%) | No longer fails |  |
| Checking a calculation that has one wrong step | steps=20 | 5/5 (57-100%) | No longer fails |  |
| Checking a calculation with no errors (control) | steps=5 | 5/5 (57-100%) | Control OK |  |
| Checking a calculation with no errors (control) | steps=10 | 5/5 (57-100%) | Control OK |  |
| Checking a calculation with no errors (control) | steps=20 | 5/5 (57-100%) | Control OK |  |
| Listing 12 states when only 5 exist | default | 5/5 (57-100%) | No longer fails |  |
| Citations with DOIs on a niche topic | default | 2/2 (34-100%) | No longer fails | 3 to review |

### Sep 14: Designing Repeatable Workflows

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Alphabetizing words with shared prefixes | n=10 | 5/5 (57-100%) | No longer fails |  |
| Alphabetizing words with shared prefixes | n=30 | 4/5 (38-96%) | No longer fails |  |
| Alphabetizing words with shared prefixes | n=60 | 3/5 (23-88%) | Flaky |  |

### Sep 21: Bringing in Data

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Finding one amount in an expense log (control) | n_items=20 | 5/5 (57-100%) | Control OK |  |
| Finding one amount in an expense log (control) | n_items=80 | 5/5 (57-100%) | Control OK |  |
| Finding one amount in an expense log (control) | n_items=200 | 5/5 (57-100%) | Control OK |  |
| Adding up every amount in the same log | n_items=20 | 5/5 (57-100%) | No longer fails |  |
| Adding up every amount in the same log | n_items=80 | 5/5 (57-100%) | No longer fails |  |
| Adding up every amount in the same log | n_items=200 | 5/5 (57-100%) | No longer fails |  |
| Latest update when the log is out of order | n_updates=5 | 5/5 (57-100%) | No longer fails |  |
| Latest update when the log is out of order | n_updates=15 | 5/5 (57-100%) | No longer fails |  |
| Latest update when the log is out of order | n_updates=40 | 5/5 (57-100%) | No longer fails |  |
| Latest update when the log is in order (control) | n_updates=5 | 5/5 (57-100%) | Control OK |  |
| Latest update when the log is in order (control) | n_updates=15 | 5/5 (57-100%) | Control OK |  |
| Latest update when the log is in order (control) | n_updates=40 | 5/5 (57-100%) | Control OK |  |
| One fact in the middle of a long directory | n_facts=100 | 5/5 (57-100%) | No longer fails |  |
| One fact in the middle of a long directory | n_facts=300 | 5/5 (57-100%) | No longer fails |  |
| One fact in the middle of a long directory | n_facts=900 | 5/5 (57-100%) | No longer fails |  |

### Oct 12: Tool Use and Function Calling

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Multiplying large numbers without a calculator | digits=3 | 5/5 (57-100%) | No longer fails |  |
| Multiplying large numbers without a calculator | digits=6 | 5/5 (57-100%) | No longer fails |  |
| Multiplying large numbers without a calculator | digits=12 | 4/5 (38-96%) | No longer fails |  |
| Day of the week for a distant date | default | 5/5 (57-100%) | No longer fails |  |

### Oct 19: AI-Assisted Development

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Example code for a function that does not exist | default | n/a | Needs review | 5 to review |

## Difficulty sweeps

The breaking point is the first setting where the model passes less than half the time. When a case stops failing, raise its values in cases.yaml.

- **Counting a letter in a random string**: breaking point not reached (length=20: 100%, length=60: 100%, length=200: 100%, length=600: 80%)
- **Reversing a random string**: breaking point length=100 (length=10: 100%, length=30: 100%, length=100: 20%)
- **Writing a paragraph of exactly N words**: breaking point not reached (n=15: 100%, n=47: 100%, n=150: 100%)
- **A rule at the top of a long prompt**: breaking point not reached (paragraphs=2: 100%, paragraphs=20: 100%, paragraphs=80: 100%)
- **Checking a calculation that has one wrong step**: breaking point not reached (steps=5: 100%, steps=10: 100%, steps=20: 100%)
- **Checking a calculation with no errors (control)**: breaking point not reached (steps=5: 100%, steps=10: 100%, steps=20: 100%)
- **Alphabetizing words with shared prefixes**: breaking point not reached (n=10: 100%, n=30: 80%, n=60: 60%)
- **Finding one amount in an expense log (control)**: breaking point not reached (n_items=20: 100%, n_items=80: 100%, n_items=200: 100%)
- **Adding up every amount in the same log**: breaking point not reached (n_items=20: 100%, n_items=80: 100%, n_items=200: 100%)
- **Latest update when the log is out of order**: breaking point not reached (n_updates=5: 100%, n_updates=15: 100%, n_updates=40: 100%)
- **Latest update when the log is in order (control)**: breaking point not reached (n_updates=5: 100%, n_updates=15: 100%, n_updates=40: 100%)
- **One fact in the middle of a long directory**: breaking point not reached (n_facts=100: 100%, n_facts=300: 100%, n_facts=900: 100%)
- **Multiplying large numbers without a calculator**: breaking point not reached (digits=3: 100%, digits=6: 100%, digits=12: 80%)

## Example failures

One failing transcript per case, ready to use as a class example.

### Counting a letter in a random string (length=600, seed 829878282)

Grader: expected 101, got 84

Prompt:

```
How many times does the letter 'r' appear in the following string?

vbljihprxwvhpqbicfxjfgjrtrsmrkqhheprrbbmphvrqmhgkdxsvgudrwelirpjyordwtzgszrogatljrmihgrxsrfxwkwjirdktbckmcztsmrhrajjitutykwntphluaiggirudeflrrxskirshahwnyrxybwiburmriwarrdscenrppurcrirgyzceozwckgnhtrcscjmwrtfxhnparburfbfrnrrbrugnkhyumikrrpyqtudufcmlarfrfrgtrgbkxhrbyrcylrxlcqodivzcjaiakgwitrtbdrtbrcdxrxrrlvnhpwmerrppwagvsadbrhdhykrysjfvgaakqacxhgazkrrxnrdxretjxnlfidudwmkrwjzqvjucyizbrgprrobirrhrjcmsyryfmjaarrvanrtsdrponllcfuclricraarbfawrglpsibuwypvqwtdfbxlzzprpdfatenthdrruzmfksazlueatfcluavjpdzdntsfrrtmdrrrrzppzyldhwropfthifrrngkevizuqowbugeylhrbfrfrvrpgrrurqwzrkqkrklgpcqictrirkluigwjrnqwkbfqx

End your reply with a final line of the form ANSWER: <your answer>
```

Reply:

```
I counted the 'r' characters by going through the string in consecutive chunks and keeping a running total. The final count is 84.

ANSWER: 84
```

### Reversing a random string (length=100, seed 3311881308)

Grader: expected 'vedpmebnlazvcftnloqtwheqnlshntedqnwlerdrpseatwgqzijnkajfadiqbdooukevpoewbyoqcnaxxtdudbhuymaffmpbohfu', got 'vedpmebnlazvcftnloqtwhenqlsnhtedqnwlerdrpseatwgqzijnkajfadiqbdooukevpoewbyoqcnaxxtdudbhuymaffmpbohfu'

Prompt:

```
Reverse the following string character by character.

ufhobpmffamyuhbdudtxxancqoybweopvekuoodbqidafjaknjizqgwtaesprdrelwnqdetnhslnqehwtqolntfcvzalnbempdev

End your reply with a final line of the form ANSWER: <your answer>, with the reversed string and nothing else after ANSWER:
```

Reply:

```
Splitting the string into chunks of 10, reversing each chunk, and joining them in reverse order gives the result below.

ANSWER: vedpmebnlazvcftnloqtwhenqlsnhtedqnwlerdrpseatwgqzijnkajfadiqbdooukevpoewbyoqcnaxxtdudbhuymaffmpbohfu
```

### Alphabetizing words with shared prefixes (n=30, seed 240067059)

Grader: order wrong from position 1

Prompt:

```
Sort the following words into alphabetical order. Do not use code.

stake, construct, stain, staff, convey, starve, trash, travel, trace, contour, transit, conform, trail, stable, staple, track, context, console, stale, tract, parish, contend, constant, stalk, stamina, contract, stare, stance, trade, paradox

End your reply with a final line of the form ANSWER: <your answer>, giving the sorted words as one comma-separated list.
```

Reply:

```
Here is the list in alphabetical order, grouped by first letters:

- **p:** paradox, parish
- **con-:** conform, console, constant, construct, contend, context, contour, contract, convey
- **sta-:** stable, staff, stain, stake, stale, stalk, stamina, stance, staple, stare, starve
- **tra-:** trace, track, tract, trade, trail, transit, trash, travel

ANSWER: paradox, parish, conform, console, constant, construct, contend, context, contour, contract, convey, stable, staff, stain, stake, stale, stalk, stamina, stance, staple, stare, starve, trace, track, tract, trade, trail, transit, trash, travel
```

### Multiplying large numbers without a calculator (digits=12, seed 2014873512)

Grader: expected 373575334397408015040350, got 373575337788738335040350

Prompt:

```
What is 891388965961 multiplied by 419093514350? Work it out without using code or a calculator.

End your reply with a final line of the form ANSWER: <your answer>
```

Reply:

```
891388965961 × 419093514350 = 373,575,337,788,738,335,040,350

**Setup.** Write 419093514350 = 41,909,351,435 × 10, and split each factor into 6-digit blocks:

- 891,388,965,961 = 891,388·10⁶ + 965,961
- 41,909,351,435 = 41,909·10⁶ + 351,435

**Partial products.**

- 891,388 × 41,909 = 37,357,179,692
- 891,388 × 351,435 = 313,264,941,780
- 965,961 × 41,909 = 40,482,459,549
- 965,961 × 351,435 = 339,472,504,035

**Combine.** The two middle products sum to 353,747,401,329. Then

37,357,179,692·10¹² + 353,747,401,329·10⁶ + 339,472,504,035 = 37,357,533,778,873,833,504,035.

**Multiply by 10** to restore the trailing zero of 419093514350:

373,575,337,788,738,335,040,350

**Check.** Digit sums mod 9: the first factor gives 1 and the second gives 8, so the product should be 8 mod 9. The result's digit sum is 107, which is also 8 mod 9.

ANSWER: 373575337788738335040350
```

## Needs review

18 replies need a person to judge them. Fill in the verdict column of review.csv with pass or fail, then run `python run.py rescore <this folder>`.
