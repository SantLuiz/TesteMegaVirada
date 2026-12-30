# History: do past draws show a usable bias?

**No.** In draws 1–2169, none of 280 tests survives correction for multiple testing, and no "hot",
"cold" or "overdue" betting rule beats random choice once we allow for having tried 15 of them.
On this evidence the draw should be treated as fair. That is not proof that it is fair: a small
bias would be invisible in this much data.

Draws 2170–3099 were not loaded or looked at. Everything below comes from draws 1–2169.

## What was tested

| Group | Draws | Tests |
|---|---|---|
| Whole discovery range | 1–2169 | 119 |
| Old machine (reported: two drums of digit balls) | 1–1139 | 50 |
| Current machine (reported: one drum of 60 balls) | 1140–2169 | 110 |
| Number frequencies compared between the two machines | 1–2169 | 1 |
| **Total** | | **280** |

**The machine split was added after the 119 whole-range results had been seen**, when the
Coordinator passed on the reported change at draw 1140. That report rests on secondary sources and
is not confirmed by Caixa. All 161 added tests count in the correction. The per-machine group leaves
out the venue tests, and the old machine also leaves out the 60 single-number tests.

An earlier change, also after a first look, replaced a general "some lag repeats" test with one that
names the strongest lag (47 draws), so that it can be confirmed. Its discovery p still covers all 50 lags.

The tests cover:

- frequency of each number, first ball, last ball and draw position
- pairs and consecutive numbers
- repeats from earlier draws, and neighbours of the previous draw's numbers
- gaps and overdue numbers
- drift by era and differences by venue
- sums, odd/even, low/high, and tens and units digits

The complete list is in `hypotheses_history.json`.

## Results

| | Found | Expected if fair |
|---|---|---|
| Tests with p < 0.05 before correction | 19 | about 14 |
| Tests surviving Holm at 5% | 0 | 0 |
| Tests surviving Benjamini-Hochberg at 5% | 0 | 0 |

Many tests overlap (number 26 being cold also feeds the "cold six" test, for example), so the 19 are
not 19 separate signals. The smallest p-values were:

| Test | Observed | Fair | p | p after Holm |
|---|---|---|---|---|
| Number 10 is hot, current machine | 133 | 103 | 0.0031 | 0.86 |
| Number 26 is cold, all draws | 178 | 216.9 | 0.0049 | 1 |
| Frequencies change between five eras, current machine | 269.3 | 216.2 | 0.0056 | 1 |
| Six most drawn in the last 50 draws, all draws | 1,071 hits | 1,001.4 | 0.0085 | 1 |

Main overall tests:

| Test | All draws | Old machine | Current machine |
|---|---|---|---|
| All 60 frequencies equal | p = 0.19 | 0.17 | 0.23 |
| First ball uniform | 0.32 | 0.93 | 0.18 |
| Number unrelated to draw position | 0.92 | 1.00 | 0.86 |
| All 1,770 pairs equal | 0.35 | 0.49 | 0.51 |
| Repeats from the previous draw | 0.27 | 0.19 | 0.87 |
| Gaps between appearances | 0.60 | 0.46 | 0.75 |
| Hot numbers in the first half stay hot in the second | 0.48 | 0.10 | 0.46 |
| Mean sum is 183 | 0.89 | 0.62 | 0.45 |
| Half the numbers are odd | 0.35 | 0.43 | 0.028 |
| Half the numbers are low (1–30) | 0.56 | 0.31 | 0.82 |

- **Venue:** 1,757 truck draws, 252 in auditoriums or TV studios, 71 at Espaço Loterias and 89 with
  no location. Frequencies do not differ reliably between venue types (p = 0.14). Auditoriums and
  studios alone give p = 0.019, which does not survive correction. Same-city draws show no extra
  overlap (p = 0.45).
- **Machines:** number frequencies do not differ significantly between them (p = 0.23).

## Backtest

Before each draw from 501 on, each rule picks six numbers using earlier draws only. A fair draw
gives 0.6 hits per game: 1,001 hits in 1,669 bets, with a 95% range of 945 to 1,058.

| Rule, by look-back in draws | 10 | 25 | 50 | 100 | 250 | 500 | all |
|---|---|---|---|---|---|---|---|
| Hot (most drawn) | 1,008 | 1,008 | **1,071** | 1,035 | 1,001 | 980 | 981 |
| Cold (least drawn) | 962 | 968 | 960 | 988 | 952 | 991 | 976 |

Overdue (longest absent) scored 956, and one simulated random player scored 988.

"Hot over 50 draws" is 7% above random (p = 0.0085 alone). It is the best of 15 rules, and 12% of
simulated fair histories have a best rule at least that good. It never got four or more hits. When
the rules use only the current machine's draws, it is 6% above random (338 hits against 318 in 530
bets, p = 0.11), and 80% of fair histories have a best rule at least that good.

## What these data could detect

Bias here means a relative change in how often a number is drawn: +10% means 11% of draws, not 10%.
Each figure is the smallest bias caught 80% of the time.

| | All 2,169 draws | Current machine, 1,030 draws | Acceptance rule, 930 draws |
|---|---|---|---|
| One number, no correction | 19% | 28% | – |
| One number, corrected for 280 tests | 31% | 47% | 51% |
| Six numbers named in advance, corrected | 11% each | 17% each | 19% each |

The acceptance column corrects for History's 280 tests only. Physics' tests raise it a little:
with 560 tests in total, the one-number figure would be 54%.

There is no single "smallest bias that matters", so here are three yardsticks for one game whose six
numbers are all equally biased:

| Gain | Bias needed on all six | Draws needed to detect it in one number |
|---|---|---|
| +0.74% chance of 4+ hits (equal to the 0.04-point coverage gap in the README) | 0.18% | about 61 million |
| +10% chance of the sena | 1.5% | about 885,000 |
| Double the chance of the sena | 11% | about 15,000 |

So **a bias large enough to matter could exist without being visible here.** If every ball had its own
random weight, these data would reject a typical spread above roughly 5.5% over all draws, or roughly
8% for the current machine alone (one-sided 95%). In that model, with a 5.5% spread, a single game of
the six most drawn numbers would have about 1.5 times the fair chance of the sena. That is an upper
limit, not an estimate: the data fit zero spread well, where the same game gains nothing.

## Limits

- The test for "all frequencies equal" is much more sensitive than the single-number tests, but it
  does not say which numbers to choose.
- Ball sets, ball weights and draw times are not in the data. A bias tied to one ball set would be
  diluted if sets were rotated.
- Venue names were normalised, and four misspelt cities were merged by hand. Other errors may remain.
- The per-machine backtests have few bets: 639 on the old machine and 530 on the current one.

## For the Coordinator

- `confirm(2170, 3099)` uses directions, numbers, pairs and sets frozen from draws 1–2169. It has
  **not** been run. It was checked on simulated draws: fair ones gave p < 0.05 in 5.2% of tests, and
  six numbers planted with 1.4 times the normal weight were caught.
- The 50 `M1_` tests and `MACHINE_CHI2` return 1.0 on 2170–3099, because the old machine has no draws
  there. Venue tests with no draws of that type also return 1.0.
- Several `M2_` tests repeat their whole-range version on 2170–3099, because both then see the same
  draws. Counting both is conservative.
- Simulated p-values cannot go below 0.00001. The run took 33 to 79 seconds in trials.
- Do not call `confirm` on a range inside 1–2169 as evidence. The choices came from those draws.

To reproduce: `.venv/Scripts/python.exe research/history.py`. It uses a fixed seed and four threads. It takes about
25 seconds, or 80 the first time while it compiles. `--selftest` repeats the check on simulated
draws and takes about three minutes.

## Update: confirmation run

The confirmation on draws 2170–3099 was run once, after this report was written. None of the 335
hypotheses passed the rule. See `confirmation.json`.
