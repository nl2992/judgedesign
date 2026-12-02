import numpy as np

from judgedesign.methods.policies import counts, greedy_cells, vote


def test_vote_tie_rules():
    V = np.array([[0, 0, 1, -1], [0, 1, -1, -1], [-1, -1, -1, -1], [2, 2, 0, 1]])
    assert list(vote(counts(V, [0, 1, 2, 3]))) == [0, 2, 2, 2]  # 2:1 -> A; 1:1 -> tie; none -> tie; 2 ties vs singles -> tie (class 2 wins anyway)


def test_greedy_prefers_informative_cell():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 3, 300)
    good = np.where(rng.random(300) < 0.9, y, rng.integers(0, 3, 300))
    bad = rng.integers(0, 3, 300)
    V = np.stack([bad, good, bad[::-1]], 1)
    assert greedy_cells(V, y, 1) == [1]
