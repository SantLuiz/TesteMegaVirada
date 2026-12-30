"""Exact scorer for a set of six-number games drawn from 1-60.

Usage (from the repository root):  .venv/Scripts/python.exe optimizer/score.py path.csv [--no-check]

Main method: list every winning draw of every game, rank each draw as an integer
(combinatorial number system), mark it in a table of C(60,6) entries, count the marks.
Cross-checks: (1) walk all 50,063,860 draws and test each against every game with bitmasks;
(2) closed form  21,790*n - 36*N2 + T, valid when no two games share three or more numbers.
No game is ever printed, so private files can be scored safely.
"""
import os
import sys
from collections import Counter
from itertools import combinations
from math import comb

os.environ.setdefault("NUMBA_NUM_THREADS", "4")
import numpy as np
from numba import njit, prange

TOTAL = comb(60, 6)
BINOM = np.array([[comb(n, k) for k in range(8)] for n in range(61)], dtype=np.int64)


def load(path):
    games = np.loadtxt(path, delimiter=",", dtype=np.int64, ndmin=2)
    if games.shape[1] != 6 or games.min() < 1 or games.max() > 60:
        raise ValueError("expected six numbers from 1 to 60 per line")
    if not (np.diff(games, axis=1) > 0).all():
        raise ValueError("numbers must be ascending and distinct within a game")
    if len({tuple(g) for g in games.tolist()}) != len(games):
        raise ValueError("duplicate games")
    return games


@njit
def _mark(games, binom, table):
    """table[rank] = highest number of hits any game gets on that draw (only 4, 5, 6 stored)."""
    written = 0
    out = np.empty(54, np.int64)
    d = np.empty(6, np.int64)
    for gi in range(games.shape[0]):
        g = games[gi]
        n = 0
        for v in range(1, 61):
            inside = False
            for j in range(6):
                inside |= g[j] == v
            if not inside:
                out[n] = v
                n += 1
        for mask in range(64):
            k = 0
            for j in range(6):
                k += (mask >> j) & 1
            if k < 4:
                continue
            need = 6 - k
            # need = 0, 1 or 2 numbers from outside the game
            lim_a = 54 if need >= 1 else 1
            for a in range(lim_a):
                lo = a + 1 if need == 2 else 0
                hi = 54 if need == 2 else 1
                for b in range(lo, hi):
                    m = 0
                    for j in range(6):
                        if (mask >> j) & 1:
                            d[m] = g[j]
                            m += 1
                    if need >= 1:
                        d[m] = out[a]
                        m += 1
                    if need == 2:
                        d[m] = out[b]
                        m += 1
                    for i in range(1, 6):
                        x = d[i]
                        j = i - 1
                        while j >= 0 and d[j] > x:
                            d[j + 1] = d[j]
                            j -= 1
                        d[j + 1] = x
                    r = 0
                    for i in range(6):
                        r += binom[d[i] - 1, i + 1]
                    if table[r] < k:
                        table[r] = k
                    written += 1
    return written


def exact(games):
    table = np.zeros(TOTAL, np.uint8)
    written = _mark(games, BINOM, table)
    assert written == 21790 * len(games)
    c = np.bincount(table, minlength=7)
    return {"4+": int(c[4] + c[5] + c[6]), "5+": int(c[5] + c[6]), "6": int(c[6])}


@njit
def _pop(x):
    n = 0
    while x:
        x &= x - 1
        n += 1
    return n


@njit(parallel=True)
def _walk(masks):
    """Independent method: visit every draw and test it against every game."""
    n4 = np.zeros((60, 60), np.int64)
    n5 = np.zeros((60, 60), np.int64)
    n6 = np.zeros((60, 60), np.int64)
    ng = len(masks)
    for a in prange(55):
        for b in range(a + 1, 56):
            m2 = (1 << a) | (1 << b)
            live = np.empty(ng, np.int64)
            for c in range(b + 1, 57):
                m3 = m2 | (1 << c)
                nl = 0
                for i in range(ng):     # a game needs at least 1 hit in any 3 drawn balls
                    if masks[i] & m3:
                        live[nl] = masks[i]
                        nl += 1
                for d in range(c + 1, 58):
                    for e in range(d + 1, 59):
                        m5 = m3 | (1 << d) | (1 << e)
                        for f in range(e + 1, 60):
                            m = m5 | (1 << f)
                            best = 0
                            for i in range(nl):
                                h = _pop(live[i] & m)
                                if h > best:
                                    best = h
                            if best >= 4:
                                n4[a, b] += 1
                            if best >= 5:
                                n5[a, b] += 1
                            if best == 6:
                                n6[a, b] += 1
    return n4.sum(), n5.sum(), n6.sum()


def walk(games):
    masks = np.array([sum(1 << (int(v) - 1) for v in g) for g in games], np.int64)
    r = _walk(masks)
    return {"4+": int(r[0]), "5+": int(r[1]), "6": int(r[2])}


def structure(games):
    s = [frozenset(g) for g in games.tolist()]
    overlap = Counter(len(a & b) for a, b in combinations(s, 2))
    adj = {}
    for i, j in combinations(range(len(s)), 2):
        if len(s[i] & s[j]) == 2:
            adj.setdefault(i, {})[j] = s[i] & s[j]
            adj.setdefault(j, {})[i] = s[i] & s[j]
    t = 0
    for i in adj:
        for j in adj[i]:
            if j > i:
                for k in adj[j]:
                    if k > j and k in adj[i]:
                        t += len(adj[i][j] | adj[i][k] | adj[j][k]) == 6
    freq = Counter(v for g in s for v in g)
    lam = Counter(p for g in games.tolist() for p in combinations(g, 2))
    cover = Counter(lam.values())
    cover[0] = 1770 - len(lam)
    return {"overlap": dict(sorted(overlap.items())), "T": t,
            "frequency": dict(sorted(Counter(freq[v] for v in range(1, 61)).items())),
            "pair_cover": dict(sorted(cover.items()))}


def main():
    games = load(sys.argv[1])
    n = len(games)
    st = structure(games)
    ex = exact(games)
    print(f"games: {n}")
    print(f"pairs of games by numbers shared: {st['overlap']}")
    print(f"triples of games one draw can pay together (T): {st['T']}")
    print(f"numbers by how many games use them: {st['frequency']}")
    print(f"number pairs by how many games contain them: {st['pair_cover']}")
    for k, v in ex.items():
        print(f"{k:>2} hits: {v:>9,} of {TOTAL:,} draws = {100 * v / TOTAL:.6f}%  (1 in {TOTAL / v:,.4f})")
    if max(st["overlap"]) <= 2:
        f = 21790 * n - 36 * st["overlap"].get(2, 0) + st["T"]
        print(f"closed form for 4+: {f:,}  {'agrees' if f == ex['4+'] else 'DISAGREES'}")
    if "--no-check" not in sys.argv:
        w = walk(games)
        print(f"full walk over all draws: {w}  {'agrees' if w == ex else 'DISAGREES'}")


if __name__ == "__main__":
    main()
