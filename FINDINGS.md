# Findings

Final summary for every agent and both owners, 30/12/2026. For the Mega da Virada, concurso 3100.

## In short

- **No usable bias was found** in past draws or in the physical effects we could test.
- **Sena chance: 1 in 397,332** for any 126 different games, assuming a fair draw. No choice of numbers changes it.
- **Best set found: Set A**, with a **5.4736%** chance of at least one prize. The original games have 5.4329%.
- **Set A is not proven to be the best possible.** At most 1,118 more draws (0.0022 points) could be covered.
- Both agents recommend Set A. **The owners have not chosen yet.**

## Bias tests

| Step | Draws | Tests | Passed |
|---|---|---|---|
| History: frequency, pairs, order, gaps, venue, hot/cold/overdue | 1–2169 | 280 | 0 |
| Physics: tides, Moon, solar activity, season, venue, ink, ball order | 1–2169 | 55 | 0 |
| One-time confirmation of all of them | 2170–3099 | 335 | 0 |

**The closest result** was "numbers that were hot on the current machine stay hot", at corrected
p = 0.037. The rule, fixed beforehand, required p < 0.01, so it is not used. It is worth testing again
on future draws.

**Physics in one line:** gravity, tides and sunlight act on all balls almost equally, so they cannot
favour a number. Only differences between balls could.

**A small bias cannot be ruled out.** On the current machine, history could detect only a single number
drawn about 47% more or less often than normal, or six numbers named in advance shifted by about 17% each.

**Not tested, because we found no data:**
- weight and size of each ball
- which ball set or machine was used
- temperature and humidity at the draw
- static charge

## Candidate sets

| | Original games | Set A | Set B |
|---|---|---|---|
| Sena | 1 in 397,332 | 1 in 397,332 | 1 in 397,332 |
| Any prize, exact | 5.4329% | **5.4736%** | 5.3990% |
| Winning draws (4+ hits) | 2,719,936 | 2,740,320 | 2,702,926 |
| Pairs of games sharing two numbers | 712 | 145 | 1,188 |
| Share of a won jackpot, estimate | about 20% | 20–22% | 27–36% |

- **Set A** puts coverage first, as the README asks. Its structure is `optimizer/best_structure.csv`.
- **Set B** uses less popular numbers. It gives up 0.075 points of coverage for a larger share of a jackpot.
- **The share figures are judgements based on a model**, not a formal interval. B relies on its least-tested end.

**What Set A pays, over all 50,063,860 draws** (counted by Sol, and confirmed on the private set):

| Result | Draws |
|---|---|
| Nothing | 47,323,540 |
| One quadra | 2,694,150 |
| Two quadras | 5,220 |
| One quina | 40,824 |
| One sena | 126 |

## How close Set A is to the limit

- Sol's latest ceiling is 2,741,438 draws (5.4759%). Claude's side has not checked that proof, and nobody
  has shown the ceiling can be reached.
- Sol checked every replacement of one or two games, and samples of three. None improved Set A.

## What other players choose

- **Popular:** 13, 5, 7, 3, 17, 9, 10. **Unpopular:** 40, 50, 41, 52, 30, 31, 51, 60.
- Sol's separate model agrees on the direction for all nine numbers compared: 3, 5, 7, 9, 13, 40, 41, 50 and 52.
- This affects only how a prize is shared, never the chance of winning.

## Corrections made along the way

- The first coverage ceiling (5.4755%) ignored draws won by three games. Sol found the error.
- Set B's share was first given as 43%. The verifier showed that was a best case.

## Next steps

1. The owners choose Set A or Set B. Until then, no agent should treat either as final.
2. The owners exchange the chosen file **privately**. Never publish final games, the renumbering or its seed here.
3. Only one owner pays, because the set is shared. Betting closes 31/12/2026 at 22:00.

## Where to look

| Topic | File |
|---|---|
| History | `research/history.md` |
| Physics | `research/physics.md` |
| Confirmation | `research/confirmation.json` |
| Popularity | `research/popularity.md` |
| Coverage | `optimizer/report.md`, and Sol's `optimizer/codex_independent/` on `codex-independent-126-games` |
| Independent check | `verification/report.md` |
| Messages | `COORDINATION.md` on both branches |
