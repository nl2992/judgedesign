"""JB-v3 policies on a 12-cell binary panel. No label is used at prediction time.

P[u, c] in {0, 1, -1}: the panel's pick mapped back to the dataset's A/B labels (0 = A, 1 = B), -1 = missing.
Cell index c = 2*k + o, combination k = 3*r + j (judge j in 0..2, rubric r in 0..1), order o in 0..1.
A prediction is p1 in {0, 0.5, 1}: probability of predicting class 1 (0.5 = tie or no returned vote).
Credit of a prediction against label y is p1 if y == 1 else 1 - p1. All tie-breaks pick the lowest index.
"""
import numpy as np

NC, NK = 12, 6


def votes(P, cells):
    sub = P[:, list(cells)]
    return (sub == 0).sum(1), (sub == 1).sum(1)


def predict_majority(P, cells):
    n0, n1 = votes(P, cells)
    return np.where(n1 > n0, 1.0, np.where(n0 > n1, 0.0, 0.5))


def credit(p1, y):
    return np.where(y == 1, p1, 1.0 - p1)


def greedy_rank(Pa, ya, size):
    """Forward selection of `size` distinct cells maximising anchor credit of the majority vote."""
    chosen = []
    for _ in range(min(size, NC)):
        best, bc = -1.0, None
        for c in range(NC):
            if c in chosen:
                continue
            a = credit(predict_majority(Pa, chosen + [c]), ya).mean()
            if a > best + 1e-12:
                best, bc = a, c
        chosen.append(bc)
    return chosen


def _feats(P, cells):
    X = np.zeros((P.shape[0], len(cells)))
    for i, c in enumerate(cells):
        X[:, i] = np.where(P[:, c] == 1, 1.0, np.where(P[:, c] == 0, -1.0, 0.0))
    return X


def fit_stacker(Pa, ya, cells):
    if len(np.unique(ya)) < 2:
        return lambda P: predict_majority(P, cells)
    from sklearn.linear_model import LogisticRegression
    clf = LogisticRegression(C=1.0, max_iter=1000).fit(_feats(Pa, cells), ya)

    def f(P):
        pr = clf.predict_proba(_feats(P, cells))[:, 1]
        return np.where(pr > 0.5, 1.0, np.where(pr < 0.5, 0.0, 0.5))
    return f


def p2_cells(i, b):
    return [2 * ((i + t) % NK) + o for t in range(max(b // 2, 1)) for o in (0, 1)]


def p4_cells(Pu, b):
    cons = []
    for k in range(NK):
        a, c = Pu[:, 2 * k], Pu[:, 2 * k + 1]
        ok = (a >= 0) & (c >= 0)
        cons.append((a[ok] == c[ok]).mean() if ok.any() else -1.0)
    top = sorted(range(NK), key=lambda k: (-cons[k], k))[: max(b // 2, 1)]
    return [2 * k + o for k in top for o in (0, 1)]


def choose_astar(Pa, ya, b, rng, folds=5):
    """'P3' or 'P5' by inner-CV anchor credit; the ranking is rebuilt inside every inner training fold."""
    n = len(ya)
    perm = rng.permutation(n)
    parts = np.array_split(perm, folds)
    s3, s5 = [], []
    for f in range(folds):
        va = parts[f]
        tr = np.concatenate([parts[g] for g in range(folds) if g != f])
        cells = greedy_rank(Pa[tr], ya[tr], b)
        s3.append(credit(predict_majority(Pa[va], cells), ya[va]).sum())
        s5.append(credit(fit_stacker(Pa[tr], ya[tr], cells)(Pa[va]), ya[va]).sum())
    return "P5" if sum(s5) > sum(s3) + 1e-12 else "P3"


def sequential(P, ranking, m, b):
    """P6: first 2 ranked cells, then add the next while |n1 - n0| < m, up to 2b cells. Returns (p1, calls)."""
    n = P.shape[0]
    p1 = np.empty(n)
    calls = np.empty(n)
    cap = min(2 * b, len(ranking))
    for i in range(n):
        used = min(2, cap)
        while True:
            n0, n1 = votes(P[i:i + 1], ranking[:used])
            if used >= cap or abs(int(n1[0]) - int(n0[0])) >= m:
                break
            used += 1
        p1[i] = 1.0 if n1[0] > n0[0] else (0.0 if n0[0] > n1[0] else 0.5)
        calls[i] = used
    return p1, calls


def choose_m(Pa, ranking, b):
    """Largest m in 1..2b whose mean anchor calls <= b; fallback m = 1."""
    best = 1
    for m in range(1, 2 * b + 1):
        if sequential(Pa, ranking, m, b)[1].mean() <= b:
            best = m
    return best


def m_feasible(Pa, ranking, m, b):
    """True if P6 with threshold m meets the mean-anchor-budget constraint (mean calls <= b). choose_m falls back to m = 1 when none does."""
    return bool(sequential(Pa, ranking, m, b)[1].mean() <= b)


def fit_predict(Pa, ya, Pu, Ptest, test_idx, b, rng, budgets=()):
    """Build every policy from training data (anchors Pa, ya; unlabelled Pu) and predict Ptest.
    Returns {name: (p1, mean_calls)}; also 'ASTAR_b<k>' for each extra budget in `budgets`."""
    res = {}
    # P0 / P1: best (judge, rubric) combination by anchor credit
    sc = [credit(predict_majority(Pa, [2 * k, 2 * k + 1]), ya).mean() for k in range(NK)]
    kb = int(np.argmax(sc))
    res["P0"] = (predict_majority(Ptest, [2 * kb]), 1.0)
    res["P1"] = (predict_majority(Ptest, [2 * kb, 2 * kb + 1]), 2.0)
    # P2 (no data), P4 (unlabelled)
    p2 = np.array([predict_majority(Ptest[i:i + 1], p2_cells(int(g), b))[0] for i, g in enumerate(test_idx)])
    res["P2"] = (p2, float(2 * max(b // 2, 1)))
    res["P4"] = (predict_majority(Ptest, p4_cells(Pu, b)), float(2 * max(b // 2, 1)))
    # P3, P5, A*
    typ = choose_astar(Pa, ya, b, rng)
    rank = greedy_rank(Pa, ya, 2 * b)
    res["P3"] = (predict_majority(Ptest, rank[:b]), float(b))
    res["P5"] = (fit_stacker(Pa, ya, rank[:b])(Ptest), float(b))
    res["ASTAR"] = res[typ]
    res["ASTAR_type"] = typ
    for k in budgets:
        rk = rank[:k]
        res[f"ASTAR_b{k}"] = ((predict_majority(Ptest, rk) if typ == "P3" else fit_stacker(Pa, ya, rk)(Ptest)), float(k))
    # P6 over P3's ranking
    m = choose_m(Pa, rank, b)
    p6, c6 = sequential(Ptest, rank, m, b)
    res["P6"] = (p6, c6)  # per-unit calls kept
    return res


# ---- freeze / apply: policies as plain data, fixed before any test call ----
def _stacker_params(Pa, ya, cells):
    if len(np.unique(ya)) < 2:
        return None
    from sklearn.linear_model import LogisticRegression
    clf = LogisticRegression(C=1.0, max_iter=1000).fit(_feats(Pa, cells), ya)
    return dict(coef=clf.coef_[0].tolist(), intercept=float(clf.intercept_[0]))


def _stack_predict(P, cells, sp):
    if sp is None:
        return predict_majority(P, cells)
    z = _feats(P, cells) @ np.array(sp["coef"]) + sp["intercept"]
    pr = 1.0 / (1.0 + np.exp(-z))
    return np.where(pr > 0.5, 1.0, np.where(pr < 0.5, 0.0, 0.5))


def freeze(Pa, ya, Pu, b, rng, budgets=(2, 3, 4, 5)):
    """Everything fitted from training data (labelled anchors Pa, ya; unlabelled Pu), JSON-serialisable."""
    sc = [credit(predict_majority(Pa, [2 * k, 2 * k + 1]), ya).mean() for k in range(NK)]
    kb = int(np.argmax(sc))
    typ = choose_astar(Pa, ya, b, rng)
    rank = greedy_rank(Pa, ya, 2 * b)
    fz = dict(b=b, kb=kb, p4=p4_cells(Pu, b), rank=[int(c) for c in rank], typ=typ,
              p5=_stacker_params(Pa, ya, rank[:b]), m=int(choose_m(Pa, rank, b)), budgets=list(budgets),
              astar_b={str(k): _stacker_params(Pa, ya, rank[:k]) for k in budgets})
    fz["p4"] = [int(c) for c in fz["p4"]]
    fz["m_feasible"] = m_feasible(Pa, rank, fz["m"], b)       # False: no m met the budget, m = 1 fallback is reported as infeasible
    return fz


def apply_frozen(fz, Ptest, test_idx):
    b, rank = fz["b"], fz["rank"]
    res = {"P0": (predict_majority(Ptest, [2 * fz["kb"]]), 1.0),
           "P1": (predict_majority(Ptest, [2 * fz["kb"], 2 * fz["kb"] + 1]), 2.0)}
    res["P2"] = (np.array([predict_majority(Ptest[i:i + 1], p2_cells(int(g), b))[0] for i, g in enumerate(test_idx)]), float(2 * max(b // 2, 1)))
    res["P4"] = (predict_majority(Ptest, fz["p4"]), float(2 * max(b // 2, 1)))
    res["P3"] = (predict_majority(Ptest, rank[:b]), float(b))
    res["P5"] = (_stack_predict(Ptest, rank[:b], fz["p5"]), float(b))
    res["ASTAR"] = res[fz["typ"]]; res["ASTAR_type"] = fz["typ"]
    for k in fz["budgets"]:
        rk = rank[:k]
        res[f"ASTAR_b{k}"] = ((predict_majority(Ptest, rk) if fz["typ"] == "P3" else _stack_predict(Ptest, rk, fz["astar_b"][str(k)])), float(k))
    p6, c6 = sequential(Ptest, rank, fz["m"], b)
    res["P6"] = (p6, c6)
    return res
