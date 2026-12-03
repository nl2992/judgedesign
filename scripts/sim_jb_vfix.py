"""JB-v3 inference candidate: unit-level bootstrap variance of the cross-fitted per-unit differences PLUS the variance of a
single repetition's estimate across independent anchor draws and fold assignments (training/selection noise).
SE_total^2 = SE_unit^2 + s2_rep; normal approximation for p-values and bounds; Holm + intersection-union as in protocol v3.
Acceptance (protocol section 8): false superiority for test (i) <= 2.5% in S0 and S1, power for test (i) >= 70% in S2.
SYNTHETIC; CPU only. Usage: python scripts/sim_jb_vfix.py --scenario S2 --reps 100 --R 20
"""
import argparse, json, pathlib, sys, time
import numpy as np
from scipy.stats import norm

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import sim_jb as S  # noqa: E402

DELTA, ALPHA = 0.03, 0.025


def unit_diffs(H, C6):
    cbar = C6.mean()
    fl = min(max(int(np.floor(cbar)), 2), 4); cl = min(fl + 1, 5)
    w = min(max(cbar - fl, 0.0), 1.0)
    static = (1 - w) * H[f"ASTAR_b{fl}"] + w * H[f"ASTAR_b{cl}"]
    return np.stack([H["ASTAR"] - H["P2"], H["ASTAR"] - H["P4"], H["P6"] - static])  # (3, n)


def decide(est, se):
    p = {k: float(norm.sf(est[i] / se[i])) for i, k in enumerate(("i_P2", "i_P4", "ii"))}
    ub = {k: float(est[i] + 1.96 * se[i]) for i, k in enumerate(p)}
    ps = {"i": max(p["i_P2"], p["i_P4"]), "ii": p["ii"]}
    order = sorted(ps, key=ps.get)
    rej = {order[0]: ps[order[0]] <= ALPHA / 2}
    rej[order[1]] = rej[order[0]] and ps[order[1]] <= ALPHA
    est_i = min(est[0], est[1])
    sup = {"i": bool(rej["i"] and est_i >= DELTA), "ii": bool(rej["ii"] and est[2] >= DELTA)}
    fut = {"i": bool((not sup["i"]) and (ub["i_P2"] < DELTA or ub["i_P4"] < DELTA)), "ii": bool((not sup["ii"]) and ub["ii"] < DELTA)}
    out = "O1" if sup["i"] and sup["ii"] else "O2" if sup["i"] else "O3" if fut["i"] and fut["ii"] else "O4"
    return sup, fut, out


def one(args):
    scn, seed, R = args
    P, y = S.make_panel(S.N, seed, S.SCEN[scn])
    Hs, Cs, reps = [], [], []
    for r in range(R):
        H, C6 = S.crossfit(P, y, seed * 100 + r, R=1)
        Hs.append(H); Cs.append(C6); reps.append(S.contrasts(H, C6)[0])
    H = {k: np.mean([h[k] for h in Hs], 0) for k in Hs[0]}
    C6 = np.mean(Cs, 0)
    D = unit_diffs(H, C6)
    est = D.mean(1)
    rng = np.random.default_rng(seed + 5)
    ix = rng.integers(0, D.shape[1], size=(2000, D.shape[1]))
    se_unit = np.array([D[i][ix].mean(1).std() for i in range(3)])
    s_rep = np.array(reps).std(0, ddof=1)
    se = np.sqrt(se_unit ** 2 + s_rep ** 2)
    sup, fut, out = decide(est, se)
    return dict(est=est.tolist(), se_unit=se_unit.tolist(), s_rep=s_rep.tolist(), se=se.tolist(), sup=sup, fut=fut, outcome=out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--scenario", default="S2"); ap.add_argument("--reps", type=int, default=100); ap.add_argument("--R", type=int, default=20)
    a = ap.parse_args(); t0 = time.time()
    res = [one((a.scenario, s, a.R)) for s in range(a.reps)]
    est = np.array([r["est"] for r in res]); truth = est.mean(0); emp = est.std(0)
    se = np.array([r["se"] for r in res])
    names = ("i_P2", "i_P4", "ii")
    cover = [float(np.mean(np.abs(est[:, i] - truth[i]) <= 1.96 * se[:, i])) for i in range(3)]
    summ = dict(scenario=a.scenario, reps=a.reps, R=a.R, secs=round(time.time() - t0), truth_pp=dict(zip(names, (100 * truth).tolist())),
                empirical_sd_pp=dict(zip(names, (100 * emp).tolist())), mean_se_unit_pp=dict(zip(names, (100 * np.mean([r["se_unit"] for r in res], 0)).tolist())),
                mean_s_rep_pp=dict(zip(names, (100 * np.mean([r["s_rep"] for r in res], 0)).tolist())), mean_se_total_pp=dict(zip(names, (100 * se.mean(0)).tolist())),
                coverage_95=dict(zip(names, cover)),
                P_superior={t: float(np.mean([r["sup"][t] for r in res])) for t in ("i", "ii")}, P_futile={t: float(np.mean([r["fut"][t] for r in res])) for t in ("i", "ii")},
                outcome_rates={o: sum(r["outcome"] == o for r in res) / len(res) for o in ("O1", "O2", "O3", "O4")})
    (ROOT / "artifacts/tables" / f"sim_jb_vfix_{a.scenario}.json").write_text(json.dumps(summ, indent=2))
    print(json.dumps(summ, indent=1))
