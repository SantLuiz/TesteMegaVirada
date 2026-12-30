"""Mega-Sena combination popularity. Coefficients come from popularity_model.json,
written by popularity.py. score = ln(popularity / average combination); the mean of
exp(score) over all C(60,6) games is 1. See popularity.md for the limits, above all
pattern_flags: famous patterns are NOT priced into the score."""
import json
import os
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_IU, _JU = np.triu_indices(6, 1)
_i = np.arange(1, 61)
_ROW, _COL = (_i - 1) // 10, (_i - 1) % 10


def pair_tables():
    """Named 60x60 pair features other than the slip-displacement table."""
    z = (_i - 30.5) / 17.32
    t = {
        "mult10": np.outer(_i % 10 == 0, _i % 10 == 0).astype(float),
        "mult5": np.outer(_i % 5 == 0, _i % 5 == 0).astype(float),
        # tested by popularity.py and not kept in the model:
        "spread": np.outer(z, z),
        "parity": (_i[:, None] % 2 == _i % 2).astype(float),
        "both31": np.outer(_i <= 31, _i <= 31).astype(float),
        "both12": np.outer(_i <= 12, _i <= 12).astype(float),
    }
    for m in t.values():
        np.fill_diagonal(m, 0)
    return t


def displacement_index():
    """10*|row difference| + |column difference| on the betting slip."""
    return 10 * np.abs(_ROW[:, None] - _ROW) + np.abs(_COL[:, None] - _COL)


def pair_matrix(displacement, extra):
    B = np.asarray(displacement, float)[displacement_index()]
    T = pair_tables()
    for name, v in extra.items():
        B = B + v * T[name]
    np.fill_diagonal(B, 0)
    return B


_cache = None


def _load():
    global _cache
    if _cache is None:
        with open(os.path.join(_HERE, "popularity_model.json"), encoding="utf-8") as fh:
            m = json.load(fh)
        _cache = (np.array(m["number"]), pair_matrix(m["displacement"], m["pair"]), m["constant"])
    return _cache


def score_many(games):
    """games: n x 6 integers 1..60, distinct within a row, any order -> n log scores."""
    g = np.asarray(games, dtype=np.int64)
    if g.ndim != 2 or g.shape[1] != 6:
        raise ValueError("expected an n x 6 array")
    if g.size and (g.min() < 1 or g.max() > 60 or (np.diff(np.sort(g, 1), axis=1) == 0).any()):
        raise ValueError("each game needs six different numbers from 1 to 60")
    g = g - 1
    a, B, c = _load()
    return c + a[g].sum(1) + B[g[:, _IU], g[:, _JU]].sum(1)


def score(game):
    return float(score_many(np.asarray(list(game))[None])[0])


def pattern_flags(games):
    """True where a game looks like a deliberate pattern. The winner data cannot price
    these, so the rule is a precaution, not an estimate: a run of 3+, 4+ in one slip
    row or column, five or more equal gaps, or all six multiples of 5."""
    g = np.sort(np.asarray(games, dtype=np.int64), 1)
    d = np.diff(g, axis=1)
    run3 = ((d[:, 1:] == 1) & (d[:, :-1] == 1)).any(1)
    row = np.stack([((g - 1) // 10 == r).sum(1) for r in range(6)]).max(0) >= 4
    col = np.stack([((g - 1) % 10 == r).sum(1) for r in range(10)]).max(0) >= 4
    return run3 | row | col | (d == d[:, :1]).all(1) | (g % 5 == 0).all(1)
