"""Estimate which Mega-Sena games other players choose, from winner counts.
Run from the repo root: .venv/Scripts/python.exe research/popularity.py
Writes research/popularity_model.json and prints every figure used in popularity.md."""
import csv
import json
import os
import sys
import time
for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "4")
from math import comb
import numba as nb
import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import popularity_model as pm  # noqa: E402

nb.set_num_threads(min(4, nb.config.NUMBA_NUM_THREADS))
T0 = time.time()
TOT = comb(60, 6)
Q = {4: 15 * comb(54, 2) / TOT, 5: 6 * 54 / TOT, 6: 1 / TOT}   # chance of exactly k hits

# ---------------------------------------------------------------- data and bets sold
R = list(csv.DictReader(open(os.path.join(HERE, "..", "data", "draws.csv"), encoding="utf-8")))
col = lambda k: np.array([float(r[k] or 0) for r in R])
rev, prize4 = col("revenue"), col("prize4")
WIN = {k: col(f"win{k}") for k in (4, 5, 6)}
D = np.sort(np.array([[int(r[f"o{k}"]) for k in range(1, 7)] for r in R]), 1) - 1
DATE = [r["date"] for r in R]
n = len(D)
C = np.arange(1, n + 1)
# (first concurso, price, 4-hit pool / revenue used where revenue is missing or unreliable)
ERAS = [(1, 1.00, .0735), (512, 1.50, .0614), (984, 1.75, .0614), (1037, 1.75, .0585),
        (1067, 1.75, .0836), (1111, 2.00, None), (1600, 2.50, None), (1708, 3.50, None),
        (2207, 4.50, None), (2588, 5.00, None), (2886, 6.00, None)]
START = [e[0] for e in ERAS]
era = np.searchsorted(START, C, side="right") - 1
frac = np.array([e[2] or np.nan for e in ERAS])[era]
use_rev = (rev > 0) & (C >= 1077)
BETS = np.where(use_rev, rev, WIN[4] * prize4 / frac) / np.array([e[1] for e in ERAS])[era]
assert np.isfinite(BETS).all()
OFF = {k: np.log(BETS * Q[k]) for k in Q}
NE = len(ERAS)
Z = np.eye(NE)[era]

DISP = pm.displacement_index()
TABLES = pm.pair_tables()
EXTRA = ["mult10", "mult5"]       # kept; the other tables are tested and rejected below
ALPHA = .022     # negative binomial dispersion of 4-hit counts, checked below


@nb.njit(parallel=True, fastmath=True)
def hits(D, k, a, B, disp, T):
    """For each draw: mean of exp(g) over every game with exactly k hits, and its log-gradient."""
    n, m = len(D), len(T)
    mu, P, F = np.zeros(n), np.zeros((n, 60)), np.zeros((n, 60 + m))
    ea, eB = np.exp(a), np.exp(B)
    subs = np.array([s for s in range(64) if sum([(s >> t) & 1 for t in range(6)]) == k])
    for x in nb.prange(n):
        ind = np.zeros(60, nb.boolean)
        ind[D[x]] = True
        oth = np.empty(54, np.int64)
        u = 0
        for v in range(60):
            if not ind[v]:
                oth[u] = v
                u += 1
        O = np.zeros((60, 60))
        S, h, t = np.empty(k, np.int64), np.empty(54), np.empty(54)
        tot = 0.
        for s in subs:
            u = 0
            for v in range(6):
                if (s >> v) & 1:
                    S[u] = D[x, v]
                    u += 1
            g = 1.
            for v in range(k):
                g *= ea[S[v]]
                for w in range(v):
                    g *= eB[S[v], S[w]]
            sw = g if k == 6 else 0.
            if k < 6:
                for v in range(54):
                    y = g * ea[oth[v]] if k == 5 else ea[oth[v]]
                    for w in range(k):
                        y *= eB[oth[v], S[w]]
                    h[v] = y
                    t[v] = y if k == 5 else 0.
                    if k == 5:
                        sw += y
                if k == 4:
                    for v in range(54):
                        jv, hv = oth[v], g * h[v]
                        for w in range(v):
                            y = hv * h[w] * eB[jv, oth[w]]
                            sw += y
                            t[v] += y
                            t[w] += y
                            O[jv, oth[w]] += y
                for v in range(54):
                    P[x, oth[v]] += t[v]
                    for w in range(k):
                        O[oth[v], S[w]] += t[v]
            tot += sw
            for v in range(k):
                P[x, S[v]] += sw
                for w in range(v):
                    O[S[v], S[w]] += sw
        for v in range(60):
            for w in range(60):
                o = O[v, w]
                if o != 0.:
                    F[x, disp[v, w]] += o / tot
                    for j in range(m):
                        F[x, 60 + j] += T[j, v, w] * o / tot
        P[x] /= tot
        mu[x] = tot / (len(subs) * (1431. if k == 4 else 54. if k == 5 else 1.))
    return mu, P, F


@nb.njit(parallel=True, fastmath=True)
def all_games(a, B, bins, lo, hi):
    """Exact mean of exp(g) and histogram of g over all 50,063,860 games."""
    H, S = np.zeros((60, bins)), np.zeros(60)
    for i in nb.prange(60):
        for j in range(i + 1, 60):
            g2 = a[i] + a[j] + B[i, j]
            for k in range(j + 1, 60):
                g3 = g2 + a[k] + B[i, k] + B[j, k]
                for l in range(k + 1, 60):
                    g4 = g3 + a[l] + B[i, l] + B[j, l] + B[k, l]
                    for m in range(l + 1, 60):
                        g5 = g4 + a[m] + B[i, m] + B[j, m] + B[k, m] + B[l, m]
                        for o in range(m + 1, 60):
                            g = g5 + a[o] + B[i, o] + B[j, o] + B[k, o] + B[l, o] + B[m, o]
                            S[i] += np.exp(g)
                            H[i, min(bins - 1, max(0, int((g - lo) / (hi - lo) * bins)))] += 1
    return S.sum(), H.sum(0)


def unpack(th, disp_on, extra):
    p = 60 + (60 if disp_on else 0)
    return th[:60], pm.pair_matrix(th[60:120] if disp_on else np.zeros(60), dict(zip(extra, th[p:p + len(extra)])))


def tables(extra):
    return np.array([TABLES[e] for e in extra]).reshape(-1, 60, 60)


def fit(tr, disp_on=True, extra=tuple(EXTRA), tier=4, iters=4, lam=50., gam=100.):
    """Penalised negative binomial, log link, era intercepts, iteratively reweighted."""
    nd, ne = 60 if disp_on else 0, len(extra)
    p = 60 + nd + ne
    pen = np.r_[np.full(60, lam), np.full(nd, gam), np.full(ne, 1.), np.full(NE, 1e-4)]
    th, T, y = np.zeros(p + NE), tables(extra), WIN[tier][tr]
    for _ in range(iters):
        a, B = unpack(th, disp_on, extra)
        mu, P, F = hits(D[tr], tier, a, B, DISP, T)
        J = np.hstack([P, F[:, :nd], F[:, 60:], Z[tr]])
        m = np.exp(OFF[tier][tr] + Z[tr] @ th[p:]) * mu
        w = m / (1 + ALPHA * m)
        A = J.T @ (w[:, None] * J) + np.diag(pen)
        th = th + np.linalg.solve(A, J.T @ (w * (y / m - 1)) - pen * th)
    return th, np.linalg.inv(A)


def centre(a, B):
    """ln of the mean of exp(g) over a fixed random sample of games (the final fit uses all games)."""
    iu, ju = np.triu_indices(6, 1)
    return float(np.log(np.exp(a[SAMPLE].sum(1) + B[SAMPLE[:, iu], SAMPLE[:, ju]].sum(1)).mean()))


SAMPLE = np.random.default_rng(1).random((600000, 60)).argpartition(6, 1)[:, :6]


def logmu(idx, k, a, B):
    return np.log(hits(D[idx], k, a, B, DISP, tables(()))[0])


def demean(v, idx, blk):
    """Remove the era-by-block mean: price and pool level are nuisances, not skill."""
    key = era[idx] * 100 + blk
    out = v.copy()
    for e in np.unique(key):
        out[key == e] -= v[key == e].mean()
    return out


BLOCKS = np.array_split(np.arange(n), 6)
BLK = np.repeat(np.arange(6), [len(b) for b in BLOCKS])
ALL = np.arange(n)


def cross_validate(tiers=(4,), **kw):
    L = {k: np.zeros(n) for k in tiers}
    for b in BLOCKS:
        disp_on, extra = kw.get("disp_on", True), kw.get("extra", tuple(EXTRA))
        a, B = unpack(fit(np.setdiff1d(ALL, b), **kw)[0], disp_on, extra)
        c = centre(a, B)
        for k in tiers:
            L[k][b] = logmu(b, k, a, B) - c
    return L


def r2(l, k, sel=ALL, blk=BLK):
    y = demean(np.log(np.maximum(WIN[k][sel], .5)) - OFF[k][sel], sel, blk[sel])
    e = y - demean(l[sel], sel, blk[sel])
    return 1 - (e ** 2).sum() / (y ** 2).sum()


def nbll(y, m, al):
    r = 1 / al
    return (gammaln(y + r) - gammaln(r) - gammaln(y + 1) + r * np.log(r / (r + m)) + y * np.log(m / (r + m))).sum()


def slope(l, k, sel=ALL):
    """Calibration: winners ~ NB(mean = bets * p * exp(c + s * score)). 1 = right size."""
    y, off, x = WIN[k][sel], OFF[k][sel], l[sel]
    f = lambda t: -nbll(y, np.exp(off + t[0] + t[1] * x), np.exp(t[2]))
    r = minimize(f, [0, 1, -1.], method="Nelder-Mead", options=dict(xatol=1e-5, fatol=1e-5, maxiter=2000))
    f0 = minimize(lambda t: f([t[0], 0, t[1]]), [0, -1.], method="Nelder-Mead").fun
    h = .03
    s2 = (f([r.x[0], r.x[1] + h, r.x[2]]) + f([r.x[0], r.x[1] - h, r.x[2]]) - 2 * r.fun) / h ** 2
    # profile the constant so the error is not understated
    c2 = (f([r.x[0] + h, r.x[1], r.x[2]]) + f([r.x[0] - h, r.x[1], r.x[2]]) - 2 * r.fun) / h ** 2
    cs = (f([r.x[0] + h, r.x[1] + h, r.x[2]]) - f([r.x[0] + h, r.x[1] - h, r.x[2]])
          - f([r.x[0] - h, r.x[1] + h, r.x[2]]) + f([r.x[0] - h, r.x[1] - h, r.x[2]])) / (4 * h * h)
    return dict(slope=round(r.x[1], 3), se=round((s2 - cs ** 2 / c2) ** -.5, 3), level=round(np.exp(r.x[0]), 3),
                alpha=round(np.exp(r.x[2]), 4), lr_vs_flat=round(2 * (f0 - r.fun), 1))


def show(*a):
    print(*a, flush=True)


if __name__ == "__main__":
    show("== offsets: mean of winners / (bets * p), by era")
    for e in range(NE):
        s = era == e
        show(START[e], DATE[START[e] - 1], int(s.sum()), *[round(float((WIN[k][s] / np.exp(OFF[k][s])).mean()), 3) for k in (4, 5, 6)])

    show("== cross-validation, six contiguous blocks: R2 of ln(4-hit winners)")
    K = tuple(EXTRA)
    for name, kw in [("numbers only", dict(disp_on=False, extra=())), ("numbers + displacement", dict(extra=())),
                     ("final minus mult5", dict(extra=("mult10",))), ("final minus mult10", dict(extra=("mult5",))),
                     ("final + spread (sum)", dict(extra=K + ("spread",))), ("final + parity", dict(extra=K + ("parity",))),
                     ("final + both 1-31", dict(extra=K + ("both31",))), ("final + both 1-12", dict(extra=K + ("both12",)))]:
        l = cross_validate(**kw)[4]
        show(f"{name:28s}", round(r2(l, 4), 4), "blocks", [round(r2(l, 4, b), 3) for b in BLOCKS])
    L = cross_validate(tiers=(4, 5, 6))
    show("final model                 ", round(r2(L[4], 4), 4), "blocks", [round(r2(L[4], 4, b), 3) for b in BLOCKS], "5-hit R2", round(r2(L[5], 5), 4))
    for k in (4, 5, 6):
        show(f"{k}-hit calibration out of fold", slope(L[k], k))
    # does the 4-hit relation bend at the ends (random quick picks would flatten the low end)?
    y = demean(np.log(WIN[4]) - OFF[4], ALL, BLK)
    x = L[4]
    X = np.c_[np.ones(n), x, x ** 2]
    b, res, *_ = np.linalg.lstsq(X, y, rcond=None)
    show("curvature", np.round(b, 3), "se", np.round(np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * ((y - X @ b) ** 2).mean()), 3))
    show("== jackpot winners by out-of-fold full-game score, fifths")
    for s in np.array_split(np.argsort(L[6]), 5):
        ex = np.exp(OFF[6][s])
        show(f"score {L[6][s].min():.2f}..{L[6][s].max():.2f} expected if equal {ex.sum():.0f} won {WIN[6][s].sum():.0f}",
             f"ratio {WIN[6][s].sum() / ex.sum():.2f} predicted {(ex * np.exp(L[6][s])).sum() / ex.sum():.2f}")
    a, B = unpack(fit(np.arange(2169))[0], True, EXTRA)
    te = np.arange(2169, n)
    lf = np.zeros(n)
    lf[te] = logmu(te, 4, a, B) - centre(a, B)
    show("forward test, fit 1-2169 score 2170-3099: 4-hit R2", round(r2(lf, 4, te, np.zeros(n, int)), 4))
    lf[te] = logmu(te, 6, a, B) - centre(a, B)
    show("   6-hit", slope(lf, 6, te))

    show("== final fit on all draws")
    th, V = fit(ALL, iters=6)
    a, B = unpack(th, True, EXTRA)
    m = np.exp(OFF[4] + Z @ th[-NE:] + logmu(ALL, 4, a, B))
    show("moment estimate of dispersion alpha", round(float((((WIN[4] - m) ** 2 - m) / m ** 2).mean()), 4), "used", ALPHA)
    P60 = np.eye(60) - 1 / 60
    num, se = P60 @ th[:60], np.sqrt(np.diag(P60 @ V[:60, :60] @ P60))
    S, H = all_games(num, B, 4000, -8., 12.)
    const = -float(np.log(S / TOT))
    edges = -8 + (np.arange(4000) + 1) * .005 + const
    cdf = np.cumsum(H) / TOT
    qs = {p: round(float(edges[np.searchsorted(cdf, p)]), 2) for p in (.0001, .001, .01, .05, .25, .5, .75, .95, .99, .999)}
    show("score quantiles over all games", qs, "games counted", int(H.sum()))
    # how often games holding each number are played, pair terms included (600,000 random games)
    G = SAMPLE
    iu, ju = np.triu_indices(6, 1)
    es = np.exp(const + num[G].sum(1) + B[G[:, iu], G[:, ju]].sum(1))
    marg = np.array([es[(G == v).any(1)].mean() for v in range(60)])
    o = np.argsort(marg)
    show("least popular (relative play of games holding it)", [(int(v) + 1, round(float(marg[v]), 2)) for v in o[:15]])
    show("most popular", [(int(v) + 1, round(float(marg[v]), 2)) for v in o[::-1][:15]])
    show("se of number effects", round(float(se.mean()), 3), "sd of effects", round(float(num.std()), 3))
    show("displacement table (rows down, columns across)\n", np.round(th[60:120].reshape(6, 10), 3))
    sd = np.sqrt(np.diag(V))
    show("se of displacement table\n", np.round(sd[60:120].reshape(6, 10), 3))
    for j, e in enumerate(EXTRA):
        show(e, round(float(th[120 + j]), 4), "se", round(float(sd[120 + j]), 4))

    # how much of a j-number pattern survives in the k-hit winner counts (Johnson scheme eigenvalues)
    for k in (4, 5):
        i = 6 - k
        show(f"{k}-hit counts keep this fraction of a 1,2,3,4,5,6-number pattern effect", [round(sum(
            (-1) ** t * comb(j, t) * comb(6 - j, i - t) * comb(54 - j, i - t) for t in range(min(i, j) + 1) if i - t <= 6 - j)
            / (comb(6, i) * comb(54, i)), 3) for j in range(1, 7)])
    show("== stability: number effects fitted on each half separately")
    h1, h2 = [P60 @ fit(s)[0][:60] for s in (np.arange(n // 2), np.arange(n // 2, n))]
    show("correlation", round(float(np.corrcoef(h1, h2)[0, 1]), 3), "biggest shifts",
         [(int(v) + 1, round(float((h2 - h1)[v]), 2)) for v in np.argsort(-np.abs(h2 - h1))[:6]])

    show("== Mega da Virada (2009-2024 on 31 Dec, and concurso 2955 drawn 2026-01-01)")
    vir = np.array([i for i in range(n) if (DATE[i][5:] == "12-31" and DATE[i][:4] >= "2009") or C[i] == 2955])
    r4 = demean(np.log(WIN[4]) - OFF[4], ALL, BLK) - demean(L[4], ALL, BLK)
    rest = np.setdiff1d(ALL, vir)
    show("n", len(vir), "mean 4-hit residual", round(r4[vir].mean(), 3), "se", round(r4[vir].std(ddof=1) / len(vir) ** .5, 3),
         "sd", round(r4[vir].std(ddof=1), 3), "ordinary sd", round(r4[rest].std(), 3))
    show("4-hit calibration, Virada", slope(L[4], 4, vir), "ordinary", slope(L[4], 4, rest))
    show("6-hit calibration, Virada", slope(L[6], 6, vir))
    show("jackpots", int(WIN[6][vir].sum()), "expected if equal", round(np.exp(OFF[6][vir]).sum(), 1), "predicted", round(np.exp(OFF[6][vir] + L[6][vir]).sum(), 1))
    n31 = (D[vir] < 31).sum(1)
    c_, cov = np.polyfit(n31, r4[vir], 1, cov=True)
    show("extra effect per number 1-31 in Virada", round(c_[0], 3), "se", round(cov[0, 0] ** .5, 3))

    json.dump(dict(description="ln popularity vs average game = constant + sum number[i-1] + sum over pairs of displacement[10*drow+dcol] + pair features; see popularity_model.py",
                   constant=const, number=num.tolist(), displacement=th[60:120].tolist(),
                   pair={e: float(v) for e, v in zip(EXTRA, th[120:120 + len(EXTRA)])},
                   number_se=se.tolist(), displacement_se=sd[60:120].tolist(),
                   pair_se={e: float(v) for e, v in zip(EXTRA, sd[120:120 + len(EXTRA)])},
                   score_quantiles={str(k): v for k, v in qs.items()},
                   fitted_on="4-hit winners, concursos 1-3099", nb_alpha=ALPHA),
              open(os.path.join(HERE, "popularity_model.json"), "w"), indent=1)
    pm._cache = None

    fam = {"1-6": range(1, 7), "5,10..30": range(5, 31, 5), "10,20..60": range(10, 61, 10), "7,14..42": range(7, 43, 7), "55-60": range(55, 61)}
    show("scores of famous patterns (NOT to be trusted)", {k: round(pm.score(v), 2) for k, v in fam.items()})
    show("seconds so far", round(time.time() - T0, 1))

    show("== sharing on a Virada-sized draw")
    bets = float(BETS[2954])
    lam = bets / TOT
    a6 = slope(L[6], 6)["alpha"]
    ks = np.arange(0, 2000)

    def keep(s, al=a6):
        """Expected share of the sena pool for one winning ticket, others ~ NB(lam*exp(s), al)."""
        mm = lam * np.exp(s)
        r = 1 / al
        lp = gammaln(ks + r) - gammaln(r) - gammaln(ks + 1) + r * np.log(r / (r + mm)) + ks * np.log(mm / (r + mm))
        return float((np.exp(lp) / (1 + ks)).sum())
    show("bets (2025 Virada)", round(bets / 1e6, 1), "million; other winners for an average game", round(lam, 2), "alpha", a6)
    for name, s in [("average game", 0.), ("median game", qs[.5]), ("5th percentile", qs[.05]), ("1st percentile", qs[.01]), ("0.1 percentile", qs[.001]), ("95th percentile", qs[.95])]:
        show(f"{name:16s} score {s:5.2f} other winners {lam * np.exp(s):5.1f} expected share {keep(s):.3f}")
    f = os.path.join(HERE, "..", "data", "current_games.csv")
    if os.path.exists(f):
        g = np.loadtxt(f, delimiter=",", dtype=int)
        rng = np.random.default_rng(3)
        grid = np.linspace(-5, 5, 400)
        kv = np.array([keep(s) for s in grid])
        val = lambda G: float(np.interp(pm.score_many(G), grid, kv).mean() - .05 * pm.pattern_flags(G).mean())
        rnd = [val(np.r_[0, rng.permutation(60) + 1][g]) for _ in range(300)]
        show("126 current games: mean relative popularity", round(float(np.exp(pm.score_many(g)).mean()), 3), "share", round(float(np.interp(pm.score_many(g), grid, kv).mean()), 4), "flagged", int(pm.pattern_flags(g).sum()))
        show("   random relabellings: share", round(np.mean(rnd), 4), "sd", round(np.std(rnd), 4))
        lab = np.arange(61)
        cur = best = val(g)
        bl = lab.copy()
        for it in range(12000):
            i, j = rng.integers(1, 61, 2)
            lab[[i, j]] = lab[[j, i]]
            v = val(lab[g])
            if v > cur or rng.random() < np.exp((v - cur) / (.0008 * (1 - it / 12000) + 1e-9)):
                cur = v
                if v > best:
                    best, bl = v, lab.copy()
            else:
                lab[[i, j]] = lab[[j, i]]
        s = pm.score_many(bl[g])
        show("   relabelled for low popularity: mean relative popularity", round(float(np.exp(s).mean()), 3), "share", round(float(np.interp(s, grid, kv).mean()), 4),
             "flagged", int(pm.pattern_flags(bl[g]).sum()), "score range", round(s.min(), 2), round(s.max(), 2))
    show("seconds", round(time.time() - T0, 1))
