import sys, pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import sim_jb as S
from judgedesign.methods import jb


def test_frozen_equals_fit_predict():
    P, y = S.make_panel(527, 3, S.SCEN["S2"]); tr, te = np.arange(100), np.arange(100, 527)
    r1 = jb.fit_predict(P[:60], y[:60], P[tr], P[te], te, 4, np.random.default_rng(5), budgets=(2, 3, 4, 5))
    fz = jb.freeze(P[:60], y[:60], P[tr], 4, np.random.default_rng(5))
    r2 = jb.apply_frozen(fz, P[te], te)
    for k in ("P0", "P1", "P2", "P3", "P4", "P5", "ASTAR", "P6", "ASTAR_b2", "ASTAR_b5"):
        assert np.array_equal(r1[k][0], r2[k][0]), k
    assert r1["ASTAR_type"] == r2["ASTAR_type"]


def test_edge_cases():
    assert len(jb.greedy_rank(np.zeros((5, 12), int), np.array([0, 1, 0, 1, 0]), 16)) == 12
    Pu = np.full((4, 12), -1); Pu[:, 2] = 0; Pu[:, 3] = 0
    assert jb.p4_cells(Pu, 2)[0] == 2  # observed consistency 1.0 outranks empty combinations
    assert jb.p2_cells(0, 8) == [0, 1, 2, 3, 4, 5, 6, 7]


def test_p0_uses_both_orders_for_choice_and_order0_for_prediction():
    rng = np.random.default_rng(0); n = 80; y = rng.integers(0, 2, n)
    P = rng.integers(0, 2, (n, 12))
    P[:, 2] = y; P[:, 3] = y                      # combination 1 is perfect in both orders
    P[:, 6] = y; P[:, 7] = 1 - y                  # combination 3: order 0 perfect, order 1 anti, so both-order vote is poor
    fz = jb.freeze(P, y, P, 4, np.random.default_rng(1))
    assert fz["kb"] == 1
    r = jb.apply_frozen(fz, P, np.arange(n))
    assert np.array_equal(r["P0"][0], P[:, 2].astype(float)) and r["P0"][1] == 1.0


def test_budget_8_caps_at_12_cells_and_matches_fit_predict():
    P, y = S.make_panel(527, 4, S.SCEN["S2"]); te = np.arange(100, 527)
    fz = jb.freeze(P[:60], y[:60], P[:100], 8, np.random.default_rng(2))
    assert len(fz["rank"]) == 12 and len(set(fz["rank"])) == 12
    r = jb.apply_frozen(fz, P[te], te)
    r1 = jb.fit_predict(P[:60], y[:60], P[:100], P[te], te, 8, np.random.default_rng(2))
    for k in ("P2", "P3", "P4", "P5", "ASTAR", "P6"):
        assert np.array_equal(r[k][0], r1[k][0]), k
    assert r["P3"][1] == 8.0 and r["P2"][1] == 8.0 and r["P6"][1].max() <= 12


def test_infeasible_m_is_recorded_not_claimed():
    P = np.full((60, 12), -1); y = np.tile([0, 1], 30)                  # no picks at all: every unit ties and runs to the cap
    fz = jb.freeze(P, y, P, 4, np.random.default_rng(0))
    assert fz["m"] == 1 and fz["m_feasible"] is False
    P2, y2 = S.make_panel(527, 5, S.SCEN["S2"])
    fz2 = jb.freeze(P2[:60], y2[:60], P2[:100], 4, np.random.default_rng(0))
    assert fz2["m_feasible"] is True


def test_integer_cost_comparator_is_the_single_static_policy():
    import sim_jb_vfix as V
    rng = np.random.default_rng(0); n = 50
    H = {f"ASTAR_b{k}": rng.random(n) + k for k in (2, 3, 4, 5)}; H.update({"ASTAR": rng.random(n), "P2": rng.random(n), "P4": rng.random(n), "P6": rng.random(n)})
    d = V.unit_diffs(H, np.full(n, 3.0))
    assert np.allclose(d[2], H["P6"] - H["ASTAR_b3"])                    # integer c: weights (1, 0), not (0, 0)
    d = V.unit_diffs(H, np.r_[np.full(n // 2, 3.0), np.full(n // 2, 4.0)])
    assert np.allclose(d[2], H["P6"] - 0.5 * (H["ASTAR_b3"] + H["ASTAR_b4"]))
    d = V.unit_diffs(H, np.full(n, 4.0))
    assert np.allclose(d[2], H["P6"] - H["ASTAR_b4"])
