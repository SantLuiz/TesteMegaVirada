# Verification of sets A and B

**The games are valid, and the coverage counts, the "no proven bias" result and the privacy of the games hold.
The sharing figures do not hold as stated.** B probably does share a jackpot with fewer people than A, but
43% is a best case. A realistic figure for B is about **27–36%** (wider range 23–43%), against about
**20–22%** for A (19–23%). A's sharing advantage over the backup set is small and may be zero.

Everything comes from `verify.py` (about 55 s, fixed seeds, own code; the only project code it imports is `score_many`).

## 1. Validity: confirmed

| | Backup | A | B |
|---|---|---|---|
| Distinct, well-formed games | 126 | 126 | 126 |
| Pairs of games sharing 0 / 1 / 2 numbers | 4,195 / 2,968 / 712 | 3,623 / 4,107 / 145 | 4,050 / 2,637 / 1,188 |
| Games also in the backup set | – | 0 | 0 |
| Games using each number | 12–13 | 12–14 | 3–24 |

## 2. Exact counts: confirmed

| Draws with | Backup | A | B |
|---|---|---|---|
| 4+ hits | 2,719,936 (5.4329%) | 2,740,320 (5.4736%) | 2,702,926 (5.3990%) |
| 5+ hits | 40,950 | 40,950 | 40,950 |
| 6 hits | 126 | 126 | 126 |

## 3. Sharing: direction supported, size overstated

**The arithmetic reproduces:** backup 20.2%, A 23.2%, B 43.4% with the project's own assumptions.

**The assumption that fails** is that popularity keeps falling exponentially for the least popular games. Random
quick picks put a minimum under it. I let a share q of all bets be spread evenly over all games, and refitted the
strength of the score as well (draws 1708–3099, project score, a separate level for each price period):

| Winners used | Best q | Improvement over q = 0 (likelihood ratio) | Backup | A | B |
|---|---|---|---|---|---|
| 6 hits | 0.55 | 15.8 | 19.7% | 20.0% | 26.8% |
| 6 hits, no Viradas | 0.50 | 7.8 | 19.8% | 20.3% | 28.2% |
| 5 hits | 0.30 | 27.9 | 19.8% | 21.3% | 33.6% |
| 4 hits | 0.30 | 31.8 | 19.8% | 21.3% | 33.6% |

All three prize tiers reject q = 0, also without the Viradas or without the 20 most popular draws. The highest q
the 6-hit data allow (0.70) gives A 18.7% and B 22.9%.

**A simple model of my own agrees on direction.** It has 60 number effects, fitted to 4-hit prizes of draws
1–2169 only. It gives backup 19.5%, A 20.2%, B 25.4%. It ignores pairs of numbers, so it is a low estimate for B.
On draws 2170–3099, winners divided by the number expected if all games were equally popular:

| Simple score, share of draws | Draws | 6 hits (95% interval) | 5 hits | Model's prediction for 6 |
|---|---|---|---|---|
| Lowest 5% | 47 | 5 / 11 = 0.47 (0.10–0.96) | 0.67 | 0.41 |
| 5–10% | 46 | 2 / 9 = 0.22 (0.00–0.55) | 0.61 | 0.50 |
| 10–20% | 93 | 18 / 25 = 0.71 (0.45–0.98) | 0.71 | 0.58 |
| 20–40% | 186 | 0.69 | 0.78 | 0.72 |
| 40–60% | 186 | 0.75 | 0.86 | 0.93 |
| 60–80% | 186 | 0.72 | 1.04 | 1.17 |
| Highest 20% | 186 | 76 / 62 = 1.22 (0.85–1.73) | 1.47 | 1.60 |

So low scores did have fewer winners. For 5 hits the ratio rises almost steadily. For 6 hits it is noisy and
nearly flat over the middle 70% of draws.

**B lies at the far edge of the evidence.** By project score, 87 of its 126 games fall below the lowest 1% of
past draws, 124 below the lowest 5%, and 1 below every past draw. Its median game is at the 0.5th percentile of
all games. For A the figures are 11, 25 and 0. By my simple score only 4 and 19 of B's games fall below the lowest
1% and 5%, because much of B's low score comes from pairs of numbers. That pair part does predict 6-hit winners
(slope 1.09, likelihood ratio 37.6).

**The floor of −1.9 rests on one draw.** It treats some games as played 0.15 times as often as average.
With floors the data support better:

| Floor on popularity | Backup | A | B |
|---|---|---|---|
| 0.15 (project) | 20.2% | 23.1% | 43.3% |
| 0.57: 6-hit ratio in the 50 lowest-scored draws (6 winners, interval 0.11–1.07) | 19.2% | 20.0% | 26.8% |
| 0.62: the 200 lowest (28 winners, interval 0.36–0.93) | 18.9% | 19.5% | 25.3% |
| 0.90: the 100 lowest (20 winners, interval 0.44–1.46) | 16.7% | 16.3% | 18.9% |

The 0.90 row is unstable: without its largest draw the ratio is 0.73. Sales 30% higher than in 2025 would cut the
project's figures to 16.5%, 19.2% and 37.3%.

**B against A:** B's share is roughly 1.3 to 1.7 times A's, not 1.9. B pays for this with 37,394 fewer
winning draws (−0.075 percentage points, 1.4% fewer prizes of any kind).

## 4. Confirmation: conclusion confirmed

- Statistic recomputed: 3.67 standard deviations above a fair draw. **Exact p = 0.000125**; my 400,000 simulated
  histories gave 0.000135. The file has 0.000110 from its own simulation, which agrees within simulation error.
- Holm recomputed over all 335 hypotheses: identical to the file, smallest 0.0368, none below 0.01.
  With the exact p it is 0.042.
- 80 of the 335 tests could not fire (p fixed at 1) and many others are near-duplicates. Counting only the 255
  live tests gives 0.032, and only the 157 distinct p-values 0.020. It still fails. It would pass only
  in a family of 79 tests or fewer.
- "Treat as fair" is therefore the agreed rule at work, not evidence that the signal is false. It is the result most worth
  retesting on future draws.

## 5. Errors, overclaims and leaks

- **Leaks: none found.** I scanned the 59 file versions in the git history, on every fetched branch,
  including Sol's, and found no private game (`draws.csv` and `solar_daily.csv` were skipped). No private path is tracked. A's games also do not appear as rows of the public structure.
- **Overclaim:** `COORDINATION.md` gives 23% and 43% as single figures. Its note that B leans on the model's least-tested
  end is right but gives no range.
- **B breaks the README's order of goals.** Sharing should decide only "among sets with equally good coverage",
  and B has less coverage than A and than the backup. Choosing B needs the owners' decision.
- **"Leaning towards hot numbers gains about 1%"** holds only for renumbering A's structure. If the exploratory
  estimate were true, 80 games built only from hot numbers would gain about 30% in sena chance. The
  signal is unproven, so this is not a reason to use it. Under that estimate A is at 0.999 and B at 0.990 of the fair chance.
- **Out of date:** `optimizer/report.md` still gives a ceiling of 2,741,700 draws and corrects a README figure (5.4755%) that is no longer
  there; the README now uses 2,741,508. `research/history.md` still says the confirmation has not been run.

## Limits

- q measures how much popularity flattens out. It is not a direct measurement of quick picks.
- The project score was fitted to 4-hit winners from all draws, so the 4-hit test and, less directly, the 5-hit test
  are not independent of it. The 6-hit winners were never used in fitting.
- q and slope were tried on a coarse grid, so the ranges are approximate. The overall 27–36% and 20–22%
  ranges are my reading of the tables, not a formal interval.
- Few jackpots exist at the low end, and none of the data can price famous patterns.
- I did not check Sol's proof of the 2,741,508 ceiling, or the ticket prices, which I took from `popularity.md`.
