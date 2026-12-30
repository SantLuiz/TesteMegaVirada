# Structural strengthening: at least 4,102 duplicate winning draws

This proof strengthens audit_refined_4080.md. Let U be the cardinality of
the union of the prize-winning draws of 126 distinct six-number games.
The result is U <= 2,745,540 - 4,102 = 2,741,438.

Use the definitions and proven inequalities of audit_refined_4080.md:
for a family S with maximum game intersection two, let R be the number
of repeated number-pair incidences beyond the first occurrence, E the
number of pairs of games with intersection exactly two, X=E-R, and T
the number of draws covered by three games. Its loss satisfies

    L_S = 36E-T >= max(32E,34R+31X-X^2/2)
    L_S >= 34 min(R,120).

All other definitions are as in that proof.

## Case 1: the maximal family S excludes at least one game

Every game added after S incurs an incremental loss >=34 r_t, where
r_t <= 15 is the number of its unordered pairs that occurred earlier.
We strengthen the estimate for the FIRST game t added after S.

If r_t<=14, the overlapping game v in S guarantees loss >=504,
hence the increment exceeds 34 r_t by >=504-34*14=28.
If t and any game in S share >=4 numbers the overlap alone is >=2394.

Otherwise r_t=15 and the maximality of S guarantees a game v in S
sharing exactly three points with t. Let P be the three-point set
t minus v. Each of the three pairs p of P occurs in an earlier game
U_p in S, because r_t=15. None of these games is v.

* If any selected U_p shares three points with t, use the 3-intersection
  construction from audit_refined_4080.md: it produces >=144 draws
  winning t and U_p but not v. This suffices.
* Otherwise all chosen U_p share exactly two points with t. They are
  distinct because a single game containing two distinct pairs of P
  would share >=3 points with t. For each p, construct 18 draws by
  using all three points of P, one of the three points t shares with
  v, and a two-element subset of U_p minus t. Each such draw wins t
  and U_p without winning v. The 18 draws per p are disjoint across
  distinct p: the games U_p and U_q already share the unique common
  point of distinct p,q, and as they are both in S they share at most
  two points total. Thus U_p minus t and U_q minus t intersect in at
  most one point, and cannot yield the same two-element subset.

So there are >=54 further overlap draws besides the 504 shared with
v. The incremental loss is >=558, which exceeds 34*15=510 by 48.

Consequently the first excluded game adds >=28 beyond its guaranteed
34 r_t loss. All subsequent excluded games add >=34 r_t as before.
If R_S<120, the total repeated-pair incidence identity then gives
L >=34(R_S+sum r_t)+28 >=4080+28=4108.
If R_S>=120, the loss of S is already >=4080 and the first excluded
game contributes >=504.

Either way this case gives L>=4108.

## Case 2: the maximal family S is all 126 games

We have R>=120, E>=R, and X=E-R>=0. If E>=129, loss >=32E>=4128.
For E<=128, we have X<=8. If X>=1, then
31X-X^2/2 >=30.5 and loss >=4080+30.5, hence >=4111 (integer).
If X=0 and R>=121, loss >=34R>=4114.

It remains only to consider R=E=120 and X=0.

All 1,770 unordered number pairs then occur at least once, with exactly
120 appearing twice and the others once. Indeed R=1890-1770, and
X=sum_{p:r_p>=3}C(r_p-1,2)=0 rules out any pair multiplicity above two.

For any number x let d_x count games containing x and g_x be the number
of repeated pairs containing x. The 59 distinct pairs containing x are
all covered, so

    g_x = 5*d_x-59 = 1 mod 5.

Thus g_x>=1, and every g_x above one is >=6. Since sum_x g_x=240,
at most (240-60)/5=36 points have g_x>1. At least 24 have g_x=1.

For a game A, let P_A be the simple graph on its six points whose edges
are the repeated number pairs in A. For x in A write h_{A,x} for its
degree in P_A. Call A partial if P_A contains some but not all 15 edges.
Among its positive-degree points let n_A be their number and l_A the
count of points of degree exactly one.

Every repeated number pair occurs in precisely two games; therefore
sum_{A containing x} h_{A,x} = 2*g_x. A game with all 15 repeated pairs
contributes 5, and a game with zero repeated pairs contributes 0.
For every x, 2*g_x is not divisible by 5, so x must occur with positive
degree in at least one partial game. For every x with g_x=1, exactly
two distinct games have positive degree at x, both equal to one and
both partial. Summing over points gives

    sum_{A partial} n_A >=60+24=84
    sum_{A partial} l_A >=2*24=48.

### Per-game triangle deficit

Let m be the number of repeated pairs in game A. There are 6m directed
potential pairs (p,q) where p is repeated and q is disjoint from p in A.
Let D_A count the cases where q is NOT repeated; none of these can
form a triple-winning draw. For a partial game, we claim D_A>=n_A+l_A.

To check it, the number of unordered pairs of repeated edges that
intersect is sum_x C(h_{A,x},2). Every other unordered pair of repeated
edges is disjoint. Therefore

    D_A = 6m - 2[C(m,2)-sum_x C(h_{A,x},2)]
        = 7m - m*m + sum_x h_{A,x}*(h_{A,x}-1).

D_A is unchanged if P_A is replaced by its complement (it counts cut
edges of the disjoint-pair graph). Put s=min(m,15-m).

For m=1, D_A=6 while n_A+l_A=4. For m=2, n_A+l_A<=8 and D_A>=10.
For m=14, all six points have degree >=4, so n_A+l_A=6 and D_A=6.
For m=13, all six points have degree >=3, so n_A+l_A=6 and D_A>=10.

For 3<=m<=12, we have 3<=s<=7. Applying the displayed formula to the
graph (or its complement) with s edges, use the lower bound on the sum
of h*(h-1) when the six nonnegative integer h sum to 2s. Convexity
makes the sum smallest when the six values differ by at most one.
This gives lower bounds on D_A as follows:

    s       3   4   5   6   7
    D_A    12  16  18  18  20

Every one is >=12>=n_A+l_A. This verifies all partial cases.

### Sum of deficits

Since each repeated pair has multiplicity two, every directed game
edge A->B has at most six candidate third games C, one for each
choice of repeated p in A minus B. Choices whose pair is not repeated
do not yield C, as counted by D_A. Empty or full games have D_A=0.
Consequently, summing over edges as in the earlier proof,

    6T <= 12E - sum_A D_A
       <= 12E - (84+48)
       = 12E-132.

Hence T<=2E-22=218, and L=36E-T>=4320-218=4102.

## Conclusion

All cases give L>=4102. The universal upper bound is therefore

    U <= 2,741,438,
    Pr(at least one prize) <= 2,741,438 / 50,063,860.

This upper bound need not be attainable. It is valid for all 126-game
portfolios and not just those with low intersections.
