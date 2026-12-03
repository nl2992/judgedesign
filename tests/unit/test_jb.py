import numpy as np
from judgedesign.methods import jb


def _panel(n=200, seed=0, acc=(0.9, 0.6, 0.5)):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, n)
    P = np.zeros((n, 12), int)
    for c in range(12):
        j = (c // 2) % 3
        hit = rng.random(n) < acc[j]
        P[:, c] = np.where(hit, y, 1 - y)
    return P, y


def test_majority_tie_and_missing():
    P = np.array([[0, 1, -1] + [-1] * 9, [-1] * 12])
    p = jb.predict_majority(P, [0, 1, 2])
    assert list(p) == [0.5, 0.5]
    assert jb.credit(np.array([0.5]), np.array([1]))[0] == 0.5


def test_no_label_leak_in_prediction():
    P, y = _panel()
    rng = np.random.default_rng(1)
    r1 = jb.fit_predict(P[:60], y[:60], P[60:], P[100:], np.arange(100, 200), 4, rng)
    r2 = jb.fit_predict(P[:60], y[:60], P[60:], P[100:], np.arange(100, 200), 4, np.random.default_rng(1))
    for k in ("P0", "P1", "P2", "P3", "P4", "P5", "P6"):
        assert np.array_equal(r1[k][0], r2[k][0])
    # predictions must not change if test labels are changed (they are never passed in)
    assert set(np.unique(r1["P3"][0])) <= {0.0, 0.5, 1.0}


def test_p2_balance():
    cnt = np.zeros(12)
    for i in range(600):
        for c in jb.p2_cells(i, 4):
            cnt[c] += 1
    assert cnt.max() - cnt.min() == 0
    for k in range(6):
        assert cnt[2 * k] == cnt[2 * k + 1]


def test_greedy_picks_good_cells_and_distinct():
    P, y = _panel(400)
    r = jb.greedy_rank(P, y, 8)
    assert len(set(r)) == 8
    assert (r[0] // 2) % 3 == 0  # judge 0 is the strong one


def test_p6_threshold_direction_and_cost_cap():
    P, y = _panel(300)
    rank = jb.greedy_rank(P, y, 8)
    m = jb.choose_m(P, rank, 4)
    assert jb.sequential(P, rank, m, 4)[1].mean() <= 4 + 1e-9
    if m < 8:
        assert jb.sequential(P, rank, m + 1, 4)[1].mean() > 4


def test_astar_inner_cv_runs():
    P, y = _panel(120)
    assert jb.choose_astar(P, y, 4, np.random.default_rng(0)) in ("P3", "P5")
