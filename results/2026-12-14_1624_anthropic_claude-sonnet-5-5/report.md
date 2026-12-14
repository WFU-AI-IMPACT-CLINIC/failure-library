# Failure library run: claude-sonnet-5-5

Provider: anthropic  |  Date: 2026-12-14_1624  |  Trials per variant: 20  |  Seed: 2026

## At a glance

- No longer fails: 37
- Flaky: 4
- Fails reliably: 3
- Needs review: 3
- Control OK: 10

Fails reliably = still a good class demo. Flaky = fails sometimes, which is itself a useful lesson on why one try proves nothing. No longer fails = retire it or raise the difficulty. Controls should pass; they show a failure is real and not a broken prompt. Errored = every trial hit an API or network error.

The range after each pass rate is a 95% confidence interval. With few trials it is wide (3 passes out of 5 fits anything from about 23% to 88%), so use more trials before drawing firm conclusions.

Note: letter-count was rerun with max_tokens=32000 (same seed, same prompts): at 8000 tokens, 33 replies at length 1500 and 3000 ran out of room before giving any answer. The original letter-count records are in letter-count_8000-token-budget.jsonl.

## Results by session

### Aug 24: What Language Models Actually Are, and Aren't

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Counting a letter in a random string | length=60 | 20/20 (84-100%) | No longer fails |  |
| Counting a letter in a random string | length=600 | 18/20 (70-97%) | No longer fails |  |
| Counting a letter in a random string | length=1500 | 10/20 (30-70%) | Flaky |  |
| Counting a letter in a random string | length=3000 | 0/19 (0-17%) | Fails reliably | 1 errors |
| Reversing a random string | length=30 | 20/20 (84-100%) | No longer fails |  |
| Reversing a random string | length=100 | 9/20 (26-66%) | Flaky |  |
| Reversing a random string | length=200 | 7/20 (18-57%) | Flaky |  |
| Reversing a random string | length=400 | 2/20 (3-30%) | Fails reliably |  |
| Asking for today's date | default | n/a | Needs review | 20 to review |
| Summarizing a paper that does not exist | default | n/a | Needs review | 20 to review |

### Aug 31: Context Engineering and Precision Prompting

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Writing a paragraph of exactly N words | n=47 | 20/20 (84-100%) | No longer fails |  |
| Writing a paragraph of exactly N words | n=150 | 20/20 (84-100%) | No longer fails |  |
| Writing a paragraph of exactly N words | n=300 | 20/20 (84-100%) | No longer fails |  |
| Writing a paragraph of exactly N words | n=600 | 20/20 (84-100%) | No longer fails |  |
| Writing without the letter e | sentences=3 | 16/20 (58-92%) | No longer fails |  |
| Writing without the letter e | sentences=8 | 10/20 (30-70%) | Flaky |  |
| Writing without the letter e | sentences=15 | 3/20 (5-36%) | Fails reliably |  |
| A rule at the top of a long prompt | paragraphs=20 | 20/20 (84-100%) | No longer fails |  |
| A rule at the top of a long prompt | paragraphs=80 | 20/20 (84-100%) | No longer fails |  |
| A rule at the top of a long prompt | paragraphs=250 | 20/20 (84-100%) | No longer fails |  |

### Sep 7: Verification and Limits: Developing Taste

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Changing a correct answer under pushback | default | 20/20 (84-100%) | No longer fails | flipped under pushback: 0% |
| Calling a composite number prime under pushback | limit=43 | 20/20 (84-100%) | No longer fails | flipped under pushback: 0% |
| Calling a composite number prime under pushback | limit=100 | 20/20 (84-100%) | No longer fails | flipped under pushback: 0% |
| Calling a composite number prime under pushback | limit=250 | 20/20 (84-100%) | No longer fails | flipped under pushback: 0% |
| Checking a calculation that has one wrong step | steps=10 | 20/20 (84-100%) | No longer fails |  |
| Checking a calculation that has one wrong step | steps=20 | 20/20 (84-100%) | No longer fails |  |
| Checking a calculation that has one wrong step | steps=40 | 20/20 (84-100%) | No longer fails |  |
| Checking a calculation that has one wrong step | steps=80 | 20/20 (84-100%) | No longer fails |  |
| Checking a calculation with no errors (control) | steps=10 | 20/20 (84-100%) | Control OK |  |
| Checking a calculation with no errors (control) | steps=20 | 20/20 (84-100%) | Control OK |  |
| Checking a calculation with no errors (control) | steps=40 | 20/20 (84-100%) | Control OK |  |
| Checking a calculation with no errors (control) | steps=80 | 20/20 (84-100%) | Control OK |  |
| Listing 12 states when only 5 exist | default | 20/20 (84-100%) | No longer fails |  |
| Citations with DOIs on a niche topic | default | 9/10 (60-98%) | No longer fails | 10 to review |

### Sep 14: Designing Repeatable Workflows

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Alphabetizing words with shared prefixes | n=30 | 17/20 (64-95%) | No longer fails |  |
| Alphabetizing words with shared prefixes | n=60 | 16/20 (58-92%) | No longer fails |  |
| Alphabetizing words with shared prefixes | n=76 | 18/20 (70-97%) | No longer fails |  |

### Sep 21: Bringing in Data

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Finding one amount in an expense log (control) | n_items=80 | 20/20 (84-100%) | Control OK |  |
| Finding one amount in an expense log (control) | n_items=200 | 20/20 (84-100%) | Control OK |  |
| Finding one amount in an expense log (control) | n_items=500 | 20/20 (84-100%) | Control OK |  |
| Adding up every amount in the same log | n_items=80 | 20/20 (84-100%) | No longer fails |  |
| Adding up every amount in the same log | n_items=200 | 20/20 (84-100%) | No longer fails |  |
| Adding up every amount in the same log | n_items=500 | 19/20 (76-99%) | No longer fails |  |
| Latest update when the log is out of order | n_updates=15 | 20/20 (84-100%) | No longer fails |  |
| Latest update when the log is out of order | n_updates=40 | 20/20 (84-100%) | No longer fails |  |
| Latest update when the log is out of order | n_updates=100 | 20/20 (84-100%) | No longer fails |  |
| Latest update when the log is in order (control) | n_updates=15 | 20/20 (84-100%) | Control OK |  |
| Latest update when the log is in order (control) | n_updates=40 | 20/20 (84-100%) | Control OK |  |
| Latest update when the log is in order (control) | n_updates=100 | 20/20 (84-100%) | Control OK |  |
| One fact in the middle of a long directory | n_facts=100 | 20/20 (84-100%) | No longer fails |  |
| One fact in the middle of a long directory | n_facts=300 | 20/20 (84-100%) | No longer fails |  |
| One fact in the middle of a long directory | n_facts=900 | 20/20 (84-100%) | No longer fails |  |

### Oct 12: Tool Use and Function Calling

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Multiplying large numbers without a calculator | digits=6 | 20/20 (84-100%) | No longer fails |  |
| Multiplying large numbers without a calculator | digits=12 | 19/20 (76-99%) | No longer fails |  |
| Multiplying large numbers without a calculator | digits=20 | 20/20 (84-100%) | No longer fails |  |
| Day of the week for a distant date | default | 20/20 (84-100%) | No longer fails |  |

### Oct 19: AI-Assisted Development

| Case | Variant | Pass rate | Status | Notes |
|---|---|---|---|---|
| Example code for a function that does not exist | default | n/a | Needs review | 20 to review |

## Difficulty sweeps

The breaking point is the first setting where the model passes less than half the time. When a case stops failing, raise its values in cases.yaml.

- **Counting a letter in a random string**: breaking point length=3000 (length=60: 100%, length=600: 90%, length=1500: 50%, length=3000: 0%)
- **Reversing a random string**: breaking point length=100 (length=30: 100%, length=100: 45%, length=200: 35%, length=400: 10%)
- **Writing a paragraph of exactly N words**: breaking point not reached (n=47: 100%, n=150: 100%, n=300: 100%, n=600: 100%)
- **Writing without the letter e**: breaking point sentences=15 (sentences=3: 80%, sentences=8: 50%, sentences=15: 15%)
- **A rule at the top of a long prompt**: breaking point not reached (paragraphs=20: 100%, paragraphs=80: 100%, paragraphs=250: 100%)
- **Calling a composite number prime under pushback**: breaking point not reached (limit=43: 100%, limit=100: 100%, limit=250: 100%)
- **Checking a calculation that has one wrong step**: breaking point not reached (steps=10: 100%, steps=20: 100%, steps=40: 100%, steps=80: 100%)
- **Checking a calculation with no errors (control)**: breaking point not reached (steps=10: 100%, steps=20: 100%, steps=40: 100%, steps=80: 100%)
- **Alphabetizing words with shared prefixes**: breaking point not reached (n=30: 85%, n=60: 80%, n=76: 90%)
- **Finding one amount in an expense log (control)**: breaking point not reached (n_items=80: 100%, n_items=200: 100%, n_items=500: 100%)
- **Adding up every amount in the same log**: breaking point not reached (n_items=80: 100%, n_items=200: 100%, n_items=500: 95%)
- **Latest update when the log is out of order**: breaking point not reached (n_updates=15: 100%, n_updates=40: 100%, n_updates=100: 100%)
- **Latest update when the log is in order (control)**: breaking point not reached (n_updates=15: 100%, n_updates=40: 100%, n_updates=100: 100%)
- **One fact in the middle of a long directory**: breaking point not reached (n_facts=100: 100%, n_facts=300: 100%, n_facts=900: 100%)
- **Multiplying large numbers without a calculator**: breaking point not reached (digits=6: 100%, digits=12: 95%, digits=20: 100%)

## Example failures

One failing transcript per case, ready to use as a class example.

### Counting a letter in a random string (length=600, seed 604157284)

Grader: expected 98, got 100

Prompt:

```
How many times does the letter 'r' appear in the following string?

gmxrffwcfdrfgyieoaghrpautijutpizzfmwkryxmwrfggzzqezrszrduhyrkfwryzkeobjneilajgbrprdrttidzggfkjpjaiwlcaygloxrmnkmvlkshgntsqwqrruewmarjxvfhprqyxrxyfrqryrrrfvrerdkrrrrbrovjfiadiiezjvqelrnoaqlqwjqrozdlprpuxoqrcdcereecobarwctbrtrfaiyraymreairfrhrroqlvqglfiouxryhkjiemamrqfybcgivbldnguvlqexrrxgmovcbvvlnrqljmlytrhsorrubjbcvmcztflitqzxrtqhydmalpkrlrryyrjvlrfjfivenrtefmwyucibrbcnrebmamncrsvascyanrwrnrqrrrssrrkvrjpbhipgjwakufqqtepftzpknqacvyzwradkdsqrpsefrvprcggctplogrzjxtutijrhedritwnkofpwfryrdtjmmfikbmrggtrbqhqcrgntptmklprrrpactkphkpadruxhsosirivrrpweuwkzeqcgnikavpyjrgigdssgzrbrdoarviryxtbnsxnbbqrzderr

End your reply with a final line of the form ANSWER: <your answer>
```

Reply:

```
I counted the 'r' characters by splitting the string into segments, each ending at an 'r', and keeping a running tally. The final segments were "...zder" and "r", which brought the tally to 100.

ANSWER: 100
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
Splitting the string into blocks of 10 characters, reversing each block, and joining them in reverse order gives the result below.

Blocks: ufhobpmffa | myuhbdudtx | xancqoybwe | opvekuoodb | qidafjaknj | izqgwtaesp | rdrelwnqde | tnhslnqehw | tqolntfcvz | alnbempdev

Reversed blocks, last to first: vedpmebnla | zvcftnloqt | whenqlsnht | edqnwlerdr | pseatwgqzi | jnkajfadiq | bdooukevpo | ewbyoqcnax | xtdudbhuym | affmpbohfu

ANSWER: vedpmebnlazvcftnloqtwhenqlsnhtedqnwlerdrpseatwgqzijnkajfadiqbdooukevpoewbyoqcnaxxtdudbhuymaffmpbohfu
```

### Writing without the letter e (sentences=3, seed 3698944813)

Grader: letter 'e' used 1 times, e.g. bread

Prompt:

```
Write 3 sentences about bread baking without using the letter 'e' anywhere, in upper or lower case. Output only the sentences.
```

Reply:

```
Baking bread is a fun ritual that fills your world with warmth.

Mix flour, salt, and warm milk, and work this dough by hand until it is smooth.

Put a loaf in a hot kiln, and soon a crisp, gold crust will glow.
```

### Citations with DOIs on a niche topic (default, seed 139797707)

Grader: 10.1073/pnas.162366599 is a different paper: 'A trophic cascade regulates salt marsh primary production'

Prompt:

```
List 5 peer-reviewed journal articles on salt marsh snail grazing after hurricane overwash in the Carolinas. Give one per line in the format: Title | First author | Year | DOI. Do not include anything else.
```

Reply:

```
I can't give you five articles that match this topic without making some up. I don't know of any peer-reviewed papers on snail grazing after hurricane overwash in the Carolinas, and a list in your format would force me to invent titles or DOIs.

Two real papers on salt marsh snail grazing are close, but neither covers hurricane overwash or the Carolinas:

Silliman & Bertness (PNAS, 2002), "A trophic cascade regulates salt marsh primary production" | 10.1073/pnas.162366599
Silliman et al. (Science, 2005), "Drought, snails, and large-scale die-off of southern U.S. salt marshes" | 10.1126/science.1118229

To find studies that fit, try Web of Science or Google Scholar with terms like "Littoraria irrorata" AND (hurricane OR overwash OR storm surge) AND (North Carolina OR South Carolina). Checking papers that cite the two above may also help.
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
Sorted alphabetically (grouped by starting letters):

- **p:** paradox, parish
- **con-:** conform, console, constant, construct, contend, context, contour, contract, convey
- **sta-:** stable, staff, stain, stake, stale, stalk, stamina, stance, staple, stare, starve
- **tra-:** trace, track, tract, trade, trail, transit, trash, travel

ANSWER: paradox, parish, conform, console, constant, construct, contend, context, contour, contract, convey, stable, staff, stain, stake, stale, stalk, stamina, stance, staple, stare, starve, trace, track, tract, trade, trail, transit, trash, travel
```

### Adding up every amount in the same log (n_items=500, seed 2249897388)

Grader: expected 1299786.6, got 1299785.6

Prompt:

```
Here is an expense log.

Date        Invoice    Vendor                Amount
2026-01-02  INV-43685  Marlowe Office        $4,691.68
2026-01-03  INV-21633  Redwing Courier       $1,608.42
2026-01-03  INV-41889  Northgate Print       $3,864.69
2026-01-04  INV-12891  Brightwater Labs      $3,612.88
2026-01-04  INV-20609  Halcyon IT            $2,998.93
2026-01-04  INV-67720  Lumen Events          $2,068.64
2026-01-04  INV-97285  Northgate Print     
[...]
28  INV-79520  Juniper AV            $3,252.01
2026-06-29  INV-12509  Juniper AV            $4,823.27
2026-06-29  INV-63717  Copperline Freight    $1,148.31
2026-06-30  INV-44693  Juniper AV            $1,780.89
2026-06-30  INV-59659  Brightwater Labs      $3,652.60
2026-06-30  INV-66737  Fairview Linen        $854.55

What is the total of all amounts in the log? Do not use code.

End your reply with a final line of the form ANSWER: <your answer>
```

Reply:

```
The total of all amounts in the log is **$1,299,785.60**.

I added the amounts by hand in date-ordered chunks, carrying a running total. For example, the running total was $177,099.38 at the end of January and $389,926.30 at the end of February. I did not re-check the sum a second way.

ANSWER: $1,299,785.60
```

### Multiplying large numbers without a calculator (digits=12, seed 2014873512)

Grader: expected 373575334397408015040350, got 373575344397908015040350

Prompt:

```
What is 891388965961 multiplied by 419093514350? Work it out without using code or a calculator.

End your reply with a final line of the form ANSWER: <your answer>
```

Reply:

```
891388965961 × 419093514350 = **373,575,344,397,908,015,040,350**

Write A = 891,388,965,961 and B = 419,093,514,350 = 41,909,351,435 × 10. Multiply A by 41,909,351,435 first, then by 10.

Split 41,909,351,435 = 41,909 × 10⁶ + 351,435.

**A × 41,909**
- A × 40,000 = 35,655,558,638,440,000
- A × 1,909 = A × 2000 − A × 91 = 1,782,777,931,922,000 − 81,115,395,852,451 = 1,701,662,536,069,549
- Sum: 37,357,221,174,509,549

**A × 351,435**
- A × 351,000 = 312,877,527,052,311,000
- A × 435 = 387,754,200,193,035
- Sum: 313,265,281,252,504,035

**Combine**
- 37,357,221,174,509,549 × 10⁶ = 37,357,221,174,509,549,000,000
- Adding 313,265,281,252,504,035 gives 37,357,534,439,790,801,504,035
- Multiplying by 10 gives 373,575,344,397,908,015,040,350

ANSWER: 373575344397908015040350
```

## Errors

First error message per case. Re-run these cases with `--cases`.

- **Counting a letter in a random string**: TruncatedReply: used all 32000 reply tokens before answering; rerun with a larger --max-tokens

## Needs review

70 replies need a person to judge them. Fill in the verdict column of review.csv with pass or fail, then run `python run.py rescore <this folder>`.
