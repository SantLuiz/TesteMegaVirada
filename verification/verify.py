"""Independent verification. Run from the repo root: .venv/Scripts/python.exe verification/verify.py
Own code throughout; the only project import is popularity_model.score_many (check 3a).
Prints counts and summary figures only, never a private game."""
import csv, json, os, re, subprocess, sys, time
for v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "NUMBA_NUM_THREADS"): os.environ[v] = "4"
sys.dont_write_bytecode = True
from collections import Counter
from itertools import combinations
from math import comb
import numpy as np, numba as nb
from scipy.optimize import minimize
from scipy.special import gammaln
from scipy.stats import chi2, norm

T0 = time.time(); TOT = comb(60, 6)
FILES = dict(backup="data/current_games.csv", A="games/private/set_A_max_chance.csv", B="games/private/set_B_bigger_share.csv")
SETS = {k: [tuple(int(x) for x in l.split(",")) for l in open(f) if l.strip()] for k, f in FILES.items()}
def say(*a): print(*a, flush=True)

say("== 1 validity")
for k, g in SETS.items():
    s = [set(x) for x in g]; ov = Counter(len(a & b) for a, b in combinations(s, 2))
    use = Counter(v for x in g for v in x)
    ok = all(len(x) == 6 and all(x[i] < x[i + 1] for i in range(5)) and 1 <= x[0] and x[5] <= 60 for x in g)
    say(k, "games", len(g), "distinct", len(set(g)), "well formed", ok, "overlaps", dict(sorted(ov.items())), "in backup", len(set(g) & set(SETS["backup"])),
        "numbers used", len(use), "uses per number", min(use.get(i, 0) for i in range(1, 61)), "-", max(use.values()))
say("A and B share", len(set(SETS["A"]) & set(SETS["B"])), "games")

say("== 2 exact counts (union of 60-bit draw masks)")
for k, g in SETS.items():
    hit = {4: [], 5: [], 6: []}
    for x in g:
        out = [v for v in range(60) if v + 1 not in x]
        o1 = np.array([1 << v for v in out], np.int64)
        i, j = np.triu_indices(54, 1); o2 = o1[i] + o1[j]
        for h, o in ((4, o2), (5, o1), (6, np.zeros(1, np.int64))):
            for c in combinations(x, h): hit[h].append(sum(1 << (v - 1) for v in c) + o)
    n6 = np.unique(np.concatenate(hit[6])); n5 = np.unique(np.concatenate(hit[5] + hit[6])); n4 = np.unique(np.concatenate(hit[4] + hit[5] + hit[6]))
    say(k, "4+", len(n4), "5+", len(n5), "6", len(n6), "chance of any prize %.4f%%" % (100 * len(n4) / TOT))

# ------------------------------------------------------------------ 3
R = list(csv.DictReader(open("data/draws.csv", encoding="utf-8"))); n = len(R)
D = np.sort(np.array([[int(r[f"o{i}"]) for i in range(1, 7)] for r in R]), 1)
col = lambda c: np.array([float(r[c] or 0) for r in R])
W = {k: col(f"win{k}") for k in (4, 5, 6)}; pr4, rev = col("prize4"), col("revenue"); C = np.arange(1, n + 1)
P = {4: 15 * 1431 / TOT, 5: 324 / TOT, 6: 1 / TOT}
LAM = 508.7e6 / TOT; AL = .57
def share(m, al=AL):
    """E[1/(1+K)], K ~ NB(mean m, dispersion al), by direct summation."""
    m = np.atleast_1d(m); k = np.arange(4000)[:, None]; r = 1 / al
    lp = gammaln(k + r) - gammaln(r) - gammaln(k + 1) + r * np.log(r / (r + m)) + k * np.log(m / (r + m))
    return (np.exp(lp) / (1 + k)).sum(0)
sys.path.insert(0, "research")
from popularity_model import score_many
S = {k: score_many(np.array(g)) for k, g in SETS.items()}
say("== 3a project model")
for k, s in S.items():
    f = np.maximum(s, -1.9)
    say(k, "share %.4f" % share(LAM * np.exp(f)).mean(), "mean popularity %.3f" % np.exp(f).mean(), "score min/median/max", np.round([s.min(), np.median(s), s.max()], 2), "below -1.9:", int((s < -1.9).sum()))
past = score_many(D); rnd = score_many(np.random.default_rng(5).random((400000, 60)).argpartition(6, 1)[:, :6] + 1)
say("past draws' own scores: min %.2f, 1%% %.2f, 5%% %.2f, median %.2f" % (past.min(), *np.quantile(past, [.01, .05, .5])))
for k, s in S.items():
    say(k, "games below lowest past draw", int((s < past.min()).sum()), "below past 1%", int((s < np.quantile(past, .01)).sum()), "below past 5%", int((s < np.quantile(past, .05)).sum()),
        "| median percentile among random games %.3f%%" % (100 * np.mean(rnd < np.median(s))))

say("== 3b own simple model: 60 number effects, 4-hit winners, draws 1-2169")
# y = ln(4-hit winners / 4-hit pool) = -ln(prize4); an intercept per 50 draws absorbs price and rule changes
X = np.zeros((n, 60)); X[np.arange(n)[:, None], D - 1] = 1
def simple(idx, block=50):
    y = -np.log(pr4[idx]); b = C[idx] // block; Xc = X[idx].copy()
    for u in np.unique(b): m = b == u; y[m] -= y[m].mean(); Xc[m] -= Xc[m].mean(0)
    w = np.linalg.solve(Xc.T @ Xc + 2 * np.eye(60), Xc.T @ y); w -= w.mean()
    return w / (4 / 6 - 2 / 54)          # 4-hit counts keep this part of a number effect
ok = pr4 > 0; say("draws without a 4-hit prize:", int((~ok).sum()))
w = simple(np.where(ok & (C <= 2169))[0])
G = np.random.default_rng(6).random((400000, 60)).argpartition(6, 1)[:, :6]
const = -np.log(np.exp(w[G].sum(1)).mean())
simp = lambda g: const + w[np.asarray(g) - 1].sum(1)
sp = simp(D); SS = {k: simp(g) for k, g in SETS.items()}; srnd = const + w[G].sum(1)
say("correlation with project model on random games %.3f" % np.corrcoef(srnd, score_many(G + 1))[0, 1])
for k, s in SS.items():
    say(k, "simple score min/median/max", np.round([s.min(), np.median(s), s.max()], 2), "share, no floor %.4f" % share(LAM * np.exp(s)).mean(), "mean popularity %.3f" % np.exp(s).mean(),
        "below lowest past", int((s < sp.min()).sum()), "below past 1%", int((s < np.quantile(sp, .01)).sum()), "below past 5%", int((s < np.quantile(sp, .05)).sum()))
price = np.select([C >= 2886, C >= 2588, C >= 2207, C >= 1708], [6., 5., 4.5, 3.5], np.nan)
te = np.where(C >= 2170)[0]; bets = rev / price
say("test draws with no revenue", int((rev[te] <= 0).sum()))
te = te[rev[te] > 0]; lev = {k: W[k][te].sum() / (bets[te] * P[k]).sum() for k in (4, 5, 6)}; say("overall winners / expected", {k: round(v, 3) for k, v in lev.items()})
def table(sc, idx, qs, name):
    for lo, hi in zip(qs[:-1], qs[1:]):
        q = np.quantile(sc[idx], [lo, hi]); s = idx[(sc[idx] >= q[0]) & ((sc[idx] < q[1]) | (hi == 1))]
        E = {k: bets[s] * P[k] for k in (5, 6)}
        x = W[6][s].sum(); rng = np.random.default_rng(1); bs = [(lambda j: W[6][s][j].sum() / E[6][j].sum())(rng.integers(0, len(s), len(s))) for _ in range(2000)]
        say(f"  {name} {100*lo:.0f}-{100*hi:.0f}%", "draws", len(s), "score %.2f..%.2f" % tuple(q), "| 6-hit %d/%.0f=%.2f [%.2f-%.2f]" % (x, E[6].sum(), x / E[6].sum(), *np.quantile(bs, [.025, .975])),
            "5-hit ratio %.2f" % (W[5][s].sum() / E[5].sum()), "simple prediction for 6 %.2f" % ((E[6] * np.exp(sp[s])).sum() / E[6].sum()))
table(sp, te, [0, .05, .1, .2, .4, .6, .8, 1], "simple score")

def nll(y, m, al): r = 1 / al; return -(gammaln(y + r) - gammaln(r) + r * np.log(r / (r + m)) + y * np.log(m / (r + m))).sum()
def fitq(sc, idx, q=None, tier=6):
    """winners ~ NB(E * level * (q + (1-q) * exp(slope*score) / mean over random games)). q = share of bets that are uniform."""
    y, E, s = W[tier][idx], bets[idx] * P[tier], sc[idx]; ref = srnd if sc is sp else rnd
    def f(t):
        qq = q if q is not None else 1 / (1 + np.exp(-t[3]))
        pop = np.exp(t[1] * s) / np.exp(t[1] * ref[:100000]).mean()
        return nll(y, E * np.exp(t[0]) * (qq + (1 - qq) * pop), np.exp(t[2]))
    r = min((minimize(f, [0, a, -.6] + ([-1.] if q is None else []), method="Nelder-Mead", options=dict(maxiter=4000, xatol=1e-4, fatol=1e-4)) for a in (1., 2.)), key=lambda z: z.fun)
    return r.fun, r.x
bet_all = np.where(np.isfinite(price) & (rev > 0), bets, np.nan); wide = np.where(np.isfinite(bet_all))[0]
say("draws with revenue and a sourced price (1708 on):", len(wide))
say("== 3c how low can popularity go? q = part of bets spread evenly over all games")
for name, sc, ss, idx in (("simple, 2170-3099", sp, SS, te), ("project score, 1708-3099", past, S, wide)):
    grid = np.arange(0, .85, .05); L = [fitq(sc, idx, q) for q in grid]; best = min(l[0] for l in L)
    good = [q for q, l in zip(grid, L) if 2 * (l[0] - best) < 3.84]
    say(name, "| best q %.2f, 95%% range %.2f-%.2f" % (grid[int(np.argmin([l[0] for l in L]))], min(good), max(good)))
    for q in sorted({0., round(float(grid[int(np.argmin([l[0] for l in L]))]), 2), round(max(good), 2)}):
        l = L[int(round(q / .05))][1]; ref = srnd if sc is sp else rnd; d = np.exp(l[1] * ref[:100000]).mean(); al = np.exp(l[2])
        lowest = np.quantile(sc[idx], .01)
        out = []
        for k in ("backup", "A", "B"):
            pop = lambda s: q + (1 - q) * np.exp(l[1] * s) / d
            out.append(f"{k} {share(LAM*pop(np.maximum(ss[k],-1.9))).mean():.3f} (clipped at past 1%: {share(LAM*pop(np.maximum(ss[k],lowest))).mean():.3f})")
        say("  q=%.2f slope %.2f dispersion %.2f:" % (q, l[1], al), "; ".join(out))

say("== 3d empirical ratios at low project scores; note its fit used 4-hit counts from these draws")
order = wide[np.argsort(past[wide])]
floors = {}
for m in (25, 50, 100, 200):
    s = order[:m]; E = bets[s] * P[6]; rng = np.random.default_rng(2); j = rng.integers(0, m, (4000, m)); bs = W[6][s][j].sum(1) / E[j].sum(1)
    floors[m] = (W[6][s].sum() / E.sum(), np.quantile(bs, .975))
    say(f"  lowest {m} draws, score <= {past[s].max():.2f}: 6-hit {W[6][s].sum():.0f}/{E.sum():.1f} = {floors[m][0]:.2f} [{np.quantile(bs,.025):.2f}-{floors[m][1]:.2f}], predicted {(E*np.exp(past[s])).sum()/E.sum():.2f}; 5-hit {W[5][s].sum()/(bets[s]*P[5]).sum():.2f}")
for lab, fl in [("claimed floor -1.9", np.exp(-1.9))] + [(f"floor = ratio in lowest {m}", floors[m][0]) for m in (50, 100, 200)] + [("floor = upper 95% of lowest 50", floors[50][1]), ("floor = upper 95% of lowest 100", floors[100][1])]:
    say(f"  {lab} ({fl:.2f}):", {k: round(float(share(LAM * np.maximum(np.exp(S[k]), fl)).mean()), 3) for k in S})
say("  dispersion / volume sensitivity (floor -1.9):", {(al, v): {k: round(float(share(LAM * v * np.exp(np.maximum(S[k], -1.9)), al).mean()), 3) for k in S} for al in (.3, .57, .9) for v in (1, 1.3)})

say("== 3e does the pair part of the project score carry over to 6-hit winners?")
m = json.load(open("research/popularity_model.json")); num = np.array(m["number"])
NUM = lambda g: num[np.asarray(g) - 1].sum(1); a_, b_ = NUM(D), past - NUM(D)
def f(t, i, tier): return nll(W[tier][i], bets[i] * P[tier] * np.exp(t[0] + t[1] * a_[i] + t[2] * b_[i]), np.exp(t[3]))
for lab, i in (("1708-3099", wide), ("2170-3099", te)):
    r = minimize(f, [0, 1, 1, -.6], args=(i, 6), method="Nelder-Mead", options=dict(maxiter=5000, xatol=1e-5, fatol=1e-5)); r0 = minimize(lambda t: f([t[0], t[1], 0, t[2]], i, 6), [0, 1, -.6], method="Nelder-Mead", options=dict(maxiter=5000, xatol=1e-5, fatol=1e-5))
    lr = 2 * (r0.fun - r.fun); say(f"  {lab}: number slope {r.x[1]:.2f}, pair slope {r.x[2]:.2f}, dispersion {np.exp(r.x[3]):.2f}, LR for pair part {lr:.1f} p={chi2.sf(max(lr,0),1):.4f}")
for k, g in list(SETS.items()) + [("past draws", D)]: say("  ", k, "mean number part %.2f, mean pair part incl. constant %.2f" % (NUM(g).mean(), (score_many(np.array(g)) - NUM(g)).mean()))

say("== 3f same mixture on all three tiers, averaged over the games that would win (project score, 1708-3099)")
i4, j4 = np.triu_indices(54, 1); VIR = np.array([(r["date"][5:] == "12-31") or r["concurso"] == "2955" for r in R])
def winners_scores(d, k):
    out = np.setdiff1d(np.arange(1, 61), d); g = []
    if k == 6: return past[[int(np.where((D == d).all(1))[0][0])]]
    for c in combinations(d.tolist(), k):
        o = out[:, None] if k == 5 else np.c_[out[i4], out[j4]]
        g.append(np.c_[np.tile(c, (len(o), 1)), o])
    return score_many(np.concatenate(g))
SL = np.arange(.6, 4.01, .2); QG = np.arange(0, .85, .05); dn = np.array([np.exp(a * rnd).mean() for a in SL]); ER = np.searchsorted([2207, 2588, 2886], C, side="right")
def tier_profile(k, idx, M):
    """profile over q; for each (q, slope): NB with own level per price era and free dispersion"""
    y, E = W[k][idx], bets[idx] * P[k]; best = {}
    for q in QG:
        c = []
        for a in range(len(SL)):
            mu = E * (q + (1 - q) * M[:, a] / dn[a])
            for e in np.unique(ER[idx]): s = ER[idx] == e; mu[s] *= y[s].sum() / mu[s].sum()
            c.append(min((nll(y, mu, al), al) for al in np.geomspace(.003, 1.5, 40)) + (SL[a],))
        best[q] = min(c)
    return best
for k in (6, 5, 4):
    M = np.array([[np.exp(a * s).mean() for a in SL] for s in (winners_scores(D[i], k) for i in wide)])
    for lab, keep in (("all", np.ones(len(wide), bool)), ("without Viradas", ~VIR[wide]), ("without the 20 highest scores", np.argsort(np.argsort(-past[wide])) >= 20)):
        b = tier_profile(k, wide[keep], M[keep]); lo = min(v[0] for v in b.values()); q1 = min(b, key=lambda q: b[q][0]); good = [q for q in b if 2 * (b[q][0] - lo) < 3.84]; a = b[q1][2]; d = dn[list(SL).index(a)]
        sh = {x: round(float(share(LAM * (q1 + (1 - q1) * np.exp(a * np.maximum(S[x], -1.9)) / d)).mean()), 3) for x in S}
        say(f"  {k}-hit, {lab}: best q {q1:.2f} (95% {min(good):.2f}-{max(good):.2f}), slope {a:.1f}, dispersion {b[q1][1]:.3f}, LR against q=0 {2*(b[0.][0]-lo):.1f}; share at best q {sh}")
s = order[:100]; say("  lowest 100 draws: largest jackpot counts", np.sort(W[6][s])[::-1][:6].astype(int), "; ratio without the largest draw %.2f" % ((W[6][s].sum() - W[6][s].max()) / (bets[s].sum() - bets[s][W[6][s].argmax()]) / P[6]))

# ------------------------------------------------------------------ 4
say("== 4 confirmation")
c1 = np.bincount(D[1139:2169].ravel(), minlength=61)[1:]; c2 = np.bincount(D[2169:].ravel(), minlength=61)[1:]
z = (c1 - 103) / np.sqrt(1030 * .1 * .9); obs = int((c1 * c2).sum()); N2 = 930
say("statistic (sum of z over drawn numbers) %.3f, null mean 0" % (z * c2).sum(), "correlation of counts %.3f" % np.corrcoef(c1, c2)[0, 1])
sd = np.sqrt(N2 * 6 * 54 / 60 * z.var(ddof=1)); say("normal approximation p = %.3g (%.2f sd)" % (norm.sf((z * c2).sum() / sd), (z * c2).sum() / sd))
lo = int(c1.min()); u = c1 - lo; dp = np.zeros((7, 6 * u.max() + 1)); dp[0, 0] = 1    # exact law of one draw, then N2-fold convolution
for v in u:
    for k in range(6, 0, -1): dp[k, v:] += dp[k - 1, :dp.shape[1] - v]
pmf = dp[6] / TOT; assert abs(pmf.sum() - 1) < 1e-12
L_ = 1 << int(np.ceil(np.log2(N2 * len(pmf)))); full = np.fft.irfft(np.fft.rfft(pmf, L_) ** N2, L_); p_ex = full[obs - 6 * N2 * lo:].sum(); say("exact p = %.4g" % p_ex)
@nb.njit(parallel=True)
def sim(w, reps, nd, seed):
    out = np.empty(reps, np.int64)
    for r in nb.prange(reps):
        np.random.seed(seed + r); t = 0; p = np.arange(60)
        for _ in range(nd):
            for i in range(6):
                j = i + np.random.randint(60 - i); p[i], p[j] = p[j], p[i]; t += w[p[i]]
        out[r] = t
    return out
M = 400000; x = int((sim(c1.astype(np.int64), M, N2, 1000) >= obs).sum()); say(f"own simulation: {x} of {M} fair histories at least as high, p = {(x+1)/(M+1):.3g}")
J = json.load(open("research/confirmation.json")); res = J["results"]; p = np.array([r["p"] for r in res]); o = np.argsort(p, kind="stable"); K = len(p)
h = np.maximum.accumulate(np.minimum(1, p[o] * (K - np.arange(K)))); say("Holm: hypotheses", K, "max difference from file %.2g" % np.abs(h - np.array([r["p_holm"] for r in res])[o]).max(), "smallest", res[o[0]]["id"], "%.4f" % h[0], "passing 0.01:", int((h < .01).sum()))
ids = {f"{a}:{q['id']}" for a in ("history", "physics") for q in json.load(open(f"research/hypotheses_{a}.json", encoding="utf-8"))}
say("ids match hypothesis files", ids == {r["id"] for r in res}, "p = 1:", int((p == 1).sum()), "p < .05:", int((p < .05).sum()))
say("with exact p: x335 = %.4f, only the %d tests that could fire = %.4f, distinct p-values %d = %.4f, family size at which it would pass: %d" % (p_ex * K, (p < 1).sum(), p_ex * (p < 1).sum(), len(set(p[p < 1])), p_ex * len(set(p[p < 1])), int(.01 / p_ex)))
est = np.array(json.load(open("research/hot_followup.json"))["est"]); hc = np.log(np.exp(est[G].sum(1)).mean()); hr = lambda g: np.exp(est[np.asarray(g) - 1].sum(1) - hc)
say("sena chance relative to fair IF the exploratory hot estimate were true:", {k: round(float(hr(g).mean()), 3) for k, g in SETS.items()})
top = np.argsort(-est)[:26] + 1; cand = sorted(combinations(sorted(top.tolist()), 6), key=lambda g: -sum(est[v - 1] for v in g)); chosen = []
for g in cand:
    if len(chosen) == 126: break
    if all(len(set(g) & q) <= 2 for q in chosen): chosen.append(set(g))
say("a greedy set built only from hot numbers, max overlap 2:", len(chosen), "games, ratio %.3f" % hr([sorted(q) for q in chosen]).mean())

say("== 5 leak scan: every blob in every commit on every ref")
priv = {k: {frozenset(g) for g in v} for k, v in SETS.items()}
objs = subprocess.run(["git", "rev-list", "--objects", "--all"], capture_output=True, text=True).stdout.split("\n"); nb_ = 0; hits = Counter()
struct = {frozenset(int(v) for v in l.split(",")) for l in open("optimizer/best_structure.csv") if l.strip()}
for l in objs:
    q = l.split(" ", 1)
    if len(q) < 2 or subprocess.run(["git", "cat-file", "-t", q[0]], capture_output=True, text=True).stdout.strip() != "blob": continue
    t = subprocess.run(["git", "cat-file", "blob", q[0]], capture_output=True).stdout.decode("utf-8", "ignore"); nb_ += 1
    if q[1].endswith(("draws.csv", "solar_daily.csv")): continue
    v = [int(a) for a in re.findall(r"(?<![\d.])\d{1,2}(?![\d.]\d)", t)]
    for i in range(len(v) - 5):
        f6 = frozenset(v[i:i + 6])
        if len(f6) == 6:
            for k in priv:
                if f6 in priv[k]: hits[(k, q[1])] += 1
say("blobs", nb_, "matches of six consecutive integers with a private game:", {f"{k} in {f}": c for (k, f), c in hits.items()} or "none")
say("private rows equal to a row of the neutral structure:", {k: len(priv[k] & struct) for k in priv})
tr = subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.split(); say("private paths tracked:", [f for f in tr if "private" in f or f.endswith("current_games.csv")] or "none")
say("seconds %.0f" % (time.time() - T0))
