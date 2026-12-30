# Refined universal upper bound: at least 4,080 duplicates

For every portfolio of 126 **distinct** six-number games on 60 numbers,
let U be the number of six-number draws that give a prize (at least four
matches) on at least one game. Then

    U <= 126*21790 - 4080 = 2,741,460
    P(at least one prize) <= 2,741,460 / 50,063,860.

This is a rigorous upper bound, not a statement that it is achievable.

## Definitions and exact two-game intersection counts

Write W(A) for the 21,790 winning draws of game A. For distinct games A,B
with c common elements, count the draws in W(A) intersect W(B) by
partitioning the universe into A intersect B, A\B, B\A, and the complement of
A union B, whose sizes are c,6-c,6-c,48+c.

The exact count is the sum of

    C(c,i)*C(6-c,j)*C(6-c,k)*C(48+c,l)

over nonnegative integers with i+j+k+l=6, i+j>=4, and i+k>=4. This gives
counts 0,0,36,504,2394,8010 for c=0,1,2,3,4,5 respectively. A game added
to any existing portfolio increases the loss (individual winning-draw
count minus union count) by exactly the size of the intersection of its
winning draws with the existing union.

## 1. Subsets with maximum intersection two

Take any family S of games with pairwise intersections at most two.
Let r_p be the number of games containing the unordered number-pair p.
Define

    R = sum_p max(r_p-1,0)
    E = sum_p C(r_p,2)
    X = E - R = sum_{p:r_p>=3} C(r_p-1,2).

Here E is exactly the number of intersecting pairs of games (their common
intersection is exactly two if they intersect in at least two). A draw can
win at most three games in S. To prove this, observe that if two games
win, both must match exactly four numbers of the draw and their
intersection on the draw is exactly two. If three games win, their three
matched four-sets have pairwise intersection sizes two, and their union
is a subset of the six-number draw. Inclusion-exclusion forces triple
intersection zero and union size six. Consequently each of the six draw
numbers belongs to exactly two of those three matched sets. A fourth
matched four-set would intersect the other three in exactly two numbers
each, a sum of six, while by the preceding observation its four
numbers would have total intersection multiplicity eight. Contradiction.

Let T count triply covered draws. Exact inclusion-exclusion gives

    L_S = 36E - T.

For a directed intersecting edge A->B, any third game C that wins on a
draw with both A and B must contain pair p from A\B and pair q from
B\A. The common draw is uniquely determined by these three distinct
pair intersections. For each of the six possible p, there is at most
one possible C if r_p=2, and at most two possible C if r_p>=3. The latter
follows because any two such C games already share p, so their q pairs
must be disjoint within the four elements B\A. There are zero possible
C if r_p=1.

Therefore each directed edge contributes at most 12 triple-winning draws.
Summing over the 2E directed edges counts each T six times, giving

    T <= 4E.

More sharply, each directed edge A->B contributes at most
6 + #{p subset A\B with r_p>=3}. Summing the second term over directed
edges grouped by A and their shared number-pair q gives

    6T <= 12E + sum_A sum_{p subset A:r_p>=3}
                        sum_{q subset A\p}(r_q-1).

The innermost sum is bounded above by 6+X: there are six candidate q and
r_q-1 <= 1+max(r_q-2,0), while max(r_q-2,0) <= C(r_q-1,2)
for r_q>=3 and is zero otherwise. Furthermore

    sum_{p:r_p>=3}r_p <= 3X,

because r <= 3*C(r-1,2) for every integer r>=3. Therefore

    6T <= 12E + 3X(6+X)
    T <= 2E+3X+X^2/2
    L_S >= max(32E,34R+31X-X^2/2).

In particular,

    L_S >= 34 min(R,120).

To check all cases, if R<=120 and X>=R/16, then
32E=32(R+X)>=34R. Otherwise X<R/16<=7.5, so
31X-X^2/2>=0, and the second bound gives L_S>=34R.
If R>=120 and E>=127.5, 32E>=4080. Otherwise X=E-R<=7.5,
so the second bound gives L_S>=34R>=4080.

## 2. Arbitrary portfolios, including higher intersections

Choose an inclusion-maximal subfamily S of the 126 games whose pairwise
intersections are at most two. Add the other games in any order. Each
added game t has a prior game v in S sharing at least three numbers,
otherwise S was not maximal.

Let r_t be the number of unordered pairs in t that also occurred in
at least one earlier game. Clearly 0<=r_t<=15. The extra loss caused
by adding t is at least |W(t) intersect W(v)|>=504. If r_t<=14 this
is at least 34r_t.

When r_t=15, we must show the extra loss is at least 510. If t and any
prior game share at least four numbers, their pair overlap alone is
at least 2394. Otherwise t and v share exactly three numbers. Let p
be a pair from t\v, and let U be any earlier game containing p,
which exists by r_t=15. U differs from v.

* If t and U intersect in exactly two numbers, construct draws from p,
  the remaining element of t\v, one of the three common elements
  t intersect v, and two elements of U\t. These are 3*C(4,2)=18 distinct draws.
  They win t and U and fail v, since at most one of the four t elements
  belongs to v and at most two U\t elements can belong to v. So
  the 504 draws shared with v are disjoint from at least 18 others.
* If t and U intersect in exactly three numbers, use p, the third common
  element, and one further t-element chosen so that the four t-elements
  include at most one v-element. This is possible: if the third common
  element is in v, use the one available point of t\v outside p; if
  not, use one point from t intersect v. Choose one element from U\t (three
  choices) and one element from outside t union U union v (at least 48 choices,
  since each of U and v intersects t in exactly three elements).
  All these draws win t and U without winning v (at most two v hits).
  At least 18 distinct additional draws suffice.
* If t and U share at least four numbers, the already stated overlap
  of at least 2394 applies.

Thus r_t=15 entails a loss increment at least 522, larger than 510.
In every case the loss increment is at least 34r_t.

## 3. Final universal bound

For all 126 games, the total repeated-pair incidence count R_total is

    126*C(6,2) - (# distinct pairs)
    >= 1890 - C(60,2) = 120.

Sequentially adding the games to S makes

    R_total = R_S + sum_t r_t.

If R_S>=120, its own loss alone is at least 4080. If R_S<120,
the full loss is at least

    34R_S + sum_t 34r_t = 34R_total >= 4080.

Subtract this from 126*21790=2,745,540 to obtain the stated upper bound
2,741,460. The proof controls arbitrary intersection profiles and
higher-order overlaps without relying on numerical simulation.
