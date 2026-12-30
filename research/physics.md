# Physics: can any physical influence be used to choose numbers?

**No usable effect was found.** Of 55 hypotheses tested on draws 1–2169, two had p < 0.05 (2.8 expected
by chance) and none survived correction. Treat the draw as fair, unless the confirmation run says otherwise.

The limit of that statement: the data cannot see small differences between balls. A spread of selection
weights up to about 7% (standard deviation between balls) is still compatible with the history.

Reproduce with `.venv/Scripts/python.exe research/physics.py` (fixed seed, 38 s here). Every number below
comes from it unless a source is linked. Draws 2170–3099 were never loaded.

## The machine changed at draw 1140

- Until 2009 there were **two drums of digit balls**: tens 0–5 and units 0–9, with 00 meaning 60. Drawn balls went back in.
- From draw 1140 (31/12/2009) there is **one drum with 60 numbered balls**.
- Sources: [Wikipedia](https://pt.wikipedia.org/wiki/Mega-Sena) and [Intersena](https://www.intersena.com.br/megasena/resultados/2708)
  (the latter seen only as a search summary). Both are secondary and may not be independent. I found no Caixa document.

No "ball 37" existed before draw 1140, so older draws say nothing about today's balls. The eras are therefore
tested separately: 1,030 draws for the current machine, 1,139 for the old one. **This also matters to History:**
number frequencies pooled over all draws mix two machines.

## Part A: size of each influence

Ball: 66 g, 50 mm, solid rubber, according to Caixa
([Itatiaia](https://www.itatiaia.com.br/brasil/brasil-geral/mega-da-virada-bolinhas-do-concurso-especial-de-r-1-bi-sao-mais-leves-caixa-esclarece/)).
Forces are given as a fraction of the ball's weight.

| Influence | Force / weight | Differs between balls? |
|---|---|---|
| Gravity, latitude 2.8°N to 30°S | 1.3e-3 | No |
| Gravity, altitude 0 to 1,100 m | 3.5e-4 | No |
| Lunar / solar tide, maximum | 1.1e-7 / 5e-8 | No |
| Sunlight pressure, full sun (zero indoors) | 1.4e-8 | No |
| Coriolis at 2 m/s | 3.0e-5 | No |
| Air buoyancy; its change for 10% air density | 1.2e-3; 1.2e-4 | Only through ball size |
| Air drag at 2 m/s | 3.4e-3 | Only through ball size |
| 500 nT magnetic storm on rubber | 4e-16 | Negligible |
| Diameter 0.1 mm larger: buoyancy, drag | 7e-6, 1.4e-5 | **Yes** |
| Ink, heaviest minus lightest label (one print) | 5e-5 (about 3 mg) | **Yes, by number** |
| Mass 0.1 g different (illustration only) | 1.5e-3 | **Yes** |
| Static charge: air-breakdown maximum; 1% of that charge | 0.24; 2.4e-5 | **Yes**, but by handling, not by number |

Assumptions, not sourced: 2 m/s ball speed, 20 µm ink film with 2 mm strokes, magnetic gradient of 1 µT/m,
and the 0.1 mm, 0.1 g and 1% charge examples.

**Equal influences cannot favour a number.** Gravity, tides, Coriolis and air act on interchangeable balls. If
two balls are identical, swapping their labels leaves the physics unchanged, so both have the same chance. The
Moon or the Sun could only matter by modulating a difference that already exists between balls. Solar heating
acts through room temperature, which is common to all the balls.

**They do change the result, but unpredictably.** Assuming 10 cm between collisions and 10 collisions a second,
a position error grows about 9 times per collision. The tide's offset of 5e-9 m reaches a ball radius after
about 7 collisions, under a second. Predicting 10 s of mixing would need positions to 1 part in 10^95. This same
sensitivity erases the loading order.

**What remains:** differences in mass, size, surface and charge. Ink is the only one that can be predicted from
the number itself, and it is tiny. Mass and size cannot be known without measuring the balls.

## Part B: tests on draws 1–2169

| Group | Tests | Smallest p |
|---|---|---|
| Current drum, ball differences: frequency, persistence, ink, colour (2) | 5 | 0.24 |
| Current drum, loading and position: trend, edges, first ball, neighbours, extraction order, previous draw | 6 | 0.40 |
| Current drum, solar: Kp, Ap, sunspot, F10.7 × same day, day before, previous 7 days | 12 | 0.13 |
| Current drum, Moon phase, Moon distance, tide strength, season | 4 | **0.047** (tide strength) |
| Current drum, venue type, latitude, region; wear over time | 4 | 0.14 |
| Old drums, unequal digit balls and repeats | 4 | 0.20 |
| Old drums, the same 20 solar, Moon, season, venue and wear tests | 20 | **0.043** (F10.7, day before) |

After Holm correction for 55 tests, every p-value is 1.00. Every hypothesis is listed in `hypotheses_physics.json`.

- **Method:** frequency tests use 6,000 simulated fair histories. Covariate tests shuffle the draws 6,000 times
  and ask whether *any* ball follows the covariate.
- **Ink:** +1.0% frequency per standard deviation of stroke count, standard error 1.2%.
- **Number order:** −0.9% per standard deviation, standard error 1.2%.
- **Persistence:** ball frequencies in the first and second halves of the current era correlate at 0.01 (p = 0.47).
- **Same-day solar values** are not fully known when betting closes, so they could not be used even if they worked.

## How large would a bias have to be?

`s` is the spread (standard deviation of the log) of selection weight between balls. The last two columns multiply
the 1 in 397,332 chance, if all 126 games were built from the most favoured balls.

| s | Detected, one test at 0.05 | Detected, corrected | Gain if the true weights were known | Gain if guessed from past counts |
|---|---|---|---|---|
| 0 | 5% | 0% | 1.00 | 1.00 |
| 2% | 8% | 0% | 1.21 | 1.04 |
| 5% | 36% | 4% | 1.61 | 1.25 |
| 7% | 74% | 25% | 1.93 | 1.48 |
| 10% | 98% | 82% | 2.55 | 1.98 |

- **Minimum detectable (80% power):** s = 7.5% for one test, 9.9% corrected.
- **Upper limit:** s below 7.4% with 95% confidence, from the observed chi-square of 61.0 on 60 balls.
- **One odd ball:** it would need a 26% bias if named in advance, or 39% if searched among 60.
- **Ink or number trend:** 3.4% per standard deviation. **Covariates:** ball responses spread by 6.9% per standard
  deviation, or 9.1% corrected.
- **To raise the chance by 10%:** s = 1.0% with known weights, or 3.2% guessing from past counts.

In terms of mass, assume the log weight changes by `k` times the relative mass difference. `k` is unknown for this
machine; 1 to 10 is my assumption.

| k | Mass spread (SD) detectable here, corrected | Mass spread for +10% with known weights |
|---|---|---|
| 1 | 6.6 g | 0.66 g |
| 3 | 2.2 g | 0.22 g |
| 10 | 0.65 g | 0.07 g |

Ink spans about 0.003 g, over 20 times too small even at k = 10. A Caixa manager said in 2016 that Inmetro weighs
and measures the balls every three months ([BNL Data](https://bnldata.com.br/sorteios-da-caixa-sao-confiaveis-veja-como-e-o-processo-de-auditoria/)).
I found no published tolerance, so the mass spread that Caixa accepts is unknown.

**A small bias could therefore exist and be worth something, but we have no evidence of one and no way to say which
balls it favours.** The gains above are conditional on a bias of that size being real. Concentrating the games on a
few "hot" numbers would also increase overlap and reduce the chance of any prize.

## Limits

- **Not in the data, so not tested:** ball weights and diameters, ball-set and machine IDs, real loading order,
  draw times, humidity, temperature, static charge. If several ball sets are used, their biases would partly cancel
  here and the true limit per set is weaker.
- **Venue:** latitude is that of the state capital, not the actual town. Altitude was not tested. 89 draws have no venue.
- **Moon:** computed with a short series at an assumed 20:00 Brasília time. This is adequate for phase and distance, not
  for the Moon's height in the sky.
- **Colours:** sources disagree. [NSC Total](https://www.nsctotal.com.br/?p=7349148) says colour follows the last digit,
  Wikipedia says the block of ten. Both were tested.
- **Ink** is a stroke count with an assumed leading zero, not a measurement.
- **Tests overlap:** solar measures are strongly correlated, so 55 tests are fewer than 55 independent ones. Holm remains valid.

## For the Coordinator

- `confirm(2170, 3099)` returns one-sided p-values, using the directions in the JSON and per-ball patterns frozen on
  draws 1–2169. It refuses ranges that start at or before 2169.
- The 24 old-drum hypotheses return 1.0, because that machine no longer exists. They still count in the correction.
- I tested it only on synthetic draws: 40 fair histories gave 4.3% of p-values below 0.05 and 1.0% below 0.01, and a
  planted 10% bias was detected.
