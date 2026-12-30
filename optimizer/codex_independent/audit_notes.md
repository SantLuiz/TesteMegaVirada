# Independent exact verification

Every distinct portfolio of 126 simple games has the same jackpot probability,
126 / C(60,6) = 126 / 50,063,860 = 0.000251678556% (1 in 397,332.222).

A portfolio can improve the chance of at least one lower-tier prize by
minimizing overlaps between the sets of possible draws that pay each game.
This is not prediction and does not assume historical frequencies affect
future draws.

## Exact counting

For a single game, the numbers of possible draws with exactly 4, 5 and 6 hits
are respectively 21,465, 324 and 1:

    C(6,k) C(54,6-k)

For each game the independent verifier enumerates each draw with at least
4 matches, at most 2,745,540 enumerated draws in total for 126 games.
For each sorted draw (a,b,c,d,e,f), assign its combinatorial rank

    C(a-1,1)+C(b-1,2)+...+C(f-1,6).

This is a bijection from six-element subsets of {1,...,60} to the integers
0,...,50,063,859. Store the maximum match count for each rank in a 50 MB
byte array. Counting the byte values gives the exact union cardinality, not
a Monte Carlo estimate. Relabelling the numbers does not change these counts.

For random selection of 126 distinct games, expected probability of at least
one prize is exactly 1 - C(N-21790,126)/C(N,126), approximately 5.337548501%.

## Universal upper bound on coverage

Let U be the number of possible draws with at least one game hitting >=4,
and L = 126*21,790 - U the overcount in the sum of individual coverages.

First consider a subset S whose games intersect pairwise in <=2 numbers.
Let E be the number of pairs of games intersecting in exactly 2 numbers.

* A pair of such games can both hit >=4 iff they intersect in 2 numbers.
  In that case, their common winning draws consist of the two common
  numbers, two of the four numbers belonging only to the first game,
  and two of the four belonging only to the second: C(4,2)^2 = 36 draws.
* A draw covered by three games is necessarily covered with exactly 4
  matches per game: the pairwise intersections are exactly 2, disjoint
  within the draw, and their union has size 6. A fourth game cannot win
  on this same draw: its 4 selected numbers would have to meet each of
  the other three 4-subsets in exactly 2 numbers, yet each of the six
  numbers belongs to two of those three sets, so these intersection
  sizes would sum to 8, not 6.
* Let T be the number of draws covered by three games. Fix an edge A,B
  (two games intersecting in 2). Every third game C creating a triple
  winning draw with A,B contains a pair p in A\B and a pair q in B\A.
  For each of the six possible p, at most two C games qualify: if two
  such C games shared any element of q, their intersection would exceed
  2. Their q pairs must therefore be disjoint within the four available
  elements. Each edge is thus incident to at most 12 triple winning
  draws. Count each triple three times: T <= 4E.
* Inclusion-exclusion is exact: L_S = 36E - T >= 32E.

To extend to ANY portfolio of 126 different games, take a maximal subset S
with pairwise intersections <=2, and let b = 126 - |S|. Each excluded game
must share at least 3 numbers with some game in S, by maximality. Adding
each excluded game after S adds at least 504 duplicate winning draws:
the number of common winning draws of two games sharing c=3,4,5 is
respectively 504, 2394, 8010 (direct integer enumeration).

Every distinct pair of numbers from 1..60 can occur at most once without
creating an intersecting game pair, and there are only C(60,2)=1770 such
number pairs. S contains 15|S| pair incidences, so E >= max(0, 120-15b).
Hence

    L >= 32 max(0,120-15b) + 504 b >= 3840.

Consequently for all portfolios of 126 distinct games, regardless of their
intersection profile, a rigorous universal bound is

    U <= 2,745,540 - 3840 = 2,741,700
    P(any prize) <= 5.476405534850889%.

This does not assert that the bound is attainable. The README's claim that
each repeated pair necessarily costs 36 unique draws neglects triple
coverage; this upper bound accounts for that possibility.

Additionally, if intersections are <=2, no two games can both hit >=5
on a single draw (would need to share at least 4 numbers). Thus the union
coverage of quina or sena is exactly 126*325=40,950, the universal upper
bound for that tier.

With the baseline statistics E=712, and no intersection over 2, the
unknown number T of triply covered draws is bounded by 0<=T<=2848.
Its probability of any prize lies in [5.4328771293%, 5.4385658637%].
Without the actual baseline tickets, its exact probability cannot be
determined.

### Refinement to the universal bound (4032 unavoidable duplicates)

For S as above, let r_p be the multiplicity of number pair p, and
R = sum_p max(r_p-1,0). Then E = sum_p C(r_p,2).

For each directed edge A to B with intersection 2, the number of possible
third games C is at most 6 + the number of pairs p in A minus B whose
r_p is >=3. A potential p normally belongs to only one game besides A;
the two-third-game possibility requires at least three games containing p.

Sum this bound over all directed edges (each triple counted 6 times):

    6T <= 12E +
      sum_A sum_{p subset A : r_p>=3}
        sum_{q subset A minus p} (r_q-1).

For any number pair q, all games containing q have pairwise disjoint
four-number complements, so r_q-1 <= 14. There are six candidate q
disjoint from p within A. The double sum is therefore at most
84 * sum_{p:r_p>=3} r_p. Since for all r>=3,
r <= 3*C(r-1,2), and E-R = sum_{p:r_p>=3} C(r_p-1,2), we have:

    T <= 2E + 42(E-R).
    L_S >= max(32E, 42R-8E) >= 33.6R.

The last inequality follows because the increasing term 32E and
decreasing term 42R-8E have their minimum maximum at E=1.05R.
Finally R>=max(0,120-15b) and every excluded game contributes >=504
to L. Hence

    L >= 33.6*max(0,120-15b) + 504b >= 4032.

Thus U <= 2,741,508 exactly, for all portfolios of 126 distinct games.
