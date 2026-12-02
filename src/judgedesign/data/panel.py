"""Synthetic dense judge panel (SMOKE ONLY, not evidence about real judges).

Cells per response pair: rubric(3) x order(2) x judge(3) x rep(2).
Verdict v in {-1,+1} = 'first-listed response preferred'; to_A() re-expresses it as 'response A preferred'.
ref in {-1,+1} is the external reference (+1 = A is truly better).
Components: judge skill, position bias (favours first-listed in both orders, so order reversal cancels it),
item x rubric and item x judge interactions, an item-level bias SHARED by all judges (systematic error that
no amount of agreement removes), and logistic generation noise.
"""
import numpy as np

R, O, M, REP = 3, 2, 3, 2
SIDE = np.array([+1, -1])  # order 0: A listed first; order 1: B listed first


def make_panel(n, seed=0, shared_bias=0.8, pos_bias=0.6, rub_sd=0.6, judge_sd=0.4, noise=1.0, signal=1.2):
    rng = np.random.default_rng(seed)
    ref = rng.choice([-1, 1], n)
    mu = signal * np.abs(rng.normal(size=n))
    shared = shared_bias * rng.normal(size=n)
    xi = rub_sd * rng.normal(size=(n, R))
    jm = judge_sd * rng.normal(size=(n, M))
    skill = np.array([1.2, 1.0, 0.8])
    v = np.empty((n, R, O, M, REP), dtype=int)
    for r in range(R):
        for o in range(O):
            for m in range(M):
                z = skill[m] * mu * ref * SIDE[o] + pos_bias + shared * SIDE[o] + xi[:, r] + jm[:, m]
                for k in range(REP):
                    v[:, r, o, m, k] = np.where(z + noise * rng.logistic(size=n) > 0, 1, -1)
    return ref, v


def to_A(v):
    return v * SIDE[None, None, :, None, None]
