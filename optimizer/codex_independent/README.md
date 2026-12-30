# Independent Codex analysis — 126 games

## Findings
The best independently verified structure found contains 126 distinct six-number tickets, all 60 numbers occurring 12 or 13 times, and no pair of tickets sharing more than two numbers.

| Quantity | Exact result |
|---|---:|
| Draws covered (at least one 4+ hit) | 2,740,140 / 50,063,860 |
| P(any prize) | 5.473289514632% |
| P(quina or sena) | 0.081795530748% |
| P(sena) | 0.000251678556% |
| Pairs of tickets sharing 0 / 1 / 2 numbers | 3633 / 4092 / 150 |
| Distinct number-pairs covered | 1740 of 1770 |
| Proven upper bound for P(any prize) | 5.4760220246% |
| Gap to upper bound | 1,368 draws (0.00273251 percentage points) |

The upper bound is universal, including portfolios with larger ticket overlaps;
it is a bound, not a proof of attainability. The candidate achieves 99.9501%
of that bound. The missing baseline CSV prevents exact comparison to baseline;
its README metrics imply an interval of 5.4328771%–5.4385659%, so the candidate
beats it by 0.0347236–0.0404124 percentage points under a fair draw.
The chance of sena is unchanged.

## Reproduction
Run from the repository root:
```sh
python optimizer/codex_independent/construct.py candidate_neutral.csv
python optimizer/codex_independent/audit.py candidate_neutral.csv
```
The constructor reproduces the neutral algebraic certificate. The final
private relabeling is deliberately not in the public repo. Relabeling cannot
change coverage. The separate search experiments and independent audit are
included for review. The direct annealer achieved E=195; the cyclic construction
achieved E=150. Exhaustive cyclic searches ruled out the complementary Z61
difference family and tested 80 qualifying base pairs modulo 60.
See audit_notes.md for exact verification and mathematical proof.

## Exploratory sharing tie-break
Independently fit a regularized conditional Poisson model of jackpot winner
counts using 2,030 draws with positive revenue, using revenue as exposure and
year as a conditional stratum. Features: birthday count and its squared
deviation, parity imbalance, adjacent pairs, repeated ending digits,
arithmetic triples, multiples of five, sum, range, and individual number
effects. With every fifth draw held out (1,626 train / 404 validation),
all tested regularization levels improved conditional log-likelihood vs
revenue-only, best by 31.54 (lambda 10); the same validation was used to select
lambda, so that figure is exploratory, not a final untouched test. Fit again
on all available positive-revenue draws and searched permutations only.
The private candidate reduced modeled mean relative winner-count score from
0.874225 (1,000 random relabelings) to 0.766169 (~12.36%). This is NOT a
measured reduction in actual prize sharing, and the model pools regular and
special draws; it should be compared against the coordinator's popularity
model. No assumption of physical or historical draw bias was made and
the selection must remain provisional until the coordinator's preregistered
confirmation tests are completed.

## Limits
No global optimality claim. No betting action taken. The 126 distinct games
can optimize lower-tier coverage, not increase jackpot probability compared
with any other 126 distinct six-number games under a fair draw.
