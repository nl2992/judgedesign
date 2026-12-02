"""Policies P0-P6 of protocol DIAL-v1 on a vote matrix V (see data/dial.py). Cost = 1 call per cell."""
import numpy as np
from sklearn.linear_model import LogisticRegression


def counts(V, cells):
    out = np.zeros((V.shape[0], 3), int)
    for c in cells:
        for k in range(3):
            out[:, k] += V[:, c] == k
    return out


def vote(cnt):
    """argmax; if several classes share the max count (or no votes) predict tie (class 2)."""
    mx = cnt.max(1, keepdims=True)
    top = cnt == mx
    return np.where((top.sum(1) == 1) & (mx[:, 0] > 0), cnt.argmax(1), 2)


def acc(pred, y):
    return float((pred == y).mean())


def greedy_cells(V, y, size):
    """P3: greedy forward selection of cells maximising ensemble vote accuracy on the anchors (V, y)."""
    chosen = []
    for _ in range(size):
        best = (-1.0, None)
        for c in range(V.shape[1]):
            if c in chosen:
                continue
            a = acc(vote(counts(V, chosen + [c])), y)
            if a > best[0] + 1e-12:
                best = (a, c)
        chosen.append(best[1])
    return chosen


def best_judge(Va, ya):
    """Judge with highest anchor accuracy when its two orders are voted together."""
    nj = Va.shape[1] // 2
    return int(np.argmax([acc(vote(counts(Va, [2 * j, 2 * j + 1])), ya) for j in range(nj)]))


def order_consistency_rank(Vdev):
    nj = Vdev.shape[1] // 2
    s = []
    for j in range(nj):
        a, b = Vdev[:, 2 * j], Vdev[:, 2 * j + 1]
        ok = (a >= 0) & (b >= 0)
        s.append(float((a[ok] == b[ok]).mean()) if ok.any() else 0.0)
    return list(np.argsort(-np.array(s), kind="stable"))


def onehot_feats(V, cells):
    F = np.zeros((V.shape[0], 4 * len(cells)))
    for i, c in enumerate(cells):
        for k in range(-1, 3):
            F[:, 4 * i + (k + 1)] = V[:, c] == k
    return F


def run_split(Va, ya, Vdev_all, Vte, b):
    """Return {policy: (pred_test, mean_calls_test)} for one split. Va,ya: anchors; Vdev_all: unlabelled dev votes."""
    n = Vte.shape[0]
    res = {}
    # P0 / P1
    jb = best_judge(Va, ya)
    res["P0"] = (vote(counts(Vte, [2 * jb])), 1.0)
    res["P1"] = (vote(counts(Vte, [2 * jb, 2 * jb + 1])), 2.0)
    # P2 label-free cyclic panel (record index within test set rotates the judge window)
    nj = Vte.shape[1] // 2
    k = max(b // 2, 1)
    pred = np.empty(n, int)
    for i in range(n):
        cells = [2 * ((i + t) % nj) + o for t in range(k) for o in (0, 1)]
        pred[i] = vote(counts(Vte[i:i + 1], cells))[0]
    res["P2"] = (pred, float(2 * k))
    # P3 anchor-selected static
    greedy = greedy_cells(Va, ya, 2 * b)
    cells3 = greedy[:b]
    res["P3"] = (vote(counts(Vte, cells3)), float(b))
    # P4 label-free consistency design
    top = order_consistency_rank(Vdev_all)[:k]
    res["P4"] = (vote(counts(Vte, [2 * j + o for j in top for o in (0, 1)])), float(2 * k))
    # P5 anchor-trained stacker on P3 cells
    clf = LogisticRegression(C=1.0, max_iter=1000)
    if len(np.unique(ya)) > 1:
        clf.fit(onehot_feats(Va, cells3), ya)
        res["P5"] = (clf.predict(onehot_feats(Vte, cells3)), float(b))
    # P6 per-item sequential over greedy order
    def seq(V, m):
        pred = np.empty(V.shape[0], int)
        calls = np.empty(V.shape[0])
        for i in range(V.shape[0]):
            used = 2
            while True:
                cnt = counts(V[i:i + 1], greedy[:used])[0]
                srt = np.sort(cnt)[::-1]
                if used >= 2 * b or (srt[0] - srt[1]) >= m:
                    break
                used += 1
            pred[i] = vote(cnt[None, :])[0]
            calls[i] = used
        return pred, calls
    best_m = 0
    for m in range(0, 2 * b + 1):
        if seq(Va, m)[1].mean() <= b:
            best_m = m
    p6, c6 = seq(Vte, best_m)
    res["P6"] = (p6, float(c6.mean()))
    return res
