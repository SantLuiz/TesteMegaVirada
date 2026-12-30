"""History agent: is there any usable bias in past Mega-Sena draws?

    .venv/Scripts/python.exe research/history.py            discovery run on draws 1-2169, writes the JSON
    .venv/Scripts/python.exe research/history.py --selftest checks the tests on SIMULATED draws

confirm(first, last) returns {id: p_value}. Every direction, named number, pair and set is frozen
from draws 1-2169, whatever range is passed. Only the Coordinator may pass draws above 2169.
Calling it on a range inside 1-2169 is circular, because the choices came from there.

Null model: each draw is a uniform ordered sample of 6 out of 60, independent of all others.
Monte Carlo p-values run the same kernel on real and simulated draws. "Exact" p-values use the fact
that, for a fair draw, the hits on ANY set of K numbers chosen beforehand are Hypergeometric(60, K, 6).
Where K itself depends on earlier results (overdue, neighbours) the null is simulated instead.
"""
import csv, json, os, re, sys, time, unicodedata

os.environ.setdefault("NUMBA_NUM_THREADS", "4")
import numpy as np
from numba import njit, prange
from scipy.stats import binom, hypergeom, norm

HERE = os.path.dirname(os.path.abspath(__file__))
DRAWS = os.path.join(HERE, "..", "data", "draws.csv")
OUT = os.path.join(HERE, "hypotheses_history.json")
DISC = 2169          # last discovery draw
SEED = 20261230
START = 501          # first draw bet on in the backtest (longest finite window is 500)
N_SIM_DISC, N_SIM_CONF = 15_000, 100_000
MACHINE2 = 1140      # reported first draw of the single 60-ball drum (secondary sources, via the Physics agent)
ERAS = {"M1_": (1, MACHINE2 - 1, "old two-drum machine"), "M2_": (MACHINE2, DISC, "current machine")}
MIN_DRAWS = 50       # an era hypothesis with fewer draws than this in the range is untestable (p = 1)
GROUPS = ["TRUCK", "FIXED", "ESPACO"]
STRATS = [("HOT", w) for w in (10, 25, 50, 100, 250, 500, 0)] + \
         [("COLD", w) for w in (10, 25, 50, 100, 250, 500, 0)] + [("OVERDUE", 0)]

# ------------------------------------------------------------------ data
ALIASES = {"CONCORIDA SC": "CONCORDIA SC", "JUAZEIRO DA NORTE CE": "JUAZEIRO DO NORTE CE",
           "S JOAO DEL REY MG": "SAO JOAO DEL REY MG",
           "STO ANTONIO DA PLATINA PR": "SANTO ANTONIO DA PLATINA PR"}


def venue(local):
    """-> (group index or -1, 'CITY UF' or None)"""
    s = unicodedata.normalize("NFKD", local).encode("ascii", "ignore").decode().upper()
    s = re.sub(r"[^A-Z]+", " ", s).strip()
    parts = re.split(r"\bEM ", s + " ", maxsplit=1)
    kind, city = parts[0], parts[1].strip() if len(parts) > 1 else ""
    g = 0 if "CAMINHAO" in kind or "CAINHAO" in kind else 2 if "ESPACO" in kind else \
        1 if "AUDITORIO" in kind or "ESTUDIO" in kind else -1
    return g, (ALIASES.get(city, city) or None)


def load(last):
    """Draws 1..last. Stops reading at `last`; later rows are never parsed."""
    o, g, c = [], [], []
    with open(DRAWS, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if int(r["concurso"]) > last:
                break
            assert int(r["concurso"]) == len(o) + 1
            o.append([int(r[f"o{k}"]) - 1 for k in range(1, 7)])
            a, b = venue(r["local"])
            g.append(a); c.append(b)
    assert len(o) == last
    code = {}
    c = [-1 if x is None else code.setdefault(x, len(code)) for x in c]
    return np.array(o, np.int64), np.array(g, np.int64), np.array(c, np.int64)


# ------------------------------------------------------------------ random numbers
@njit(inline="always")
def rnd(st):                         # splitmix64: one independent stream per simulated history
    st[0] += np.uint64(0x9E3779B97F4A7C15)
    z = st[0]
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return z ^ (z >> np.uint64(31))


@njit(inline="always")
def unif(st):
    return float(rnd(st) >> np.uint64(11)) * (1.0 / 9007199254740992.0)


@njit(cache=True)
def seed_state(seed, s):
    st = np.empty(1, np.uint64)
    st[0] = np.uint64(seed) * np.uint64(1000003) + np.uint64(s)
    st[0] = rnd(st)
    return st


@njit(cache=True)
def fair(n, st):
    o = np.empty((n, 6), np.int64)
    p = np.arange(60)
    for t in range(n):
        for k in range(6):
            j = k + int(unif(st) * (60 - k))
            p[k], p[j] = p[j], p[k]
            o[t, k] = p[k]
    return o


@njit(cache=True)
def weighted(n, w, st):
    """Balls leave one at a time with probability proportional to their weight."""
    o = np.empty((n, 6), np.int64)
    m = w.max()
    for t in range(n):
        k = 0
        while k < 6:
            i = int(unif(st) * 60)
            if unif(st) * m > w[i]:
                continue
            dup = False
            for a in range(k):
                dup |= o[t, a] == i
            if not dup:
                o[t, k] = i; k += 1
    return o


# ------------------------------------------------------------------ Monte Carlo statistics
@njit(cache=True)
def popcount(x):
    x = x - ((x >> np.uint64(1)) & np.uint64(0x5555555555555555))
    x = (x & np.uint64(0x3333333333333333)) + ((x >> np.uint64(2)) & np.uint64(0x3333333333333333))
    x = (x + (x >> np.uint64(4))) & np.uint64(0x0F0F0F0F0F0F0F0F)
    return int((x * np.uint64(0x0101010101010101)) >> np.uint64(56))


GAP_EDGE = np.array([1, 2, 3, 5, 7, 10, 14, 20, 30, 10**9])
_q = 1 - 0.9 ** np.minimum(GAP_EDGE, 10**4).astype(float)
GAP_P = np.diff(np.concatenate([[0.0], _q]))
_h = hypergeom.pmf(np.arange(7), 60, 30, 6)
MAXLAG = 50

# index in the kernel output -> meaning
ST = {k: i for i, k in enumerate(
    "FREQ_CHI2 TOP6 BOT6 SPLIT_HALF FROZEN_WEIGHTS FIRST_CHI2 FIRST_MAX LAST_CHI2 POSITION_CHI2 "
    "ORDER_TREND ORDER_STEP TENS_CHI2 UNITS_CHI2 PAIR_CHI2 PAIR_MAX CONSECUTIVE LAG_SPECTRUM GAP_CHI2 "
    "GAP_MAX ERA_CHI2 TREND_CHI2 VEN0 VEN1 VEN2 VENUE_CHI2 VTOP0 VTOP1 VTOP2 CITY_OVERLAP SUM_MEAN "
    "SUM_VAR SUM_SERIAL ODD_DIST LOW_DIST BEST_LAG".split())}
NST = len(ST)


@njit(cache=True)
def stats(o, grp, city, w, gap_edge, gap_p, h, ncity, out):
    n = o.shape[0]
    c = np.zeros(60); c1 = np.zeros(60)
    pos = np.zeros((60, 6)); pair = np.zeros((60, 60), np.int64)
    era = np.zeros((60, 5)); tr = np.zeros(60)
    vg = np.zeros((60, 3)); ng = np.zeros(3)
    tens = np.zeros(6); units = np.zeros(10)
    lastseen = np.full(60, -1); gb = np.zeros(gap_p.size); gmax = 0
    cc = np.zeros((ncity + 1, 60), np.int32)
    mask = np.zeros(n, np.uint64); sums = np.empty(n)
    od = np.zeros(7); lo = np.zeros(7)
    otrend = 0.0; ostep = 0.0; consec = 0; cov = 0.0
    for t in range(n):
        s = 0; no = 0; nl = 0; m = np.uint64(0); g = grp[t]
        if g >= 0: ng[g] += 1
        e = t * 5 // n
        for k in range(6):
            i = o[t, k]
            c[i] += 1; pos[i, k] += 1; era[i, e] += 1; tr[i] += t - (n - 1) / 2
            if t < n // 2: c1[i] += 1
            if g >= 0: vg[i, g] += 1
            if city[t] >= 0:
                cov += cc[city[t], i]; cc[city[t], i] += 1
            tens[((i + 1) % 60) // 10] += 1; units[(i + 1) % 10] += 1   # 60 counts as "00"
            if lastseen[i] >= 0:
                d = t - lastseen[i]
                gmax = max(gmax, d)
                b = 0
                while d > gap_edge[b]: b += 1
                gb[b] += 1
            lastseen[i] = t
            s += i + 1; no += (i + 1) & 1; nl += i < 30
            m |= np.uint64(1) << np.uint64(i)
            otrend += (k - 2.5) * i
            if k: ostep += abs(i - o[t, k - 1])
            for a in range(k):
                j = o[t, a]
                if i < j: pair[i, j] += 1
                else: pair[j, i] += 1
                consec += abs(i - j) == 1
        mask[t] = m; sums[t] = s; od[no] += 1; lo[nl] += 1
    ex = n / 10
    out[0] = ((c - ex) ** 2).sum() / (ex * 0.9)
    sc = np.sort(c)
    out[1] = sc[-6:].sum(); out[2] = sc[:6].sum()
    a = c1 - c1.mean(); b2 = (c - c1) - (c - c1).mean()
    out[3] = (a * b2).sum() / np.sqrt((a * a).sum() * (b2 * b2).sum())
    out[4] = (w * c).sum()
    f = n / 60
    out[5] = ((pos[:, 0] - f) ** 2).sum() / f; out[6] = pos[:, 0].max()
    out[7] = ((pos[:, 5] - f) ** 2).sum() / f
    x = 0.0
    for i in range(60):
        if c[i] > 0: x += ((pos[i] - c[i] / 6) ** 2).sum() / (c[i] / 6)
    out[8] = x; out[9] = otrend; out[10] = ostep
    out[11] = ((tens - n) ** 2).sum() / n; out[12] = ((units - .6 * n) ** 2).sum() / (.6 * n)
    ep = n * 30 / 3540; x = 0.0; pm = 0
    for i in range(60):
        for j in range(i + 1, 60):
            x += (pair[i, j] - ep) ** 2 / ep; pm = max(pm, pair[i, j])
    out[13] = x; out[14] = pm; out[15] = consec
    best = 0.0; bl = 0.0
    for L in range(1, min(MAXLAG, n - 1) + 1):
        r = 0
        for t in range(L, n): r += popcount(mask[t] & mask[t - L])
        z = (r - .6 * (n - L)) / np.sqrt((n - L) * 6 * .1 * .9 * 54 / 59)
        if abs(z) > best: best = abs(z); bl = L if z > 0 else -L
    out[16] = best; out[34] = bl
    G = gb.sum()
    out[17] = ((gb - G * gap_p) ** 2 / (G * gap_p)).sum(); out[18] = gmax
    x = 0.0
    for e in range(5):
        for i in range(60):
            q = c[i] * era[:, e].sum() / (6 * n)
            if q > 0: x += (era[i, e] - q) ** 2 / q
    out[19] = x; out[20] = (tr * tr).sum()
    x = 0.0; N = ng.sum()
    for g in range(3):
        if ng[g] == 0:
            out[21 + g] = 0; out[25 + g] = 0; continue
        out[21 + g] = ((vg[:, g] - ng[g] / 10) ** 2).sum() / (ng[g] * .09)
        out[25 + g] = np.sort(vg[:, g])[-6:].sum()
        for i in range(60):
            q = vg[i].sum() * ng[g] / N
            if q > 0: x += (vg[i, g] - q) ** 2 / q
    out[24] = x; out[28] = cov
    out[29] = sums.sum(); d = sums - 183.0
    out[30] = (d * d).sum(); out[31] = (d[1:] * d[:-1]).sum()
    out[32] = ((od - n * h) ** 2 / (n * h)).sum(); out[33] = ((lo - n * h) ** 2 / (n * h)).sum()


@njit(parallel=True, cache=True)
def simulate(S, n, grp, city, w, gap_edge, gap_p, h, seed, nst):
    ncity = city.max() + 1
    out = np.empty((S, nst))
    for s in prange(S):
        o = fair(n, seed_state(seed, s))
        stats(o, grp, city, w, gap_edge, gap_p, h, ncity, out[s])
    return out


def mc(o, grp, city, w, S, seed):
    """observed stats, upper-tail p, lower-tail p"""
    city = np.unique(city, return_inverse=True)[1] - (city.min() < 0)
    a = (grp, city, w, GAP_EDGE, GAP_P, _h)
    obs = np.empty(NST)
    stats(o, *a, city.max() + 1, obs)
    sim = simulate(S, len(o), *a, seed, NST)
    tol = 1e-9 * (1 + np.abs(obs))
    return obs, (1 + (sim >= obs - tol).sum(0)) / (S + 1), (1 + (sim <= obs + tol).sum(0)) / (S + 1), sim


# ------------------------------------------------------------------ exact tests for predicted sets
def exact_tail(hits, Ks):
    """P(sum >= hits), P(sum <= hits) for a sum of independent Hypergeometric(60, K, 6)."""
    d = np.ones(1)
    for K, m in zip(*np.unique(np.asarray(Ks), return_counts=True)):
        base = hypergeom.pmf(np.arange(7), 60, K, 6)
        while m:
            if m & 1: d = np.convolve(d, base)
            base = np.convolve(base, base) if m > 1 else base
            m >>= 1
    return min(1.0, d[hits:].sum()), min(1.0, d[:hits + 1].sum())


def onehot(o):
    h = np.zeros((len(o), 60), bool)
    h[np.arange(len(o))[:, None], o] = True
    return h


def predicted_sets(o, city):
    """Sets fixed before each draw t, from draws before t. Returns {id: boolean n x 60}."""
    h = onehot(o); n = len(o)
    def lag(L):
        z = np.zeros_like(h); z[L:] = h[:-L]; return z
    p1 = lag(1)
    same = np.zeros(n, bool); same[1:] = (city[1:] == city[:-1]) & (city[1:] >= 0)
    odd = np.zeros_like(h); odd[:, 0::2] = True      # index 0 is number 1
    low = np.zeros_like(h); low[:, :30] = True
    first = np.zeros_like(h); first[1:][np.arange(n - 1), o[:-1, 0]] = True
    return {"REPEAT_LAG1": p1, "REPEAT_LAG2": lag(2), "REPEAT_LAG3": lag(3),
            "REPEAT_SAME_STAY": p1 & same[:, None], "REPEAT_FIRST_BALL": first,
            "ODD_MEAN": odd, "LOW_MEAN": low}


@njit(cache=True)
def dynamic(o, last0, prev, out):
    """z-scores (and hits, fair hits) for sets whose size depends on the past: neighbours of the previous
    draw, numbers absent 20+ and 30+ draws. last0 = draws since each number was seen; prev = previous draw."""
    ago = last0.copy(); p = prev.copy(); hit = np.zeros(3); ex = np.zeros(3); va = np.zeros(3)
    ins = np.zeros((3, 60), np.bool_)
    for t in range(o.shape[0]):
        ins[:] = False
        if p[0] >= 0:
            for i in p:
                if i > 0: ins[0, i - 1] = True
                if i < 59: ins[0, i + 1] = True
        for i in range(60):
            ago[i] += 1
            ins[1, i] = ago[i] >= 20; ins[2, i] = ago[i] >= 30
        for q in range(3):
            K = ins[q].sum(); ex[q] += K / 10; va[q] += K / 10 * (1 - K / 60) * 54 / 59
            for k in range(6): hit[q] += ins[q, o[t, k]]
        for k in range(6): ago[o[t, k]] = 0
        p = o[t]
    for q in range(3): out[q] = (hit[q] - ex[q]) / np.sqrt(max(va[q], 1e-9)); out[3 + q] = hit[q]; out[6 + q] = ex[q]


@njit(parallel=True, cache=True)
def dynamic_null(S, n, last0, prev, seed):
    out = np.empty((S, 9))
    for s in prange(S): dynamic(fair(n, seed_state(seed, s)), last0, prev, out[s])
    return out


@njit(cache=True)
def strategy_hits(o, start, wins, kinds, seed):
    """Six numbers per strategy before each draw >= start (0-based). hits[strategy, draw]."""
    n = o.shape[0]; ns = wins.size
    cnt = np.zeros((ns, 60)); last = np.full(60, -1)
    st = seed_state(seed, 77); res = np.zeros((ns, n - start), np.int64)
    score = np.empty(60)
    for t in range(n):
        if t >= start:
            for s in range(ns):
                for i in range(60):
                    v = cnt[s, i] if kinds[s] == 0 else -cnt[s, i] if kinds[s] == 1 else float(-last[i])
                    score[i] = v + unif(st) * .5          # random tie-break
                for r in range(6):
                    b = 0
                    for i in range(1, 60):
                        if score[i] > score[b]: b = i
                    score[b] = -1e18
                    for k in range(6): res[s, t - start] += o[t, k] == b
        for s in range(ns):
            for k in range(6):
                cnt[s, o[t, k]] += 1
                if wins[s] and t >= wins[s]: cnt[s, o[t - wins[s], k]] -= 1
        for k in range(6): last[o[t, k]] = t
    return res


WINS = np.array([w for _, w in STRATS]); KINDS = np.array([["HOT", "COLD", "OVERDUE"].index(k) for k, _ in STRATS])


@njit(parallel=True, cache=True)
def backtest_null(S, n, start, wins, kinds, seed):
    out = np.empty((S, wins.size))
    for s in prange(S):
        r = strategy_hits(fair(n, seed_state(seed, s)), start, wins, kinds, seed + s)
        for j in range(wins.size): out[s, j] = r[j].sum()
    return out


def sname(k, w): return f"BET_{k}" if k == "OVERDUE" else f"BET_{k}_{w or 'ALL'}"


# ------------------------------------------------------------------ hypotheses
# id: (claim, statistic, tail) with tail '+', '-' or '2' (two-sided in discovery, frozen for confirmation)
MC_TESTS = {
    "FREQ_CHI2": ("Some numbers are drawn more often than others", "chi-square of 60 counts, simulated null", "+"),
    "SPLIT_HALF": ("Numbers hot in the first half stay hot in the second", "correlation of counts between halves of the range", "+"),
    "FIRST_CHI2": ("The first ball is not uniform", "chi-square of first-ball counts", "+"),
    "LAST_CHI2": ("The sixth ball is not uniform", "chi-square of sixth-ball counts", "+"),
    "POSITION_CHI2": ("Some numbers prefer certain draw positions", "chi-square of number x position, given each number's total", "+"),
    "ORDER_TREND": ("Number size is related to draw position", "sum of (position - mean) x number", "2"),
    "ORDER_STEP": ("Balls drawn one after another are closer or further apart than chance", "sum of |difference| between successive balls", "2"),
    "TENS_CHI2": ("Tens digits are not uniform (60 counted as 00)", "chi-square of 6 tens digits", "+"),
    "UNITS_CHI2": ("Units digits are not uniform", "chi-square of 10 units digits", "+"),
    "PAIR_CHI2": ("Some pairs come together more often than others", "chi-square of 1,770 pair counts", "+"),
    "CONSECUTIVE": ("Consecutive numbers in one draw are not at the fair rate", "count of adjacent-number pairs", "2"),
    "GAP_CHI2": ("Waiting times between appearances are not geometric", "chi-square of gaps in 10 bins", "+"),
    "GAP_MAX": ("Some number stays away unusually long", "longest gap between appearances", "+"),
    "ERA_CHI2": ("Number frequencies change between eras", "chi-square of number x 5 equal eras", "+"),
    "TREND_CHI2": ("Number frequencies drift steadily with time", "sum of squared linear time trends", "+"),
    "VENUE_CHI2": ("Number frequencies differ between venue types", "chi-square of number x (truck, auditorium/studio, Espaco Loterias)", "+"),
    "CITY_OVERLAP": ("Draws in the same city share numbers more than chance", "total overlap over all same-city pairs of draws", "+"),
    "SUM_MEAN": ("The mean sum of the six numbers is not 183", "total of all sums", "2"),
    "SUM_VAR": ("The spread of the sums is not the fair one", "sum of (sum - 183)^2", "2"),
    "SUM_SERIAL": ("The sum of a draw is related to the previous sum", "lag-1 autocovariance of sums", "2"),
    "ODD_DIST": ("The split into odd and even is not the fair one", "chi-square of odd count 0-6", "+"),
    "LOW_DIST": ("The split into low (1-30) and high is not the fair one", "chi-square of low count 0-6", "+"),
}
EXACT_TESTS = {
    "REPEAT_LAG1": ("Numbers of the previous draw repeat at an unfair rate", "2"),
    "REPEAT_LAG2": ("Numbers from two draws ago repeat at an unfair rate", "2"),
    "REPEAT_LAG3": ("Numbers from three draws ago repeat at an unfair rate", "2"),
    "REPEAT_SAME_STAY": ("Numbers repeat between consecutive draws in the same city", "+"),
    "REPEAT_FIRST_BALL": ("The first ball of a draw returns in the next draw at an unfair rate", "2"),
    "ODD_MEAN": ("Odd numbers are not drawn half of the time", "2"),
    "LOW_MEAN": ("Numbers 1-30 are not drawn half of the time", "2"),
}
DYN_TESTS = {
    "NEIGHBOUR_LAG1": ("Numbers next to the previous draw's numbers come at an unfair rate", "2"),
    "OVERDUE_20": ("Numbers absent for 20 or more draws are due", "+"),
    "OVERDUE_30": ("Numbers absent for 30 or more draws are due", "+"),
}
VCLAIM = ["the lottery truck", "auditoriums and TV studios", "Espaco Loterias Caixa"]


def freeze(o, grp, DISC=DISC):
    """Every data-driven choice, always from the first DISC rows, which are discovery draws only."""
    o, grp = o[:DISC], grp[:DISC]
    top = lambda c, m, s=1: np.sort(np.argsort(-s * c, kind="stable")[:m])
    c = np.bincount(o.ravel(), minlength=60)
    h = onehot(o).astype(int); p = np.triu(h.T @ h, 1)
    f = np.bincount(o[:, 0], minlength=60)
    z = [((h[L:] & h[:-L]).sum() - .6 * (DISC - L)) / np.sqrt(DISC - L) for L in range(1, MAXLAG + 1)]
    lag = int(np.argmax(np.abs(z))) + 1
    return {"lag": lag if z[lag - 1] > 0 else -lag, "count": c, "weights": (c - DISC / 10) / np.sqrt(DISC * .09), "hot": top(c, 6), "cold": top(c, 6, -1),
            "pair": np.unravel_index(p.argmax(), p.shape), "pair_n": p.max(), "first": f.argmax(), "first_n": f.max(),
            "venue": [top(np.bincount(o[grp == g].ravel(), minlength=60), 6) for g in range(3)]}


def names(a): return ", ".join(str(int(i) + 1) for i in np.atleast_1d(a))


def run(o, grp, city, first, fz, S, seed, directions=None):
    """All p-values on draws first..len(o); earlier draws serve only as past information.
    directions=None: discovery (two-sided, selection-adjusted). Otherwise one-sided, frozen."""
    disc = directions is None
    a = first - 1; oo, gg, cc = o[a:], grp[a:], city[a:]; n = len(oo)
    P, D, X = {}, {}, {}

    def put(id_, up, lo, tail, info):
        if disc:
            D[id_] = tail if tail != "2" else "+" if up <= lo else "-"
            P[id_] = min(1.0, 2 * min(up, lo)) if tail == "2" else up if tail == "+" else lo
        else:
            P[id_] = up if directions[id_] == "+" else lo
        P[id_] = float(P[id_]); X[id_] = info

    obs, up, lo, sim = mc(oo, gg, cc, fz["weights"], S, seed)
    for k, (_, _, tail) in MC_TESTS.items():
        put(k, up[ST[k]], lo[ST[k]], tail, (float(obs[ST[k]]), float(sim[:, ST[k]].mean())))
    for g in range(3):
        put(f"FREQ_{GROUPS[g]}", up[ST[f"VEN{g}"]], 1, "+", (float(obs[ST[f"VEN{g}"]]), float(sim[:, ST[f"VEN{g}"]].mean())))
    h = onehot(o)
    for k, s in predicted_sets(o, city).items():
        K = s[a:].sum(1); hits = int((h[a:] & s[a:]).sum())
        put(k, *exact_tail(hits, K), EXACT_TESTS[k][1], (hits, float(K.sum() / 10)))
    ago = np.zeros(60, np.int64)
    for t in range(a): ago += 1; ago[o[t]] = 0
    prev = o[a - 1].copy() if a else np.full(6, -1)
    z = np.empty(9); dynamic(oo, ago, prev, z); zs = dynamic_null(S, n, ago, prev, seed + 50)
    for q, k in enumerate(DYN_TESTS):
        put(k, (1 + (zs[:, q] >= z[q] - 1e-9).sum()) / (S + 1), (1 + (zs[:, q] <= z[q] + 1e-9).sum()) / (S + 1),
            DYN_TESTS[k][1], (z[3 + q], z[6 + q]))
    L = abs(fz["lag"]); s = np.zeros_like(h); s[L:] = h[:-L]; K = s[a:].sum(1); x = int((h[a:] & s[a:]).sum())
    if disc:
        put("LAG_TOP", up[ST["LAG_SPECTRUM"]], 1, "+", (x, K.sum() / 10)); D["LAG_TOP"] = "+" if fz["lag"] > 0 else "-"
    else:
        put("LAG_TOP", *exact_tail(x, K), "+", (x, K.sum() / 10))
    c = np.bincount(oo.ravel(), minlength=60)
    for i in range(60):
        put(f"NUM_{i+1:02d}", binom.sf(c[i] - 1, n, .1), binom.cdf(c[i], n, .1), "2", (int(c[i]), n / 10))
    # choices made by looking at the data: discovery p is adjusted for the selection by simulation
    def pick(id_, mask, sel_up=None, sel_lo=None, tail="+"):
        rows = h[a:] if mask is None else h[a:][mask[0]]
        s = mask[1] if mask is not None else None
        hits = int(rows[:, s].sum())
        u, l = (sel_up or 1, sel_lo or 1) if disc else exact_tail(hits, [6] * len(rows))
        put(id_, u, l, tail, (hits, .6 * len(rows)))
    allr = np.ones(n, bool)
    pick("SET_HOT6", (allr, fz["hot"]), sel_up=up[ST["TOP6"]])
    pick("SET_COLD6", (allr, fz["cold"]), sel_lo=lo[ST["BOT6"]], tail="-")
    for g in range(3):
        pick(f"SET_HOT6_{GROUPS[g]}", (gg == g, fz["venue"][g]), sel_up=up[ST[f"VTOP{g}"]])
    i, j = fz["pair"]; x = int((h[a:, i] & h[a:, j]).sum())
    put("PAIR_TOP", up[ST["PAIR_MAX"]] if disc else binom.sf(x - 1, n, 30 / 3540), 1, "+", (x, n * 30 / 3540))
    x = int((oo[:, 0] == fz["first"]).sum())
    put("FIRST_TOP", up[ST["FIRST_MAX"]] if disc else binom.sf(x - 1, n, 1 / 60), 1, "+", (x, n / 60))
    put("WEIGHTED_HOT", up[0] if disc else up[ST["FROZEN_WEIGHTS"]], 1, "+",
        (float(obs[ST["FROZEN_WEIGHTS"]]), float(sim[:, ST["FROZEN_WEIGHTS"]].mean())))
    s0 = max(first, START) - 1
    H = strategy_hits(o, s0, WINS, KINDS, SEED)
    for (k, w), r in zip(STRATS, H):
        put(sname(k, w), *exact_tail(int(r.sum()), [6] * len(r)), "+", (int(r.sum()), .6 * len(r)))
    return P, D, X, H


VENUE_IDS = {"VENUE_CHI2", "CITY_OVERLAP", "REPEAT_SAME_STAY"} | {f"{p}_{g}" for p in ("FREQ", "SET_HOT6") for g in GROUPS}


def in_era(tag, id_):
    """Per-era versions: everything except venue tests; single numbers only for the current machine."""
    return id_ not in VENUE_IDS and not (tag == "M1_" and id_.startswith("NUM_"))


@njit(parallel=True, cache=True)
def machine_null(S, n1, n2, seed):
    out = np.empty(S)
    for s in prange(S):
        st = seed_state(seed, s); c = np.zeros((2, 60))
        for g, n in enumerate((n1, n2)):
            o = fair(n, st)
            for t in range(n):
                for k in range(6): c[g, o[t, k]] += 1
        out[s] = machine_chi2(c, n1, n2)
    return out


@njit(cache=True)
def machine_chi2(c, n1, n2):
    x = 0.0
    for i in range(60):
        q = (c[0, i] + c[1, i]) / (n1 + n2)
        if q > 0: x += (c[0, i] - q * n1) ** 2 / (q * n1) + (c[1, i] - q * n2) ** 2 / (q * n2)
    return x


def run_eras(o, g, c, first, S, seed, directions=None):
    """The same tests inside each machine's own draws; choices and look-back windows never cross draw 1140."""
    P, D, X, H, F = {}, {}, {}, {}, {}
    last = len(o)
    for q, (tag, (a, b, _)) in enumerate(ERAS.items()):
        end = last if tag == "M2_" else min(b, last)
        f = max(first, a)
        F[tag] = freeze(o[a - 1:], g[a - 1:], b - a + 1)
        if end - f + 1 < MIN_DRAWS:
            P.update({i: 1.0 for i in directions if i.startswith(tag)}); continue
        d = None if directions is None else {i[3:]: v for i, v in directions.items() if i.startswith(tag)}
        d = d if d is None else {**{i: "+" for i in VENUE_IDS}, **{f"NUM_{i:02d}": "+" for i in range(1, 61)}, **d}
        p, dd, x, h = run(o[a - 1:end], g[a - 1:end], c[a - 1:end], f - a + 1, F[tag], S, seed + 10 * (q + 1), d)
        for i in p:
            if in_era(tag, i):
                P[tag + i] = p[i]; X[tag + i] = x[i]
                if dd: D[tag + i] = dd[i]
        H[tag] = h
    k = MACHINE2 - 1; o1, o2 = o[first - 1:k], o[max(first - 1, k):]
    P["MACHINE_CHI2"], D["MACHINE_CHI2"], X["MACHINE_CHI2"] = 1.0, "+", (0., 0.)
    if min(len(o1), len(o2)) >= MIN_DRAWS:
        x = machine_chi2(np.array([np.bincount(z.ravel(), minlength=60) for z in (o1, o2)], float), len(o1), len(o2))
        z = machine_null(S, len(o1), len(o2), seed + 40)
        P["MACHINE_CHI2"] = float((1 + (z >= x - 1e-9).sum()) / (S + 1)); X["MACHINE_CHI2"] = (x, z.mean())
    return P, D, X, H, F


def confirm(first, last):
    """{id: one-sided p-value} on draws first..last. Untestable hypotheses (no draws from that
    venue type or that machine in the range) give 1.0, so every M1_ test gives 1.0 above draw 1139."""
    o, g, c = load(max(last, DISC)); fz = freeze(o, g)
    d = {k: v["direction"][0] for k, v in ((h["id"], h) for h in json.load(open(OUT, encoding="utf-8")))}
    P = run(o[:last], g[:last], c[:last], first, fz, N_SIM_CONF, SEED + 1, d)[0]
    P.update(run_eras(o[:last], g[:last], c[:last], first, N_SIM_CONF, SEED + 1, d)[0])
    return P


def describe(P, D, fz, tag="", rng="1-2169", label=""):
    rows = []; P = {k[len(tag):]: v for k, v in P.items() if k.startswith(tag)}; D = {k[len(tag):]: v for k, v in D.items() if k.startswith(tag)}
    def add(id_, claim, stat, plus, minus="lower than fair"):
        if id_ not in P: return
        rows.append({"id": tag + id_, "claim": claim + label, "statistic": stat,
                     "direction": f"{D[id_]} ({plus if D[id_] == '+' else minus})", "discovery_p": round(P[id_], 6)})
    for k, (cl, st, _) in MC_TESTS.items(): add(k, cl, st, "higher than fair")
    for g in range(3): add(f"FREQ_{GROUPS[g]}", f"Some numbers are drawn more often in {VCLAIM[g]}", "chi-square of 60 counts, that venue type only", "higher than fair")
    for k, (cl, _) in EXACT_TESTS.items(): add(k, cl, "total hits on the set fixed before each draw, exact hypergeometric null", "more hits than fair", "fewer hits than fair")
    for k, (cl, _) in DYN_TESTS.items(): add(k, cl, "standardised hits on the set fixed before each draw, simulated null", "more hits than fair", "fewer hits than fair")
    add("LAG_TOP", f"Numbers from exactly {abs(fz['lag'])} draws earlier come back too {'often' if fz['lag'] > 0 else 'rarely'}", "overlap at that lag; discovery p adjusted for choosing the largest of lags 1-50, confirmation exact", "more than 0.6 per draw", "fewer than 0.6 per draw")
    for i in range(60):
        hot = D.get(f"NUM_{i+1:02d}") == "+"
        add(f"NUM_{i+1:02d}", f"Number {i+1} is {'hot' if hot else 'cold'}", "times drawn, exact binomial(n, 0.1)", "drawn more than 10% of the time", "drawn less than 10% of the time")
    e = "hits on the frozen set; discovery p adjusted for selection by simulation, confirmation exact"
    add("SET_HOT6", f"The set {names(fz['hot'])} is hot", e, "more hits than 0.6 per draw")
    add("SET_COLD6", f"The set {names(fz['cold'])} is cold", e, "", "fewer hits than 0.6 per draw")
    for g in range(3): add(f"SET_HOT6_{GROUPS[g]}", f"The set {names(fz['venue'][g])} is hot in {VCLAIM[g]}", e, "more hits than 0.6 per draw at that venue type")
    add("PAIR_TOP", f"The pair {names(fz['pair'])} comes together too often", "times drawn together; discovery p adjusted for choosing the top of 1,770 pairs", "more than 30/3540 of draws")
    add("FIRST_TOP", f"Number {names(fz['first'])} is the first ball too often", "times drawn first; discovery p adjusted for choosing the top of 60", "more than 1/60 of draws")
    add("WEIGHTED_HOT", f"Numbers above average in draws {rng} stay above average, in proportion", f"sum of draws {rng} z-scores over the numbers drawn; discovery p equals FREQ_CHI2", "higher than fair")
    for k, w in STRATS:
        what = {"HOT": "most drawn", "COLD": "least drawn", "OVERDUE": "longest absent"}[k]
        span = "" if k == "OVERDUE" else f" in the last {w} draws" if w else " in all earlier draws"
        add(sname(k, w), f"Betting on the six numbers {what}{span} beats random choice", f"walk-forward hits from draw {int(rng.split('-')[0]) + START - 1} on, exact hypergeometric null", "more than 0.6 hits per draw")
    return rows


# ------------------------------------------------------------------ power
def hit_dist(w, m=6):
    """Distribution of hits of a 6-number game whose numbers all have weight w (others 1)."""
    d = {0: 1.0}
    for k in range(6):
        e = {}
        for x, p in d.items():
            a = (m - x) * w; b = 60 - m - (k - x)
            e[x + 1] = e.get(x + 1, 0) + p * a / (a + b); e[x] = e.get(x, 0) + p * b / (a + b)
        d = e
    return np.array([d.get(x, 0) for x in range(7)])


def solve(f, target, lo=1.0, hi=4.0):
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < target else (lo, mid)
    return hi


def power_single(rate, n, alpha):
    k = np.arange(n + 1); crit = k[binom.sf(k - 1, n, .1) <= alpha][0]
    return binom.sf(crit - 1, n, rate)


@njit(parallel=True, cache=True)
def dispersion(S, n, sigma, seed):
    """Every ball gets a random log-normal weight. Returns chi2, and what betting on the observed top 6
    is truly worth afterwards: P(sena) and P(4+ hits) relative to a fair draw (sena exact)."""
    out = np.empty((S, 2)); fair6 = 1 / 50063860
    for s in prange(S):
        st = seed_state(seed, s); w = np.empty(60)
        for i in range(60):
            w[i] = np.exp(sigma * np.sqrt(-2 * np.log(1 - unif(st))) * np.cos(2 * np.pi * unif(st)))
        o = weighted(n, w, st); c = np.zeros(60)
        for t in range(n):
            for k in range(6): c[o[t, k]] += 1
        out[s, 0] = ((c - n / 10) ** 2).sum() / (n * .09)
        for i in range(60): c[i] += unif(st) * .5
        b = np.argsort(-c)[:6]; W = w.sum(); f = np.zeros(64); f[0] = 1
        for S_ in range(63):
            u = W
            for a in range(6):
                if S_ >> a & 1: u -= w[b[a]]
            for a in range(6):
                if not S_ >> a & 1: f[S_ | 1 << a] += f[S_] * w[b[a]] / u
        out[s, 1] = f[63] / fair6
    return out


def power_report(M, chi_obs, n, worth):
    print(f"\n== Power with {n} discovery draws ==  (all at 80% power; bias = relative change in how often the number is drawn)")
    m = 930
    f = lambda g: solve(g, .8) - 1
    a1 = f(lambda r: power_single(.1 * r, n, .025))
    a2 = f(lambda r: power_single(.1 * r, n, .025 / M))
    a3 = f(lambda r: power_single(.1 * r, m, .01 / M))
    a4 = f(lambda r: power_single(.1 * r, m, .01 / (2 * M)))
    print(f"one number, {n} draws, uncorrected two-sided 5%          : +{a1:.1%}")
    print(f"one number, {n} draws, Bonferroni over {M} tests          : +{a2:.1%}")
    print(f"one number, acceptance rule on {m} draws, {M} tests    : +{a3:.1%}")
    print(f"one number, same with {2*M} tests (both agents)        : +{a4:.1%}")
    for N, al, t in ((n, .05, "5% uncorrected"), (n, .05 / M, "Bonferroni"), (m, .01 / M, "acceptance rule")):
        d0 = np.ones(1)
        for _ in range(N): d0 = np.convolve(d0, hit_dist(1.0))
        crit = np.argmax(np.cumsum(d0[::-1])[::-1] <= al)
        def g(w, N=N, crit=crit):
            p = hit_dist(w); mu = p @ np.arange(7); sd = np.sqrt(p @ np.arange(7) ** 2 - mu * mu)
            return norm.sf((crit - .5 - N * mu) / (sd * np.sqrt(N)))
        w = solve(g, .8); mu = hit_dist(w) @ np.arange(7)
        print(f"six equally biased numbers named in advance, {N} draws, {t}: +{mu/.6-1:.1%} each")
    if worth: worth_report(M)
    print("\nSpread model: every number has its own bias with standard deviation s")
    res = {}
    for i, s in enumerate((0., .01, .02, .03, .04, .05, .055, .06, .08)):
        x = dispersion(6000, n, s, SEED + 100 + i); res[s] = x
    cr = np.quantile(res[0.][:, 0], .95)
    for s, x in res.items():
        print(f"  s={s:.1%} (weights): P(chi2 test at 5% fires)={np.mean(x[:,0]>=cr):.2f}  P(chi2 <= observed)={np.mean(x[:,0]<=chi_obs):.3f}"
              f"  observed top 6: true P(sena) x{x[:,1].mean():.2f}")


def worth_report(M):
    print("\nWorth of a game made of six numbers that all have the same bias:")
    p0 = hit_dist(1.0)
    for r in (.002, .01, .016, .05, .10, .20, .30):
        w = solve(lambda w: hit_dist(w) @ np.arange(7) / .6, 1 + r); p = hit_dist(w)
        print(f"  bias +{r:5.1%}: P(sena) x{p[6]/p0[6]:.3f}  P(4+ hits) x{p[4:].sum()/p0[4:].sum():.3f}")
    for t, idx, g in (("P(sena) +10%", 6, 1.1), ("P(sena) doubled", 6, 2.), ("P(4+) +0.74% (= the 0.04-point coverage gap)", 4, 1 + .04 / 5.44)):
        w = solve(lambda w: hit_dist(w)[idx:].sum() / p0[idx:].sum(), g); r = hit_dist(w) @ np.arange(7) / .6 - 1
        need = int((norm.isf(.025 / M) + norm.isf(.2)) ** 2 * 9 / r ** 2)
        print(f"  {t}: needs +{r:.2%} on all six; one such number needs about {need:,} draws to detect")


# ------------------------------------------------------------------ main
def corrections(P):
    ids = sorted(P, key=P.get); M = len(ids); holm = {}; r = 0
    for k, i in enumerate(ids): r = max(r, (M - k) * P[i]); holm[i] = min(1., r)
    bh = {}; r = 1.
    for k in range(M, 0, -1): r = min(r, P[ids[k - 1]] * M / k); bh[ids[k - 1]] = r
    return ids, holm, bh


def main():
    t0 = time.time()
    o, g, c = load(DISC)
    fz = freeze(o, g); print("strongest lag", fz["lag"])
    P, D, X, H = run(o, g, c, 1, fz, N_SIM_DISC, SEED)
    P2, D2, X2, H2, F2 = run_eras(o, g, c, 1, N_SIM_DISC, SEED)
    rows = describe(P, D, fz)
    for tag, (a, b, name) in ERAS.items():
        rows += describe(P2, D2, F2[tag], tag, f"{a}-{b}", f" [draws {a}-{b}, {name}]")
    rows.append({"id": "MACHINE_CHI2", "claim": "Number frequencies differ between the two machines (before and from draw 1140)",
                 "statistic": "chi-square of number x machine", "direction": "+ (higher than fair)", "discovery_p": round(P2["MACHINE_CHI2"], 6)})
    P.update(P2); D.update(D2); X.update(X2)
    assert {r["id"] for r in rows} == set(P) and len(rows) == len(P)
    json.dump(rows, open(OUT, "w", encoding="utf-8"), indent=1)
    ids, holm, bh = corrections(P); M = len(ids)
    print(f"draws 1-{DISC}; {M} hypotheses; below 0.05 uncorrected: {sum(p < .05 for p in P.values())} (about {M*.05:.0f} expected);"
          f" survive Holm 5%: {sum(v < .05 for v in holm.values())}; survive BH 5%: {sum(v < .05 for v in bh.values())}")
    print("venue draws", {k: int((g == i).sum()) for i, k in enumerate(GROUPS)}, "unknown", int((g < 0).sum()), "cities", int(c.max() + 1))
    for i in ids:
        if P[i] < .05 or "NUM_" not in i:
            print(f"  {i:21s} {D[i]} p={P[i]:.5f} holm={holm[i]:.3f} bh={bh[i]:.3f} obs={X[i][0]:.6g} fair={X[i][1]:.6g}")
    print("counts", {int(i) + 1: int(fz["count"][i]) for i in np.argsort(-fz["count"])})
    print("hot", names(fz["hot"]), "| cold", names(fz["cold"]), "| pair", names(fz["pair"]), fz["pair_n"], "| first", names(fz["first"]), fz["first_n"])
    nb = H.shape[1]; e4 = nb * hypergeom.sf(3, 60, 6, 6)
    sd = np.sqrt(nb * 6 * .1 * .9 * 54 / 59)
    print(f"\n== Backtest == {nb} draws; random choice {.6*nb:.0f} hits, 95% range {.6*nb-1.96*sd:.0f}-{.6*nb+1.96*sd:.0f}; games with 4+ expected {e4:.2f}")
    rng = np.random.default_rng(SEED); h = onehot(o)[START - 1:]
    R = np.argsort(rng.random((nb, 60)), 1)[:, :6]; rr = np.take_along_axis(h, R, 1).sum(1)
    print(f"  one random player     hits {rr.sum()}  per draw {rr.mean():.4f}  4+ {(rr>=4).sum()}")
    for (k, w), r in zip(STRATS, H):
        i = sname(k, w); print(f"  {i:20s} hits {r.sum()}  per draw {r.mean():.4f}  vs random {r.mean()/.6-1:+.1%}  4+ {(r>=4).sum()}  p={P[i]:.3f}")
    null = backtest_null(1000, DISC, START - 1, WINS, KINDS, SEED + 7)
    best = H.sum(1).max(); print(f"  best strategy {best} hits; fair histories whose best of {len(STRATS)} is at least that: {np.mean(null.max(1) >= best):.3f}")
    for tag, (a, b, name) in ERAS.items():
        f, hh = F2[tag], H2[tag]; nb = hh.shape[1]; sd = np.sqrt(nb * 6 * .1 * .9 * 54 / 59)
        print(f"\n== {tag} {name}, draws {a}-{b} ==\ncounts", {int(i) + 1: int(f["count"][i]) for i in np.argsort(-f["count"])})
        print("hot", names(f["hot"]), "| cold", names(f["cold"]), "| pair", names(f["pair"]), f["pair_n"], "| first", names(f["first"]), f["first_n"], "| lag", f["lag"])
        print(f"backtest {nb} draws; random choice {.6*nb:.0f} hits, 95% range {.6*nb-1.96*sd:.0f}-{.6*nb+1.96*sd:.0f}")
        for (k, w), r in zip(STRATS, hh):
            i = tag + sname(k, w); print(f"  {i:20s} hits {r.sum()}  vs random {r.mean()/.6-1:+.1%}  4+ {(r>=4).sum()}  p={P[i]:.3f}")
        null = backtest_null(1000, b - a + 1, START - 1, WINS, KINDS, SEED + 8)
        best = hh.sum(1).max(); print(f"  best strategy {best} hits; fair histories whose best of {len(STRATS)} is at least that: {np.mean(null.max(1) >= best):.3f}")
    print(f"  [{time.time()-t0:.0f} s so far]")
    power_report(M, X["FREQ_CHI2"][0], DISC, True)
    power_report(M, X["M2_FREQ_CHI2"][0], DISC - MACHINE2 + 1, False)
    print(f"\n{time.time()-t0:.0f} s")


def selftest():
    """Simulated future draws only: fair ones must give flat p-values, a planted bias must be caught."""
    o, g, c = load(DISC); fz = freeze(o, g); m = 930
    d = {h["id"]: h["direction"][0] for h in json.load(open(OUT, encoding="utf-8"))}
    # venue labels for the invented draws: a block of real discovery labels
    gg, cc = np.r_[g, g[-m:]], np.r_[c, c[-m:]]
    A = []
    for s in range(60):
        x = np.r_[o, fair(m, seed_state(999, s))]
        P = run(x, gg, cc, DISC + 1, fz, 3000, 5000 + s, d)[0]
        P.update({i: v for i, v in run_eras(x, gg, cc, DISC + 1, 3000, 9000 + s, d)[0].items() if i.startswith("M2_")})
        A.append(list(P.values()))
    A = np.array(A); per = (A < .05).mean(0); k = list(P)
    print(f"fair: share of p<0.05 = {(A<.05).mean():.3f}, p<0.01 = {(A<.01).mean():.4f}, mean p = {A.mean():.3f}")
    print("highest false-alarm rates (60 runs):", sorted(((round(float(x), 3), i) for x, i in zip(per, k)), reverse=True)[:5])
    w = np.ones(60); w[fz["hot"]] = 1.4
    P = run(np.r_[o, weighted(m, w, seed_state(999, 1000))], gg, cc, DISC + 1, fz, 20000, 1, d)[0]
    print("planted: hot six with weight 1.4:", {i: P[i] for i in sorted(P, key=P.get)[:6]})


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
