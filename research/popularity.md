# Which games do other players choose?

**Answer.** Players' choices are strongly uneven and predictable. Low numbers (above all 13, 5, 7, 3)
are overplayed; 40, 50, 41, 52 and 30 are underplayed. A model fitted only on 4-hit winners predicts
jackpot winners in draws it never saw: the fifth of draws it scored lowest had 0.57 times the winners expected if
all games were equally popular, and the fifth it scored highest had 2.01 times.
Relabelling the current 126 games for low popularity would raise the expected share of a won
jackpot from about 20% to about 25%. It does not change the chance of winning.

All figures come from `popularity.py` (49 s in the last run) unless marked "exploration".

## Method

- **Bets sold.** Revenue / ticket price from concurso 1077. Before that revenue is missing or
  unreliable (concurso 994 is clearly wrong), so it is rebuilt from the 4-hit prize pool
  (`win4 * prize4`), a fixed share of revenue within each period.
- **Eras.** Every era has its own free intercept, so a wrong price cannot bias the popularity
  estimates. As a check, winners / (bets x probability) averages 0.98 to 1.06 in every era for 4 hits.
- **Model.** ln(popularity of a game) = number effects + pair effects. For each draw the code averages
  exp(model) over **all** 21,465 games with exactly four hits and compares that with the
  winners. The fit is negative binomial (variance = m + 0.022 m²) with ridge penalties.
- **From four hits to a full game.** The effects are therefore already on the full-game scale; no
  separate scaling is applied. 5- and 6-hit winners are not used in the fit and test this step.

| From concurso | Price | Source |
|---|---|---|
| 1 / 512 / 984 / 1067 / 1111 | 1.00 / 1.50 / 1.75 / 1.75 / 2.00 | Not sourced. Break points found in the data; prices are the round values that fit |
| 1600 | 2.50 | [Portaria SEAE 46/2014](https://www.normasbrasil.com.br/norma/portaria-46-2014_269237.html), from 11/05/2014 |
| 1708 | 3.50 | [Portaria SEAE 74/2015](https://www.normasbrasil.com.br/norma/portaria-74-2015_283972.html), from 24/05/2015 |
| 2207 | 4.50 | [IstoÉ](https://istoe.com.br/apostas-nas-loterias-ficam-mais-caras-a-partir-de-domingo-confira-novos-precos), from 10/11/2019, first draw 2207 |
| 2588 | 5.00 | [Diário do Nordeste](https://diariodonordeste.verdesmares.com.br/negocios/preco-das-apostas-das-loterias-da-ciaxa-fica-r-050-mais-alto-a-partir-deste-domingo-30-1.3363505), from 30/04/2023 |
| 2886 | 6.00 | [Correio Braziliense](https://www.correiobraziliense.com.br/brasil/2025/07/7191427-mega-sena-e-outras-cinco-loterias-terao-aumento-em-precos-das-apostas.html), from 10/07/2025 |

The step at 984 is uncertain: [Portaria SEAE 51/2008](https://www.normasbrasil.com.br/norma/portaria-51-2008_205199.html),
dated 26/06/2008, lists R$ 1.50. A change in the pool share would look the same. A separate intercept
at 1037 covers a change in the pool share.

## What is supported

Six contiguous blocks of draws, each predicted from the other five. R² is for ln(4-hit winners)
after removing era means.

| Model | R² out of sample |
|---|---|
| Number effects only | 0.695 |
| + slip displacement of each pair (rows apart, columns apart) | 0.780 |
| + pairs of multiples of 10 and of 5 (**final**) | **0.794** (blocks 0.72 to 0.84) |
| Final + sum/spread, + parity, + both 1-31, + both 1-12 | 0.794, 0.794, 0.794, 0.795: not kept |

The number effects already contain the birthday effect (counts of 1-31 and 1-12) and column effects.
Separate birthday terms added nothing (exploration).

**Numbers.** How often games containing the number are played, relative to average
(standard error of the underlying effects about 0.02 on the log scale):

- Most: 13 (1.40), 5 (1.34), 7 (1.33), 3 (1.27), 17 and 9 (1.23), 10 (1.21), 19, 8 and 12 (1.19).
- Least: 40 and 50 (0.71), 41 (0.74), 52 (0.78), 30 (0.80), 31 (0.81), 51 (0.82), 60 (0.83), 58 (0.84).
- Effects fitted on the first and second half of history correlate at 0.97.

**Pairs.** Multiply popularity by exp(effect), on top of the number effects:

| Pair | Effect ± SE |
|---|---|
| Vertical neighbours on the slip (e.g. 14, 24) | -0.20 ± 0.02 |
| Consecutive in a row (14, 15) | -0.16 ± 0.02 |
| Touching diagonally (14, 25) | -0.08 ± 0.02 |
| Diagonal, two apart (14, 36) | +0.15 ± 0.02 |
| Both ends of a row (11, 20) | +0.26 ± 0.04 |
| Opposite corners (1, 60 or 10, 51) | +0.28 ± 0.05 |
| Both multiples of 10 / of 5 | +0.26 ± 0.03 / +0.07 ± 0.02 (a pair of tens gets both) |

People avoid neighbouring numbers and spread their marks over the slip.

## Out-of-sample checks

| Test | Result |
|---|---|
| 4-hit calibration slope (1 = right size) | 1.00 ± 0.01 |
| 5-hit | 0.90 ± 0.02, R² 0.54 |
| 6-hit, a full game | 0.98 ± 0.08, likelihood ratio 163 against "all games equal" |
| Fit on 1-2169, scored on 2170-3099 | 4-hit R² 0.76; 6-hit slope 0.96 ± 0.14 |

| Out-of-fold score, fifths of draws | Jackpot winners / expected if equal | Predicted |
|---|---|---|
| Lowest | 109 / 191 = 0.57 | 0.48 |
| 2 | 122 / 207 = 0.59 | 0.70 |
| 3 | 155 / 220 = 0.70 | 0.87 |
| 4 | 223 / 204 = 1.09 | 1.14 |
| Highest | 392 / 195 = 2.01 | 1.92 |

The least popular games look somewhat less empty than predicted, as expected if part of all bets are random.

## Mega da Virada

17 draws: 31 December 2009 to 2024, and concurso 2955 (drawn 2026-01-01). No difference is established:

- Mean 4-hit residual 0.01 ± 0.04; 4-hit slope 1.11 ± 0.11.
- 6-hit slope 1.33 ± 0.21, a hint that choices are more concentrated. It leans on 2017 and 2018
  (17 and 52 jackpots).
- Extra effect per number from 1 to 31: +0.03 ± 0.03.

The same model is used. With 17 draws, a moderate difference could go unseen.

## What it is worth

Assuming the 2025 Virada's volume (508.7 million bets), if one of our games wins:

| Game | Other winners expected | Expected share of the jackpot |
|---|---|---|
| Average popularity | 10.2 | 17% |
| 5th percentile | 4.3 | 33% |
| 1st percentile | 3.1 | 40% |
| 95th percentile | 20.5 | 10% |

126 games that must cover all 60 numbers cannot all be unpopular. For the overlap structure of
`current_games.csv`, mean relative popularity is 1.01 and the expected share 20.1%
(random relabellings: 19.8%). A short relabelling search reached 0.80 and **25.3%**. That is about
a fifth fewer co-winners and a quarter more money, if a jackpot is won. A longer search may do a little better.

## Limits

- **Famous patterns are not priced.** 4-hit counts keep 63% of a single-number effect, 35% of a pair
  effect, 16% of a triple effect and 4% of a four-number effect. They cannot show how many people play
  1-2-3-4-5-6 or a full line. The score of 55-60 is -1.09 ("unpopular"), which should not be believed.
  **Use `pattern_flags` to exclude such games** before minimising the score; it is a precaution, not an estimate.
- Much stays unexplained at the level of one game: jackpot dispersion is 0.57, so the actual number
  of co-winners will vary widely around the prediction.
- Very low scores (below about -1.9) lie outside the out-of-fold scores of past draws. Treat them as equal to -1.9.
- Features were chosen on the same six blocks that report the R², so it is slightly optimistic. The forward
  test shares this weakness.
- Counts show bets, not people, and mix chosen numbers with random quick picks. No reliable figure for the quick-pick share was found.
- The 2026 Virada's sales are unknown; more bets mean more co-winners for every game.

## Use

`score(game)` and `score_many(n x 6)` return ln(relative popularity), where the mean of exp(score) over all
50,063,860 games is 1. `pattern_flags(n x 6)` returns True for games to avoid. To minimise sharing,
average exp(score) or the expected share over games, not the score itself.
