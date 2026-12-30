"""Search for 126 games with the fewest pairs of games sharing two numbers.

E = sum over number pairs of C(times covered, 2) = sum over game pairs of C(overlap, 2).
1. Anneal E under 25 cyclic symmetries (a broad check of other structures).
2. Delete six points, no three in a block, from a published S(2,6,66): 80 whole blocks stay,
   pairwise sharing at most one number. Anneal the other 46 games for many deletions, then
   the best ones for longer, then release all 126 games.
3. Anneal the exact loss 36*N2 - T, with overlaps of three or more priced out.
The best valid set is saved, and progress.log updated, every time it improves.

Usage: .venv/Scripts/python.exe optimizer/optimize.py [--minutes 11] [--screen 1200]
"""
import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
V, N = 60, 126


@njit(nogil=True)
def _swap(B, inn, lam, b, j, y):
    """Replace B[b, j] by y; return the change in E."""
    x = B[b, j]
    d = 0
    for t in range(6):
        if t != j:
            z = B[b, t]
            lam[x, z] -= 1
            lam[z, x] -= 1
            d += lam[y, z] - lam[x, z]
            lam[y, z] += 1
            lam[z, y] += 1
    B[b, j] = y
    inn[b, x] = False
    inn[b, y] = True
    return d


@njit(nogil=True)
def anneal(perm, g, orbits, free, iters, t0, t1, seed):
    """Games come in `orbits` blocks of g images under perm, then `free` single games."""
    np.random.seed(seed)
    n = orbits * g + free
    B = np.zeros((n, 6), np.int64)
    inn = np.zeros((n, V), np.bool_)
    lam = np.zeros((V, V), np.int64)
    for u in range(orbits + free):
        first = u * g if u < orbits else orbits * g + u - orbits
        c = np.random.permutation(V)[:6]
        for s in range(g if u < orbits else 1):
            for j in range(6):
                B[first + s, j] = c[j]
                inn[first + s, c[j]] = True
                c[j] = perm[c[j]]
    E = 0
    for b in range(n):
        for i in range(6):
            for j in range(6):
                if i != j:
                    E += lam[B[b, i], B[b, j]]      # each unordered pair is seen twice
        for i in range(6):
            for j in range(6):
                if i != j:
                    lam[B[b, i], B[b, j]] += 1
    E //= 2
    best = E
    bestB = B.copy()
    cool = (t1 / t0) ** (1.0 / iters)
    T = t0
    units = orbits + free
    for it in range(iters):
        T *= cool
        u = np.random.randint(units)
        sym = u < orbits
        first = u * g if sym else orbits * g + u - orbits
        size = g if sym else 1
        j = np.random.randint(6)
        y = np.random.randint(V)
        if inn[first, y]:
            continue
        x0, y0 = B[first, j], y
        d = 0
        for s in range(size):
            d += _swap(B, inn, lam, first + s, j, y)
            y = perm[y]
        if d <= 0 or np.random.random() < np.exp(-d / T):
            E += d
            if E < best:
                best = E
                bestB[:] = B
        else:
            x = x0
            for s in range(size):
                _swap(B, inn, lam, first + s, j, x)
                x = perm[x]
    return best, bestB


@njit(nogil=True)
def anneal_from(B0, frozen, iters, t0, t1, seed):
    """Anneal E from B0 with no symmetry; the first `frozen` games stay as they are."""
    np.random.seed(seed)
    B = B0.copy()
    n = len(B)
    inn = np.zeros((n, V), np.bool_)
    lam = np.zeros((V, V), np.int64)
    E = 0
    for b in range(n):
        for i in range(6):
            inn[b, B[b, i]] = True
            for j in range(i):
                E += lam[B[b, i], B[b, j]]
                lam[B[b, i], B[b, j]] += 1
                lam[B[b, j], B[b, i]] += 1
    best = E
    bestB = B.copy()
    cool = (t1 / t0) ** (1.0 / iters)
    T = t0
    for it in range(iters):
        T *= cool
        b = np.random.randint(frozen, n)
        j = np.random.randint(6)
        y = np.random.randint(V)
        if inn[b, y]:
            continue
        x = B[b, j]
        d = 0
        for t in range(6):
            if t != j:
                d += lam[y, B[b, t]] - lam[x, B[b, t]] + 1
        if d <= 0 or np.random.random() < np.exp(-d / T):
            _swap(B, inn, lam, b, j, y)
            E += d
            if E < best:
                best = E
                bestB[:] = B
    return best, bestB


@njit(nogil=True)
def _pop(x):
    n = 0
    while x:
        x &= x - 1
        n += 1
    return n


@njit(nogil=True)
def _block_loss(M, ov, b, m):
    """Loss from games pairs and triples that involve game b if its mask were m."""
    n = len(M)
    loss = 0
    k = 0
    idx = np.empty(n, np.int64)
    for i in range(n):
        if i == b:
            continue
        c = _pop(M[i] & m)
        if c == 2:
            loss += 36
            idx[k] = i
            k += 1
        elif c > 2:
            loss += 2000 * (c - 2)
    for p in range(k):
        i = idx[p]
        for q in range(p + 1, k):
            h = idx[q]
            if ov[i, h] == 2 and _pop((M[i] & m) | (M[h] & m) | (M[i] & M[h])) == 6:
                loss -= 1
    return loss


@njit(nogil=True)
def polish(B0, iters, t0, t1, seed):
    """Exact-loss annealing: 36*N2 - T, starting from B0."""
    np.random.seed(seed)
    n = len(B0)
    M = np.zeros(n, np.int64)
    for b in range(n):
        for j in range(6):
            M[b] |= 1 << B0[b, j]
    ov = np.zeros((n, n), np.int64)
    for i in range(n):
        for j in range(n):
            ov[i, j] = _pop(M[i] & M[j]) if i != j else 0
    lam = np.zeros((V, V), np.int64)
    for b in range(n):
        for i in range(6):
            for j in range(6):
                if i != j:
                    lam[B0[b, i], B0[b, j]] += 1
    B = B0.copy()
    cur = 0         # loss relative to the start
    best = 0
    bestB = B.copy()
    cool = (t1 / t0) ** (1.0 / iters)
    T = t0
    for it in range(iters):
        T *= cool
        b = np.random.randint(n)
        j = np.random.randint(6)
        y = np.random.randint(V)
        if (M[b] >> y) & 1:
            continue
        x = B[b, j]
        d2 = 0
        for t in range(6):
            if t != j:
                d2 += lam[y, B[b, t]] - lam[x, B[b, t]] + 1
        # draw the acceptance threshold first; the pair count alone rejects most moves
        thr = -T * np.log(np.random.random())
        if 36 * d2 - 60 > thr:
            continue
        m = (M[b] & ~(1 << x)) | (1 << y)
        d = _block_loss(M, ov, b, m) - _block_loss(M, ov, b, M[b])
        if d <= thr:
            cur += d
            for t in range(6):
                if t != j:
                    z = B[b, t]
                    lam[x, z] -= 1
                    lam[z, x] -= 1
                    lam[y, z] += 1
                    lam[z, y] += 1
            B[b, j] = y
            M[b] = m
            for i in range(n):
                if i != b:
                    ov[b, i] = ov[i, b] = _pop(M[i] & m)
            if cur < best:
                best = cur
                bestB[:] = B
    return best, bestB


def measure(B):
    """(N2, number of pairs sharing 3+, T, exact loss) computed from scratch."""
    s = [frozenset(map(int, b)) for b in B]
    adj = {}
    n2 = n3 = 0
    for i, j in combinations(range(len(s)), 2):
        c = s[i] & s[j]
        n2 += len(c) == 2
        n3 += len(c) > 2
        if len(c) == 2:
            adj[i, j] = c
    t = 0
    for (i, j), c in adj.items():
        for k in range(j + 1, len(s)):
            if (i, k) in adj and (j, k) in adj:
                t += len(c | adj[i, k] | adj[j, k]) == 6
    return n2, n3, t, 36 * n2 - t


def cyclic(g, cycles):
    p = np.arange(V)
    for c in range(cycles):
        for s in range(g):
            p[c * g + s] = c * g + (s + 1) % g
    return p


def denniston_66():
    """S(2,6,66) of Denniston, base blocks as printed in arXiv:2311.01190; point 65 is infinity."""
    names = {"0": 0, "1": 13, "2": 26, "a": 39, "b": 52}
    base = ["2_0 5_0 4_1 9_1 0_a 6_a", "1_0 2_0 6_0 12_2 5_b 8_b", "6_1 2_1 12_2 1_2 0_a 5_a",
            "3_1 6_1 5_1 10_0 2_b 11_b", "5_2 6_2 10_0 3_0 0_a 2_a", "9_2 5_2 2_2 4_1 6_b 7_b",
            "7_0 9_0 10_1 1_2 3_a 4_b", "2_a 6_a 5_a 4_b 12_b 10_b", "8_1 1_1 4_2 3_0 9_a 12_b",
            "11_2 3_2 12_0 9_1 1_a 10_b", "0_0 0_1 0_2 0_a 0_b"]
    blocks = set()
    for text in base:
        pts = [q.split("_") for q in text.split()]
        for e in range(13):
            b = [names[o] + (int(v) + e) % 13 for v, o in pts]
            blocks.add(frozenset(b if len(b) == 6 else b + [65]))
    return blocks


def banakh_66():
    """S(2,6,66) with a group of order 20, base blocks as printed in arXiv:2507.16009."""
    base = [[(1, 0), (1, 2), (1, 13), (2, 17), (3, 11), (3, 12)], [(1, 0), (1, 5), (1, 10), (1, 15), (0, 0), (9, 0)],
            [(1, 0), (1, 6), (1, 12), (2, 12), (2, 19), (3, 0)], [(1, 0), (2, 1), (2, 2), (2, 18), (3, 3), (3, 15)],
            [(1, 0), (2, 5), (2, 14), (3, 1), (3, 14), (3, 17)], [(1, 2), (1, 3), (2, 1), (2, 13), (3, 9), (0, 0)],
            [(1, 6), (1, 9), (2, 2), (3, 1), (3, 12), (0, 0)], [(2, 0), (2, 2), (2, 4), (2, 6), (2, 8), (9, 0)],
            [(2, 0), (2, 5), (2, 10), (2, 15), (0, 0), (0, 1)], [(3, 0), (3, 2), (3, 4), (3, 6), (3, 8), (9, 0)],
            [(3, 0), (3, 5), (3, 10), (3, 15), (0, 0), (0, 2)]]

    def act(o, x, y):
        if o == 9:
            return 65
        if o == 0:
            return 60 + (x + y) % 5
        return 20 * (o - 1) + ((x + y) % 10 if (x < 10) == (y < 10) else 10 + (x + y) % 10)

    return {frozenset(act(o, x, y) for o, x in b) for b in base for y in range(20)}


def transversal_66():
    """TD(6,11): the 121 lines (i, a*i + b) over Z11 on six groups of 11 points."""
    return {frozenset(11 * i + (a * i + b) % 11 for i in range(6)) for a in range(11) for b in range(11)}


def design_start(name, kind, seed):
    """Delete six points from a 66-point design. Whole blocks come first (frozen at first),
    then truncated blocks topped up with random numbers, or random games."""
    blocks = {"denniston": denniston_66, "banakh": banakh_66, "transversal": transversal_66}[name]()
    pairs = {p for b in blocks for p in combinations(sorted(b), 2)}
    assert all(len(b) == 6 for b in blocks) and len(pairs) == 15 * len(blocks)
    assert name == "transversal" or len(blocks) == 143
    rng = np.random.default_rng(seed)
    if kind == "block":
        order = sorted(map(sorted, blocks))
        gone = set(order[rng.integers(len(order))])
    else:                       # six points, no three of them in one block
        while True:
            gone = set(rng.permutation(66)[:6].tolist())
            if max(len(gone & b) for b in blocks) <= 2:
                break
    label = {v: i for i, v in enumerate(v for v in range(66) if v not in gone)}
    whole = [sorted(label[v] for v in b) for b in blocks if not b & gone]
    cut = sorted((sorted(label[v] for v in b - gone) for b in blocks if b & gone), key=len, reverse=True)
    whole.sort()
    games = whole + cut[:N - len(whole)]
    while len(games) < N:
        games.append([])
    for g in games:
        while len(g) < 6:
            v = int(rng.integers(V))
            if v not in g:
                g.append(v)
    return np.array(games, np.int64), len(whole)


# (order of the symmetry, cycles of that length; the other numbers are fixed)
SYMMETRIES = [(1, 0), (2, 30), (2, 29), (3, 20), (3, 19), (3, 18), (4, 15), (4, 14), (5, 12),
              (5, 11), (6, 10), (6, 9), (7, 8), (9, 6), (10, 6), (10, 5), (11, 5), (12, 5),
              (13, 4), (14, 4), (15, 4), (18, 3), (20, 3), (21, 2), (30, 2)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=11)
    ap.add_argument("--screen", type=int, default=1200, help="design starts to screen")
    ap.add_argument("--out", default=os.path.join(HERE, "best_structure.csv"))
    ap.add_argument("--log", default=os.path.join(HERE, "progress.log"))
    a = ap.parse_args()
    start = time.time()
    left = lambda: a.minutes * 60 - (time.time() - start)
    record = [10 ** 9]
    log = open(a.log, "w", encoding="utf8", newline="\n")

    def say(text):
        line = f"[{time.time() - start:6.1f}s] {text}"
        print(line, flush=True)
        log.write(line + "\n")
        log.flush()

    def save(B, note):
        """Keep B on disk if it is valid and beats the record; return its loss (invalid = huge)."""
        n2, n3, t, loss = measure(B)
        if n3 or len({tuple(sorted(b)) for b in B.tolist()}) != N:
            return loss + 10 ** 6
        if loss < record[0]:
            record[0] = loss
            rows = sorted(sorted(int(v) + 1 for v in b) for b in B)
            tmp = a.out + ".tmp"
            with open(tmp, "w", newline="\n") as f:
                f.writelines(",".join(map(str, r)) + "\n" for r in rows)
            os.replace(tmp, a.out)
            say(f"SAVED N2={n2} T={t} draws with 4+ hits={21790 * N - loss:,}  ({note})")
        return loss

    if os.path.exists(a.out):       # never replace a better set from an earlier run
        old = np.loadtxt(a.out, delimiter=",", dtype=np.int64) - 1
        n2, n3, t, loss = measure(old)
        if n3 == 0 and len(old) == N:
            record[0] = loss
            say(f"existing file: N2={n2} T={t}")

    def symmetric(job):
        g, c = job
        return anneal(cyclic(g, c), g, N // g, N % g, int(1e8 / g), 0.6 * g ** 0.7, 0.12 * g ** 0.7, 37 * g + c)

    def screen(k):
        name = ("denniston", "banakh")[k % 2]
        B, whole = design_start(name, "general", k)
        E, B = anneal_from(B, whole, 5_000_000, 0.8, 0.12, k)
        return E, k, name, whole, B

    def deepen(job):
        (E0, k, name, whole, B), seed = job
        if left() < 200:
            return None
        E, B = anneal_from(design_start(name, "general", k)[0], whole, 60_000_000, 0.6, 0.1, seed)
        return E, k, name, whole, B

    def release(job):
        (E0, k, name, whole, B), T0, seed = job
        if left() < 110:
            return None
        E, B = anneal_from(B, 0, 100_000_000, T0, 0.1, seed)
        return E, k, name, 0, B

    def exact_polish(job):
        i, B, T0 = job
        return i, polish(B, 30_000_000, T0, 1.5, 9000 + i)[1]

    with ThreadPoolExecutor(4) as ex:
        for (g, c), (E, B) in zip(SYMMETRIES, ex.map(symmetric, SYMMETRIES)):
            n2, n3, t, _ = measure(B)
            say(f"symmetry of order {g} on {c} cycles: E={E} N2={n2} pairs sharing 3+={n3}")
            save(B, f"symmetry {g}x{c}")

        found = []
        for r in ex.map(screen, range(a.screen)):
            found.append(r)
            save(r[4], f"screen {r[2]} seed {r[1]}")
            if len(found) % 200 == 0:
                best = sorted(x[0] for x in found)
                say(f"screened {len(found)} design starts: E best {best[0]}, median {best[len(best) // 2]}")
        found.sort(key=lambda r: r[:2])
        jobs = [(r, 100 * s + 7) for s in range(3) for r in found[:32]]
        pool = found[:32]
        for r in ex.map(deepen, jobs):
            if r:
                pool.append(r)
                save(r[4], f"deepen {r[2]} seed {r[1]}")
        pool.sort(key=lambda r: r[:2])
        say(f"after deepening, best E values: {[r[0] for r in pool[:12]]}")
        jobs = [(r, T0, 11 + i) for i, T0 in enumerate((0.22, 0.28, 0.34)) for r in pool[:8]]
        for r in ex.map(release, jobs):
            if r:
                pool.append(r)
                save(r[4], f"release {r[2]} seed {r[1]}")
        pool.sort(key=lambda r: r[:2])
        say(f"after release, best E values: {[r[0] for r in pool[:12]]}")

        tops, seen = [], set()
        for r in pool:
            key = tuple(sorted(tuple(sorted(b)) for b in r[4].tolist()))
            if key not in seen and len(tops) < 8:
                seen.add(key)
                tops.append([save(r[4], "pool"), r[4]])
        i = 0
        while left() > 40:
            jobs = [(i + q, tops[(i + q) % len(tops)][1], (5.0, 7.0, 9.0, 11.0, 4.0)[(i + q) % 5]) for q in range(4)]
            for q, B in ex.map(exact_polish, jobs):
                loss = save(B, f"exact polish {q}")
                if loss <= tops[q % len(tops)][0]:
                    tops[q % len(tops)] = [loss, B]
            i += 4
        say(f"{i} polish runs; final losses {sorted(x[0] for x in tops)}")
    say(f"finished; best loss {record[0]} draws below the no-overlap ceiling")
    log.close()


if __name__ == "__main__":
    main()
