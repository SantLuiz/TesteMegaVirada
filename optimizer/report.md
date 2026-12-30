# Coverage: which 126 games give the best chance of a prize?

The best set found wins at least a quadra on **2,740,320 of 50,063,860 draws (5.473649%, 1 in 18.2693)**,
against 2,719,936 (5.432933%, 1 in 18.4063) for the current games. That is 20,384 more draws, or
+0.0407 percentage points. It is not proven optimal: at most 1,380 more draws
(0.0028 points) are possible under the overlap rule. The set is `best_structure.csv`.

## Results (exact counts, no sampling)

| | Current games | Best set | Proven limit |
|---|---|---|---|
| Pairs of games sharing 0 / 1 / 2 numbers | 4,195 / 2,968 / 712 | 3,623 / 4,107 / 145 | at least 120 sharing 2 |
| Pairs sharing 3 or more | 0 | 0 | |
| Draws with 4+ hits | 2,719,936 | 2,740,320 | at most 2,741,700 |
| Chance of 4+ hits | 5.432933% | 5.473649% | 5.476406% |
| Draws with 5+ hits | 40,950 (0.081796%) | 40,950 | 40,950 |
| Draws with 6 hits | 126 (1 in 397,332) | 126 | 126 |

The quina and sena chances are identical and already at their maximum. All the gain is in quadras.

## Why pairs sharing two numbers are what matters

- One game wins on 1 + 324 + 21,465 = 21,790 draws. 126 games give at most 2,745,540.
- Two games with 4+ hits on one draw need 4 + 4 - 6 = 2 shared numbers. If they share exactly
  two, the draw is those two plus two of the other four from each game: 6 x 6 = 36 draws.
- **Triple correction.** Three games can win on one draw only if they pairwise share two numbers
  and those three pairs are disjoint; the draw is then the three pairs together. Four games cannot.
  With N2 pairs sharing two and T such triples, the exact count is **21,790 x 126 - 36 N2 + T**.
  The current games have T = 28, the best set T = 0.
- **Lower bound.** 126 games hold 1,890 number pairs and only 1,770 exist, so N2 is at least 120.
- **The README's 5.4755% ceiling ignores T, so it is slightly too low as a proof.** For games A and B
  sharing two, a third game C takes one of 6 pairs from the rest of A. Two such C with the same pair
  must take disjoint pairs from the rest of B, so at most 2 per choice, 12 in all. Hence T <= 4 N2,
  the loss is at least 32 x 120 = 3,840 draws, and the proven ceiling is 2,741,700.
- For the 5+ chance alone, sharing three numbers would be harmless (it takes four). The rule of
  at most two is kept as instructed.

## How the set was found

1. Annealing under 25 symmetry layouts (cyclic orders 1 to 30) reached N2 = 161 at best among valid
   sets in the final run, and 158 to 159 in longer or polished pilot runs.
2. Two published S(2,6,66) designs (143 blocks, every number pair exactly once) did better. Deleting
   six points, no three in one block, leaves 80 whole games that pairwise share at most one number.
   The other 46 games were annealed for 1,200 deletions, then the best 32 for longer (147), then
   all 126 games were released (146).
3. Annealing the exact loss 36 N2 - T gave 145.

A 66-point transversal design was also tried and reached 160. Base blocks:
[Denniston's design, arXiv:2311.01190](https://arxiv.org/html/2311.01190v4) and
[the order-20 design, arXiv:2507.16009](https://arxiv.org/html/2507.16009v5). The code checks that both
are valid designs.

## Checks

- `score.py` ranks and marks every winning draw. A separate walk over all 50,063,860 draws, and the
  closed form above, gave the same counts for both sets.
- Search time was 13.6 minutes on 4 threads, pilots included; the final run took 10.4. Seeds are fixed.
  Stages can be cut short by the clock, so a slower PC may stop at a different set.
- `progress.log` is the log of the final run. `optimize.py` never replaces a better existing file.

## Limits

- Not every possible set was examined: there are far too many. Whether N2 between 120 and 144 is
  attainable is open here. N2 = 120 would need every number pair covered once or twice, with no gaps.
- The La Jolla table of published coverings could not be reached, so a known 126-game covering that
  would do better has not been ruled out.
- The numbers are only labels for the Coordinator to rearrange. Any relabelling keeps all these counts.
- This assumes a fair draw. The games still lose on about 94.5% of draws.

## Update

Sol has since published a tighter ceiling of 2,741,508 draws, and the README figure discussed above has been corrected.
