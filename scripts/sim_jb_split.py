"""JB-v3 inference candidate 2: SAMPLE SPLITTING. Train every policy once on T training units (60 labelled anchors + the rest
unlabelled), freeze it, score it on the remaining units. The policy is then fixed, so inference is conditional on the trained
policy and the plain unit-level bootstrap of the held-out per-unit differences is valid. Truth = the same fitted policies scored
on a large independent oracle panel from the same generator (so coverage is checked against the conditional truth).
SYNTHETIC; CPU only. Usage: python scripts/sim_jb_split.py --scenario S2 --reps 300 --train 160
"""
import argparse, json, pathlib, sys
import numpy as np
from scipy.stats import norm

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import sim_jb as S  # noqa: E402
from judgedesign.methods import jb  # noqa: E402
import sim_jb_vfix as V  # noqa: E402

NAMES = ("i_P2", "i_P4", "ii")


def contrasts_from(res, y, sl):
    h = {k: jb.credit(res[k][0][sl], y[sl]) for k in ("P2", "P4", "ASTAR", "P6", "ASTAR_b2", "ASTAR_b3", "ASTAR_b4", "ASTAR_b5")}
    c6 = res["P6"][1][sl]
    return V.unit_diffs(h, c6)


def one(args):
    scn, seed, T, n_oracle = args
    P, y = S.make_panel(S.N, seed, S.SCEN[scn])
    Po, yo = S.make_panel(n_oracle, 10_000_000 + seed, S.SCEN[scn])
    rng = np.random.default_rng(seed + 1)
    perm = rng.permutation(S.N)
    tr, te = perm[:T], perm[T:]
    anc = rng.choice(tr, 60, replace=False)
    Pall = np.vstack([P[te], Po]); yall = np.concatenate([y[te], yo])
    idx = np.concatenate([te, S.N + np.arange(n_oracle)])
    res = jb.fit_predict(P[anc], y[anc], P[tr], Pall, idx, S.B_CALLS, rng, budgets=(2, 3, 4, 5))
    nt = len(te)
    D = contrasts_from(res, yall, slice(0, nt)); Dor = contrasts_from(res, yall, slice(nt, None))
    est, truth = D.mean(1), Dor.mean(1)
    ix = np.random.default_rng(seed + 9).integers(0, nt, size=(2000, nt))
    se = np.array([D[i][ix].mean(1).std() for i in range(3)])
    sup, fut, out = V.decide(est, se)
    return dict(est=est.tolist(), truth=truth.tolist(), se=se.tolist(), sup=sup, fut=fut, outcome=out, astar=res["ASTAR_type"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--scenario", default="S2"); ap.add_argument("--reps", type=int, default=300); ap.add_argument("--train", type=int, default=160)
    a = ap.parse_args()
    res = [one((a.scenario, s, a.train, 6000)) for s in range(a.reps)]
    est = np.array([r["est"] for r in res]); truth = np.array([r["truth"] for r in res]); se = np.array([r["se"] for r in res])
    cover = [float(np.mean(np.abs(est[:, i] - truth[:, i]) <= 1.96 * se[:, i])) for i in range(3)]
    # decisions that are wrong w.r.t. the conditional truth of THIS fitted policy
    wrong_sup_i = float(np.mean([r["sup"]["i"] and min(r["truth"][0], r["truth"][1]) <= 0 for r in res]))
    summ = dict(scenario=a.scenario, reps=a.reps, train=a.train, test=S.N - a.train,
                mean_conditional_truth_pp=dict(zip(NAMES, (100 * truth.mean(0)).tolist())), sd_conditional_truth_pp=dict(zip(NAMES, (100 * truth.std(0)).tolist())),
                mean_se_pp=dict(zip(NAMES, (100 * se.mean(0)).tolist())), coverage_of_conditional_truth_95=dict(zip(NAMES, cover)),
                P_superior={t: float(np.mean([r["sup"][t] for r in res])) for t in ("i", "ii")}, P_superior_i_when_conditional_truth_not_positive=wrong_sup_i,
                P_futile={t: float(np.mean([r["fut"][t] for r in res])) for t in ("i", "ii")},
                outcome_rates={o: sum(r["outcome"] == o for r in res) / len(res) for o in ("O1", "O2", "O3", "O4")}, share_P5=float(np.mean([r["astar"] == "P5" for r in res])))
    (ROOT / "artifacts/tables" / f"sim_jb_split_{a.scenario}_T{a.train}.json").write_text(json.dumps(summ, indent=2))
    print(json.dumps(summ, indent=1))
