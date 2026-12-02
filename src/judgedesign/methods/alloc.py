"""Replay policies on a dense panel. A policy only reads cells it queries (cost 1 each).
Verdicts are A-oriented (+1 = A preferred); an item's estimate is the sign of their sum.
Interventions: repeat a cell, reverse order, switch rubric, switch judge.
"""
import itertools

import numpy as np

from judgedesign.data.panel import M, O, R, REP

FACT = [(r, o, m, 0) for r in range(R) for o in range(O) for m in range(M)]  # 18 factorial cells


def dev_stats(vA, ref):
    """Method-of-moments variance components of z = v*ref.

    NOTE (verified 2026-12-02): these are per-item variances across factor levels, which are invariant to the
    +/-1 reference sign, so the result is IDENTICAL without labels. Everything built on this (run_aware) is a
    variance-only, Messing-style D-study greedy, NOT an external-reference-aware allocator. A bias-aware component
    needs level means of correctness averaged over items (systematic error vs the reference); not implemented yet."""
    z = vA * ref[:, None, None, None, None]
    return {
        "rub": float(z.mean(axis=(2, 3, 4)).var(axis=1).mean()),
        "ord": float(z.mean(axis=(1, 3, 4)).var(axis=1).mean()),
        "jdg": float(z.mean(axis=(1, 2, 4)).var(axis=1).mean()),
        "rep": float(z.var(axis=4).mean()),
    }


def predicted_var(counts, comp):
    """Variance of the mean for count tensor n[r,o,m]: each shared-factor component shrinks as queries spread over its levels."""
    N = counts.sum()
    if N == 0:
        return np.inf
    sq = lambda ax: (counts.sum(axis=ax) ** 2).sum()
    return (comp["rub"] * sq((1, 2)) + comp["ord"] * sq((0, 2)) + comp["jdg"] * sq((0, 1)) + comp["rep"] * (counts ** 2).sum()) / N ** 2


def _fixed_plan(policy, budget):
    return {
        "B1_repeat": [(0, 0, 0, k % REP) for k in range(budget)],
        "B2_reversal": [(0, k % O, 0, (k // O) % REP) for k in range(budget)],
        "B3_prompt_ens": [(k % R, 0, 0, (k // R) % REP) for k in range(budget)],
        "B4_judge_ens": [(0, 0, k % M, (k // M) % REP) for k in range(budget)],
        "B5_factorial": [FACT[k] if k < len(FACT) else FACT[k % len(FACT)][:3] + (1,) for k in range(budget)],
    }[policy]


def run_fixed(policy, vA, budget):
    """Returns (predictions, queries used). B0 = one call."""
    if policy == "B0":
        return np.sign(vA[:, 0, 0, 0, 0]), vA.shape[0]
    est = sum(vA[:, r, o, m, k] for r, o, m, k in _fixed_plan(policy, budget))
    return np.where(est == 0, 1, np.sign(est)), vA.shape[0] * budget


class _Aware:
    """Intervention-aware: within an item choose the next cell minimising predicted variance (cost-equal);
    across items spend a share of the budget on items whose current evidence is weakest."""

    def __init__(self, vA, comp):
        n = vA.shape[0]
        self.v, self.comp = vA, comp
        self.cnt = np.zeros((n, R, O, M))
        self.rep = np.zeros((n, R, O, M), int)
        self.tot = np.zeros(n)
        self.n_i = np.zeros(n, int)

    def step(self, i):
        best, bc = np.inf, None
        for r, o, m in itertools.product(range(R), range(O), range(M)):
            if self.rep[i, r, o, m] >= REP:
                continue
            c = self.cnt[i].copy()
            c[r, o, m] += 1
            pv = predicted_var(c, self.comp)
            if pv < best:
                best, bc = pv, (r, o, m)
        r, o, m = bc
        self.tot[i] += self.v[i, r, o, m, self.rep[i, r, o, m]]
        self.rep[i, r, o, m] += 1
        self.cnt[i, r, o, m] += 1
        self.n_i[i] += 1


def run_aware(vA, comp, budget, base_frac=0.5):
    n = vA.shape[0]
    a = _Aware(vA, comp)
    base = max(int(budget * base_frac), 1)
    for i in range(n):
        for _ in range(base):
            a.step(i)
    for _ in range(n * budget - n * base):
        score = np.abs(a.tot) / np.maximum(a.n_i, 1)
        score[a.n_i >= R * O * M * REP] = np.inf  # item's real cells exhausted
        a.step(int(np.argmin(score)))
    return np.where(a.tot == 0, 1, np.sign(a.tot)), int(a.n_i.sum())


def run_variance_adaptive_repeat(vA, budget, base_frac=0.5):
    """B6-like: same item-adaptive rule but repeats of one cell only (no intervention choice). Capped at REP real draws;
    beyond that it re-reads the cell (so at budget > REP it is an optimistic upper bound for repeats)."""
    n = vA.shape[0]
    tot = np.zeros(n)
    c = np.zeros(n, int)
    base = max(int(budget * base_frac), 1)
    for i in range(n):
        for k in range(base):
            tot[i] += vA[i, 0, 0, 0, k % REP]
            c[i] += 1
    for _ in range(n * budget - n * base):
        i = int(np.argmin(np.abs(tot) / c))
        tot[i] += vA[i, 0, 0, 0, c[i] % REP]
        c[i] += 1
    return np.where(tot == 0, 1, np.sign(tot)), int(c.sum())
