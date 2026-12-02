import numpy as np

from judgedesign.data.panel import make_panel, to_A
from judgedesign.methods import alloc as A


def test_panel_shapes_and_values():
    ref, v = make_panel(50, 0)
    assert v.shape == (50, 3, 2, 3, 2) and set(np.unique(v)) <= {-1, 1}


def test_reversal_cancels_position_bias_but_repeats_do_not():
    ref, v = make_panel(4000, 1, shared_bias=0.0, pos_bias=1.5, noise=0.3)
    vA = to_A(v)
    acc = lambda p: (A.run_fixed(p, vA, 4)[0] == ref).mean()
    assert acc("B2_reversal") > acc("B1_repeat") + 0.03


def test_shared_judge_bias_caps_judge_ensemble():
    ref, v = make_panel(4000, 2, shared_bias=2.0, pos_bias=0.0, noise=0.3)
    vA = to_A(v)
    assert (A.run_fixed("B4_judge_ens", vA, 6)[0] == ref).mean() < 0.9  # agreement is not correctness


def test_predicted_var_prefers_spreading_over_levels():
    comp = dict(rub=1.0, ord=1.0, jdg=1.0, rep=0.1)
    same = np.zeros((3, 2, 3)); same[0, 0, 0] = 4
    spread = np.zeros((3, 2, 3)); spread[0, 0, 0] = spread[1, 1, 1] = spread[2, 0, 2] = spread[0, 1, 1] = 1
    assert A.predicted_var(spread, comp) < A.predicted_var(same, comp)


def test_budget_accounting():
    ref, v = make_panel(40, 3)
    comp = A.dev_stats(to_A(v), ref)
    _, used = A.run_aware(to_A(v), comp, 6)
    assert used == 40 * 6
