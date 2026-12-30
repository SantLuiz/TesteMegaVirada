"""Physics agent: can any physical influence favour particular Mega-Sena numbers?

Run from the repo root:  .venv/Scripts/python.exe research/physics.py
Discovery uses draws 1-2169 only; load() stops reading the file at `last`.
confirm(first, last) is for the Coordinator. This script never calls it on 2170+.

Machine eras (secondary sources, see physics.md): draws 1-1139 used two drums of digit
balls (tens 0-5, units 0-9, 00 = 60); from 1140 one drum with 60 numbered balls. A per-ball
effect can only be carried by the balls of its own era, so the eras are tested separately.
"""
import os
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(_v, "4")
import csv, datetime as dt, itertools, json, math, sys, time, unicodedata
import numpy as np
from numba import njit
from scipy import stats

SEED, DISC, SPLIT = 20261230, (1, 2169), 1140
NSIM = 6000
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")

# ---------------------------------------------------------------- data
def load(first, last):
    rows = []
    with open(os.path.join(DATA, "draws.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            c = int(r["concurso"])
            if c > last:
                break                       # nothing after `last` is ever read
            if c >= first:
                rows.append((c, dt.date.fromisoformat(r["date"]), r["local"],
                             [int(r[f"o{i}"]) for i in range(1, 7)]))
    return rows

def venue(s):
    """-> (type, city, state); empty strings when the record has no venue."""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper().strip()
    if " EM " not in s or "," not in s:
        return "", "", ""
    v, c = s.split(" EM ", 1)
    c, _, uf = c.rpartition(",")
    return ("TRUCK" if v.startswith(("CAMINH", "CAINH")) else "FIXED"), c.strip(), uf.strip()

# Approximate latitude of each state capital: a stand-in for the town where the draw was held.
LAT = dict(AC=-10.0, AL=-9.7, AP=0.0, AM=-3.1, BA=-13.0, CE=-3.7, DF=-15.8, ES=-20.3, GO=-16.7,
           MA=-2.5, MT=-15.6, MS=-20.4, MG=-19.9, PA=-1.5, PB=-7.1, PR=-25.4, PE=-8.1, PI=-5.1,
           RJ=-22.9, RN=-5.8, RS=-30.0, RO=-8.8, RR=2.8, SC=-27.6, SP=-23.5, SE=-10.9, TO=-10.2)
REGION = {u: i for i, us in enumerate(("AC AP AM PA RO RR TO", "AL BA CE MA PB PE PI RN SE",
          "DF GO MT MS", "ES MG RJ SP", "PR RS SC")) for u in us.split()}

def moon(date):
    """(elongation rad, distance km), truncated Meeus series at 23:00 UTC (20:00 BRT, assumed)."""
    T = (date.toordinal() - 730120 + 23 / 24 - 0.5) / 36525     # ordinal 730120 = 2000-01-01
    r = math.radians
    D = r(297.8501921 + 445267.1114034 * T); M = r(357.5291092 + 35999.0502909 * T)
    m = r(134.9633964 + 477198.8675055 * T); F = r(93.2720950 + 483202.0175233 * T)
    s, c = math.sin, math.cos
    dl = (6.288774*s(m) + 1.274027*s(2*D-m) + .658314*s(2*D) + .213618*s(2*m) - .185116*s(M)
          - .114332*s(2*F) + .058793*s(2*D-2*m) + .057066*s(2*D-M-m) + .053322*s(2*D+m)
          + .045758*s(2*D-M) - .040923*s(M-m) - .034720*s(D) - .030383*s(M+m))
    dist = (385000.56 - 20905.355*c(m) - 3699.111*c(2*D-m) - 2955.968*c(2*D) - 569.925*c(2*m)
            + 48.888*c(M) + 246.158*c(2*D-2*m) - 152.138*c(2*D-M-m) - 170.733*c(2*D+m)
            - 204.586*c(2*D-M) - 129.620*c(M-m) + 108.743*c(D) + 104.755*c(M+m))
    return (D + r(dl) - r(1.914602*s(M) + .019993*s(2*M))) % (2*math.pi), dist

SOLAR = ["kp_sum", "Ap", "sunspot", "F107obs"]
_solar = None
def solar():
    global _solar
    if _solar is None:
        with open(os.path.join(DATA, "solar_daily.csv"), newline="") as f:
            _solar = {dt.date.fromisoformat(r["date"]): [float(r[k]) if r[k] != "" and float(r[k]) >= 0
                      else np.nan for k in SOLAR] for r in csv.DictReader(f)}
    return _solar

def covariates(rows):
    """{name: (n, k) array}; NaN = missing."""
    S, day, nan4 = solar(), dt.timedelta(1), [np.nan] * 4
    get = lambda d: S.get(d, nan4)
    dates = [r[1] for r in rows]
    lag0 = np.array([get(d) for d in dates]); lag1 = np.array([get(d - day) for d in dates])
    wk = np.array([[get(d - j * day) for j in range(1, 8)] for d in dates])
    ok = np.isfinite(wk); wk = np.where(ok, wk, 0).sum(1) / np.maximum(ok.sum(1), 1)
    wk[ok.sum(1) == 0] = np.nan
    X = {}
    for j, k in enumerate(SOLAR):
        X[f"{k}_day0"], X[f"{k}_lag1"], X[f"{k}_prev7"] = lag0[:, [j]], lag1[:, [j]], wk[:, [j]]
    mo = np.array([moon(d) for d in dates]); e, dist = mo.T
    yr = np.array([2 * math.pi * d.timetuple().tm_yday / 365.25 for d in dates])
    X["moon_phase"] = np.c_[np.cos(e), np.sin(e)]
    X["moon_distance"] = dist[:, None]
    X["tide_strength"] = np.abs((385000.56 / dist)**3 + .46 * np.exp(2j * e))[:, None]
    X["season"] = np.c_[np.cos(yr), np.sin(yr)]
    X["wear_time"] = np.array([[float(r[0])] for r in rows])
    v = [venue(r[2]) for r in rows]
    X["venue_truck"] = np.array([[np.nan if not a else float(a == "TRUCK")] for a, _, _ in v])
    X["venue_latitude"] = np.array([[LAT.get(u, np.nan)] for _, _, u in v])
    reg = np.array([REGION.get(u, -1) for _, _, u in v])
    X["venue_region"] = np.where(reg[:, None] < 0, np.nan, (reg[:, None] == np.arange(5)).astype(float))
    return X

def standard(x, sd=None):
    """Centre on this range; missing -> 0 (contributes nothing). sd may be frozen from discovery."""
    sd = np.nanstd(x, 0) if sd is None else sd
    return np.nan_to_num((x - np.nanmean(x, 0)) / np.where(sd > 0, sd, 1)), sd

# ---------------------------------------------------------------- ball features
NUM = np.arange(1, 61)
SEG = np.array([6, 2, 5, 5, 4, 5, 6, 3, 7, 6])            # seven-segment strokes = ink proxy
INK = (SEG[NUM // 10] + SEG[NUM % 10]).astype(float)      # labels 01..60
centre = lambda a: (a - a.mean()) / a.std()
INKZ, TREND = centre(INK), centre(NUM.astype(float)); QUAD = centre((NUM - 30.5)**2)
TENS, UNITS = (NUM // 10) % 6, NUM % 10

def indicator(D, single):
    """(n, m) indicators: 60 balls, or the 6 tens + 10 units digit balls for the two-drum era."""
    I = np.zeros((len(D), 60), np.float32); np.put_along_axis(I, D, 1, 1)
    if single:
        return I
    G = np.zeros((60, 16), np.float32)
    G[np.arange(60), TENS] = math.sqrt(.6); G[np.arange(60), 6 + UNITS] = 1
    return I @ G

# ---------------------------------------------------------------- simulation
@njit(cache=False)
def fair(nsim, n, seed):
    np.random.seed(seed)
    out = np.empty((nsim, n, 6), np.int64); p = np.arange(60)
    for s in range(nsim):
        for t in range(n):
            for i in range(6):
                j = np.random.randint(i, 60); p[i], p[j] = p[j], p[i]; out[s, t, i] = p[i]
    return out

@njit(cache=False)
def biased_counts(W, n, seed):
    """Counts per ball for each row of weights W, sequential drawing without replacement."""
    np.random.seed(seed)
    S = W.shape[0]; C = np.zeros((S, 60)); used = np.empty(6, np.int64)
    for s in range(S):
        w = W[s]; cum = np.cumsum(w)
        for t in range(n):
            k = 0
            while k < 6:                                   # rejection = correct conditional law
                j = min(np.searchsorted(cum, np.random.random() * cum[59], side='right'), 59)
                dup = False
                for q in range(k):
                    if used[q] == j: dup = True
                if not dup:
                    used[k] = j; C[s, j] += 1; k += 1
    return C

def counts(D):
    S = D.shape[0]
    return np.bincount((D + 60 * np.arange(S)[:, None, None]).ravel(), minlength=60 * S).reshape(S, 60)

def group(C, g, k):
    return C @ (np.asarray(g)[:, None] == np.arange(k)).astype(float)

def chi2(C):
    e = C.mean(1, keepdims=True); return ((C - e)**2 / e).sum(1)

# one-off statistics: name -> (era, kind, claim, statistic description)
ONE = {
 "ball_freq_chi2": ("single", "omni", "Some of the 60 balls are drawn more often (any cause: mass, size, wear)", "chi-square of the 60 ball counts"),
 "ball_freq_persist": ("single", "up", "Per-ball frequency deviations persist over time", "discovery: correlation of ball counts, first vs second half; confirmation: counts projected on the frozen discovery counts"),
 "ink_mass": ("single", "two", "Balls with more printed ink (digit stroke count) are drawn at a different rate", "covariance of ball count with stroke count of the label"),
 "load_trend": ("single", "two", "Number order (loading/rack position proxy) shifts frequency linearly", "covariance of ball count with number"),
 "load_edges": ("single", "two", "Balls at the ends of the number order differ from the middle", "covariance of ball count with (number-30.5)^2"),
 "load_first_ball": ("single", "two", "The first ball extracted remembers the loading order", "mean number of the first ball"),
 "load_adjacent": ("single", "two", "Neighbouring numbers, loaded together, come out together more or less often", "count of consecutive-number pairs within draws"),
 "extraction_order": ("single", "two", "Low or high numbers come out earlier within a draw", "sum of (position-3.5) x number"),
 "previous_draw": ("single", "two", "Balls drawn last time (handled, charged, reloaded last) come out more or less often", "numbers shared with the previous draw"),
 "colour_units": ("single", "omni", "Colour paint by last digit changes frequency", "chi-square over last digit; confirmation: projection on the frozen discovery pattern"),
 "colour_tens": ("single", "omni", "Colour paint by block of ten changes frequency", "chi-square over 01-10, 11-20, ...; confirmation: projection on the frozen discovery pattern"),
 "drum_tens": ("drums", "omni", "The six tens-digit balls of the old drum were unequal", "chi-square over tens digit"),
 "drum_units": ("drums", "omni", "The ten units-digit balls of the old drum were unequal", "chi-square over units digit"),
 "drum_tens_repeat": ("drums", "two", "A tens ball returned to the drum came out again too often or too rarely", "successive extractions with equal tens digit"),
 "drum_units_repeat": ("drums", "two", "A units ball returned to the drum came out again too often or too rarely", "successive extractions with equal units digit"),
}

def one_stats(D, era, froz=None):
    """D: (S, n, 6) of 0..59. froz: counts frozen from discovery -> projections for confirmation."""
    if era == "drums":
        C = counts(D); t, u = TENS[D], UNITS[D]
        return {"drum_tens": chi2(group(C, TENS, 6)), "drum_units": chi2(group(C, UNITS, 10)),
                "drum_tens_repeat": (t[:, :, 1:] == t[:, :, :-1]).sum((1, 2)).astype(float),
                "drum_units_repeat": (u[:, :, 1:] == u[:, :, :-1]).sum((1, 2)).astype(float)}
    C = counts(D); S, n, _ = D.shape; h = n // 2; B = (NUM - 1) // 10
    I = np.zeros((S, n, 60), bool); np.put_along_axis(I, D, True, 2)
    r = {"ball_freq_chi2": chi2(C), "ink_mass": C @ INKZ, "load_trend": C @ TREND, "load_edges": C @ QUAD,
         "load_first_ball": D[:, :, 0].mean(1) + 1.0,
         "load_adjacent": (I[:, :, 1:] & I[:, :, :-1]).sum((1, 2)).astype(float),
         "extraction_order": ((D + 1) * (np.arange(6) - 2.5)).sum((1, 2)),
         "previous_draw": (I[:, 1:] & I[:, :-1]).sum((1, 2)).astype(float)}
    if froz is None:
        a, b = counts(D[:, :h]).astype(float), counts(D[:, h:]).astype(float)
        a -= a.mean(1, keepdims=True); b -= b.mean(1, keepdims=True)
        r["ball_freq_persist"] = (a * b).sum(1) / np.sqrt((a**2).sum(1) * (b**2).sum(1))
        r["colour_units"], r["colour_tens"] = chi2(group(C, UNITS, 10)), chi2(group(C, B, 6))
    else:
        proj = lambda g, k: group(C, g, k) @ (group(froz, g, k)[0] - froz.sum() / k)
        r["ball_freq_persist"] = C @ (froz[0] - froz.mean())
        r["colour_units"], r["colour_tens"] = proj(UNITS, 10), proj(B, 6)
    return r

def one_null(n, era, seed, froz=None, nsim=NSIM):
    parts = [one_stats(fair(250, n, seed + i), era, froz) for i in range(nsim // 250)]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}

up = lambda o, s: (1 + (s >= o - 1e-9).sum()) / (1 + len(s))
lo = lambda o, s: (1 + (s <= o + 1e-9).sum()) / (1 + len(s))

# ---------------------------------------------------------------- covariate tests
def slopes(X, names, I, sds=None):
    Z, own, sd = [], [], {}
    for i, k in enumerate(names):
        z, sd[k] = standard(X[k], None if sds is None else sds[k])
        Z.append(z); own += [i] * z.shape[1]
    Z = np.concatenate(Z, 1).astype(np.float32)
    return Z, np.array(own), sd, I - I.mean(0)

def cov_null(Z, J, seed, reduce, nsim=NSIM):
    """Same row permutation for all covariates, so their correlation is preserved."""
    rng = np.random.default_rng(seed)
    return np.array([reduce(Z.T @ J[rng.permutation(len(J))]) for _ in range(nsim)])

def era_rows(rows, era):
    return [r for r in rows if (r[0] >= SPLIT) == (era == "single")]

def arr(rows):
    return np.array([r[3] for r in rows]) - 1

def discovery(disc=DISC, nsim=NSIM, rows=None):
    """Runs every hypothesis on the discovery range. Returns results and the frozen patterns."""
    assert disc[1] <= DISC[1]
    rows = load(*disc) if rows is None else rows
    res, frozen = {}, {}
    for e, era in enumerate(("single", "drums")):
        R = era_rows(rows, era); D = arr(R)
        obs = one_stats(D[None], era); nul = one_null(len(D), era, SEED + 1000 * e, nsim=nsim)
        for k, s in nul.items():
            o, kind = obs[k][0], ONE[k][1]; z = (o - s.mean()) / s.std()
            p = up(o, s) if kind in ("omni", "up") else min(1, 2 * min(up(o, s), lo(o, s)))
            res[k] = dict(p=p, stat=float(o), null=float(s.mean()), z=float(z)); frozen[k] = 1 if z >= 0 else -1
        X = covariates(R); names = list(X)
        Z, own, sd, J = slopes(X, names, indicator(D, era == "single"))
        q = lambda S: np.bincount(own, (S**2).sum(1), len(names))
        o, s = q(Z.T @ J), cov_null(Z, J, SEED + 7 + e, q, nsim)
        for i, k in enumerate(names):
            res[f"{era}_{k}"] = dict(p=up(o[i], s[:, i]), stat=float(o[i] / s[:, i].mean()), null=1.0,
                                     z=float((o[i] - s[:, i].mean()) / s[:, i].std()))
        frozen[era] = dict(S=Z.T @ J, sd=sd, C=counts(D[None]).astype(float), n=len(D))
    return res, frozen

def _confirm(rows, frozen, nsim=NSIM):
    out = {}
    for e, era in enumerate(("single", "drums")):
        R = era_rows(rows, era); fz = frozen[era]
        ids = [k for k in ONE if ONE[k][0] == era]
        if len(R) < 30:                                     # machine no longer exists in this range
            out.update({k: 1.0 for k in ids}); out.update({f"{era}_{k}": 1.0 for k in fz["sd"]}); continue
        D = arr(R)
        o = one_stats(D[None], era, fz["C"]); s = one_null(len(D), era, SEED + 50000 + 1000 * e, fz["C"], nsim)
        for k in ids:
            down = ONE[k][1] == "two" and frozen[k] < 0
            out[k] = float((lo if down else up)(o[k][0], s[k]))
        X = covariates(R); names = list(X)
        Z, own, _, J = slopes(X, names, indicator(D, era == "single"), fz["sd"])
        q = lambda S: np.bincount(own, (S * fz["S"]).sum(1), len(names))
        ob, nu = q(Z.T @ J), cov_null(Z, J, SEED + 60000 + e, q, nsim)
        for i, k in enumerate(names):
            out[f"{era}_{k}"] = float(up(ob[i], nu[:, i]))
    return out

def confirm(first, last):
    """{id: one-sided p} for draws first..last, in the direction frozen on draws 1-2169.

    Ranges overlapping 1-2169 are refused, because the frozen patterns come from there.
    Two-drum hypotheses return 1.0 (cannot be confirmed) when the range has no such draws.
    """
    if first <= DISC[1]:
        raise ValueError("confirm() needs draws after 2169; the frozen patterns come from 1-2169")
    frozen = discovery(nsim=250)[1]                         # covariances and counts are exact, no simulation
    with open(os.path.join(HERE, "hypotheses_physics.json"), encoding="utf-8") as f:
        for h in json.load(f):                              # directions come from the frozen file
            if h["id"] in ONE:
                frozen[h["id"]] = -1 if h["direction"].startswith("lower") else 1
    return _confirm(load(first, last), frozen)

# ---------------------------------------------------------------- part A
def magnitudes():
    m, d, g0 = 0.066, 0.050, 9.80665                        # Caixa: 66 g, 50 mm
    V, A, W = math.pi * d**3 / 6, math.pi * d**2 / 4, m * g0
    gl = lambda L: 9.7803253359 * (1 + .00193185265241 * math.sin(math.radians(L))**2) / math.sqrt(
        1 - .00669437999013 * math.sin(math.radians(L))**2)
    GMm, GMs = 4.9048695e12, 1.32712440018e20; R = 6.371e6; v = 2.0
    E = 3e6; q = 8.8541878e-12 * E * math.pi * d**2          # air-breakdown surface charge, sphere
    img = q**2 / (4 * math.pi * 8.8541878e-12 * d**2)        # two equal charges in contact
    ink = 1e-9 * 1100                                        # kg per mm3 at 1.1 g/cm3 (assumed)
    seg = 8 * 2 * 0.02 * ink                                 # stroke 8 x 2 mm, 20 um film (assumed)
    print("\nPART A  force / weight; 'common' acts on every ball alike")
    print(f"  implied ball density {m/V/1000:.3f} g/cm3")
    T = [("g, lat 2.8N to 30S (common)", (gl(-30) - gl(2.8)) / g0),
         ("g, altitude 0 to 1100 m (common)", 2 * 1100 / R),
         ("lunar tide, max (common)", 2 * GMm * R / 3.844e8**3 / g0),
         ("solar tide, max (common)", 2 * GMs * R / 1.495978707e11**3 / g0),
         ("sunlight pressure, full sun, absorbed (common; zero indoors)", 1361 / 299792458 * A / W),
         ("Coriolis at 2 m/s, max (common)", 2 * 7.2921e-5 * v / g0),
         ("air buoyancy, 1.2 kg/m3 (common)", 1.2 * V / m),
         ("air buoyancy change for 10% air density (common)", .12 * V / m),
         ("air drag at 2 m/s, Cd 0.47 (common)", .5 * 1.2 * .47 * A * v * v / W),
         ("magnetic storm 500 nT on rubber, chi 1e-5, gradient 1 uT/m", 1e-5 * V * 500e-9 / (4e-7 * math.pi) * 1e-6 / W),
         ("buoyancy between balls 0.1 mm apart in diameter", 1.2 * V * 3 * .1 / 50 / m),
         ("drag between balls 0.1 mm apart in diameter", .5 * 1.2 * .47 * A * v * v / W * 2 * .1 / 50),
         ("ink, one set of digits, largest minus smallest label", seg * np.ptp(INK) / m),
         ("mass difference of 0.1 g (illustration, not a specification)", .1 / 66),
         ("static, both balls at air-breakdown charge, touching", img / W),
         ("static, both at 1% of that charge", img / W * 1e-4)]
    for n, x in T: print(f"  {n:64s} {x:9.2e}")
    # chaos: an offset grows about 2L/r per collision for spheres of radius r and free path L
    r, L, rate = d / 2, .10, 10.0                            # path 10 cm, 10 collisions/s: assumed
    k = 1 + 2 * L / r
    print(f"  chaos (free path 10 cm, 10 collisions/s, assumed): growth x{k:.0f} per collision")
    for n, a in (("lunar tide", 1.1e-6), ("1e-9 of g", 1e-8)):
        d0 = .5 * a / rate**2
        print(f"    {n}: offset {d0:.1e} m reaches a ball radius after {math.log(r/d0)/math.log(k):.1f} collisions")
    print(f"    to predict 10 s of mixing, positions needed to 1 part in 10^{10*rate*math.log10(k):.0f} of a ball radius")
    return seg * np.ptp(INK) / m

# ---------------------------------------------------------------- power and gain
FAIR126 = 126 / math.comb(60, 6)
SUB = np.array(list(itertools.combinations(range(16), 6)))
def e6(w):
    e = np.zeros(7); e[0] = 1
    for x in w: e[1:] += x * e[:-1].copy()
    return e[6]
def gain(score, w):
    """Chance of the sena, relative to fair, for the 126 games best by `score` if the truth is w."""
    top = np.argsort(-score, kind="stable")[:16]
    best = np.argsort(-score[top][SUB].sum(1), kind="stable")[:126]
    return np.exp(np.log(w[top])[SUB[best]].sum(1)).sum() / e6(w) / FAIR126

def power(n, chi_obs, alpha_c, nsim=600):
    rng = np.random.default_rng(SEED + 99)
    base = chi2(biased_counts(np.ones((20000, 60)), n, SEED + 98))
    c05, cc = np.quantile(base, [.95, 1 - alpha_c])
    print(f"\nPOWER, single-drum era, n={n} draws; s = SD of log selection weight between balls")
    print("     s   power(.05)  power(corrected)  P(chi2<=observed)  gain:known weights  gain:chosen from data")
    tab = []
    for s in (0, .01, .02, .03, .05, .06, .07, .08, .10, .12, .15, .20):
        W = np.exp(s * rng.standard_normal((nsim, 60))); C = biased_counts(W, n, int(1000 * s) + 5)
        x = chi2(C); jit = C + 1e-6 * rng.random(C.shape)
        t = (s, (x > c05).mean(), (x > cc).mean(), (x <= chi_obs).mean(),
             np.mean([gain(np.log(w) if s else c, w) for w, c in zip(W, jit)]),
             np.mean([gain(c, w) for w, c in zip(W, jit)]))
        tab.append(t); print("  %.2f %10.3f %14.3f %17.3f %19.2f %20.2f" % t)
    T = np.array(tab)
    at = lambda col, y: float(np.interp(y, T[:, col], T[:, 0]))
    print(f"  detectable with 80% power: s={at(1,.8):.3f} at .05, s={at(2,.8):.3f} corrected")
    ub = float(np.interp(-.05, -T[:, 3], T[:, 0]))
    print(f"  95% upper limit on s from the observed chi-square ({chi_obs:.1f}): {ub:.3f}")
    print(f"  s that would raise 1 in 397,332 by 10% / 25% / 100%: known weights "
          + " / ".join(f"{at(4,y):.3f}" for y in (1.1, 1.25, 2)) + "; chosen from data "
          + " / ".join(f"{at(5,y):.3f}" for y in (1.1, 1.25, 2)))
    print("  mass spread (SD, g) giving those s if ln(weight) = k * dm/m, k assumed:")
    for k in (1, 3, 10):
        print(f"    k={k:2d}: detectable {at(2,.8)/k*66:.2f} g; upper limit {ub/k*66:.2f} g; +10% (known) {at(4,1.1)/k*66:.3f} g")
    se = .3 / math.sqrt(n) / .1; z = stats.norm.ppf
    print(f"  one ball: 80%-power relative bias {100*se*(z(.975)+z(.8)):.0f}% if named in advance, "
          f"{100*se*(z(1-.025/60)+z(.8)):.0f}% if searched among 60")

def mde_cov(n, alpha, era):
    df, m = (59, 60) if era == "single" else (14, 16)
    c = stats.chi2.ppf(1 - alpha, df)
    from scipy.optimize import brentq
    ncp = brentq(lambda L: stats.ncx2.sf(c, df, L) - .8, .1, 500)
    return math.sqrt(ncp / (n * 60 * .01 / (.09 * 60 / 59))) if era == "single" else None

# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    e, d = moon(dt.date(2016, 11, 14)); print(f"Moon check 2016-11-14 23h UTC: {math.degrees(e):.1f} deg, {d:.0f} km")
    ink_eps = magnitudes()
    res, frozen = discovery()
    ids = list(res); p = np.array([res[i]["p"] for i in ids]); m = len(p); o = np.argsort(p)
    holm = np.empty(m); holm[o] = np.minimum(1, np.maximum.accumulate((m - np.arange(m)) * p[o]))
    print(f"\nPART B  {m} hypotheses, draws 1-2169; single drum n={frozen['single']['n']}, two drums n={frozen['drums']['n']}")
    print("  covariate rows: stat = pattern strength / its permutation mean")
    print(f"  {'id':28s}{'stat':>10s}{'null':>10s}{'z':>7s}{'p':>9s}{'Holm p':>9s}")
    for i in o: r = res[ids[i]]; print(f"  {ids[i]:28s}{r['stat']:10.3f}{r['null']:10.3f}{r['z']:7.2f}{p[i]:9.4f}{holm[i]:9.3f}")
    print(f"  p<.05: {(p<.05).sum()} (expected {m*.05:.1f}); survive Holm at .05: {(holm<.05).sum()}")
    nS = frozen["single"]["n"]; cS = frozen["single"]["C"][0]
    for k, f in (("ink", INKZ), ("number trend", TREND)):
        b = (cS @ f) / 60 / cS.mean(); se = 1 / math.sqrt(60 * cS.mean() / .9 * 59 / 60)
        print(f"  {k}: {100*b:+.2f}% frequency per SD of the feature, SE {100*se:.2f}%, detectable (80%, .05) {100*se*2.8:.1f}%")
    print(f"  ink stroke SD {INK.std():.2f} of range {np.ptp(INK):.0f}; assumed mass range/ball mass {ink_eps:.1e}")
    print(f"  covariates, single drum: detectable spread of per-ball slopes {100*mde_cov(nS,.05,'single'):.1f}% per SD at .05, "
          f"{100*mde_cov(nS,.05/m,'single'):.1f}% corrected")
    power(nS, res["ball_freq_chi2"]["stat"], .05 / m)
    H = []
    for i in ids:
        if i in ONE:
            era, kind, claim, st = ONE[i]
            dr = {"omni": "greater than chance", "up": "positive"}.get(kind) or ("higher than chance" if frozen[i] > 0 else "lower than chance")
        else:
            era, name = i.split("_", 1)
            claim = f"{name} changes which {'balls' if era == 'single' else 'digit balls'} are drawn"
            st = "sum over balls of squared covariance with the covariate; confirmation: covariances projected on the frozen discovery pattern"
            dr = "same per-ball pattern as in discovery (positive projection)"
        claim += " [draws from 1140, one drum]" if era == "single" else " [draws 1-1139, two digit drums; cannot be confirmed on later draws]"
        if i.endswith("_day0"): claim += " [same-day value: not fully known before betting closes]"
        H.append(dict(id=i, claim=claim, statistic=st, direction=dr, discovery_p=round(res[i]["p"], 5)))
    with open(os.path.join(HERE, "hypotheses_physics.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(H, f, indent=1, ensure_ascii=False); f.write("\n")
    print(f"\n{time.time()-t0:.0f} s")

if __name__ == "__main__":
    main()
