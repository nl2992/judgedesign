"""JB-v3: single-primary-hypothesis rule (test i alone, one-sided 2.5%, est >= delta) vs the current Holm rule, with a
SOURCE-STRATIFIED bootstrap (4 synthetic strata assigned at random; the generator has no stratum effect, so this checks the
mechanics, not stratum heterogeneity). Split 100/427. Test (ii) keeps the old comparator (not recomputed per resample).
SYNTHETIC; CPU only. Usage: python scripts/sim_jb_primary.py --scenario S1 --reps 300"""
import argparse, json, pathlib, sys
import numpy as np
from scipy.stats import norm
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import sim_jb as S  # noqa: E402
from judgedesign.methods import jb  # noqa: E402
import sim_jb_vfix as V  # noqa: E402
import sim_jb_split as SP  # noqa: E402

DELTA = 0.03


def strat_se(D, strata, B, rng):
    nt = D.shape[1]
    idx = np.empty((B, nt), dtype=int); pos = 0
    for s in np.unique(strata):
        m = np.where(strata == s)[0]
        idx[:, pos:pos + len(m)] = rng.choice(m, size=(B, len(m))); pos += len(m)
    return np.array([D[i][idx].mean(1).std() for i in range(D.shape[0])])


def one(seed, T=100, n_oracle=6000, scn="S1"):
    P, y = S.make_panel(S.N, seed, S.SCEN[scn]); Po, yo = S.make_panel(n_oracle, 10_000_000 + seed, S.SCEN[scn])
    rng = np.random.default_rng(seed + 1); perm = rng.permutation(S.N); tr, te = perm[:T], perm[T:]
    anc = rng.choice(tr, 60, replace=False)
    Pall = np.vstack([P[te], Po]); yall = np.concatenate([y[te], yo]); idx = np.concatenate([te, S.N + np.arange(n_oracle)])
    res = jb.fit_predict(P[anc], y[anc], P[tr], Pall, idx, S.B_CALLS, rng, budgets=(2, 3, 4, 5))
    nt = len(te); D = SP.contrasts_from(res, yall, slice(0, nt)); Dor = SP.contrasts_from(res, yall, slice(nt, None))
    est, truth = D.mean(1), Dor.mean(1)
    strata = np.random.default_rng(seed + 7).integers(0, 4, nt)
    se = strat_se(D, strata, 2000, np.random.default_rng(seed + 9))
    sup_h, fut_h, out_h = V.decide(est, se)
    p = norm.sf(est / se); pi = max(p[0], p[1]); est_i = min(est[0], est[1])
    sup_p = bool(pi <= 0.025 and est_i >= DELTA)
    fut_p = bool((not sup_p) and (est[0] + 1.96 * se[0] < DELTA or est[1] + 1.96 * se[1] < DELTA))
    return dict(truth=truth.tolist(), est=est.tolist(), se=se.tolist(), sup_holm=sup_h["i"], sup_prim=sup_p, fut_holm=fut_h["i"], fut_prim=fut_p)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--scenario", default="S1"); ap.add_argument("--reps", type=int, default=300); a = ap.parse_args()
    R = [one(s, scn=a.scenario) for s in range(a.reps)]
    tr = np.array([min(r["truth"][0], r["truth"][1]) for r in R]); cov = [float(np.mean([abs(r["est"][i] - r["truth"][i]) <= 1.96 * r["se"][i] for r in R])) for i in range(3)]
    f = lambda k: float(np.mean([r[k] for r in R]))
    summ = dict(scenario=a.scenario, reps=a.reps, train=100, test=427, mean_min_truth_pp=float(100 * tr.mean()), frac_min_truth_ge_delta=float(np.mean(tr >= DELTA)),
                coverage95=cov, P_sup_holm=f("sup_holm"), P_sup_primary=f("sup_prim"), P_fut_holm=f("fut_holm"), P_fut_primary=f("fut_prim"),
                false_sup_holm=float(np.mean([r["sup_holm"] and t <= 0 for r, t in zip(R, tr)])), false_sup_primary=float(np.mean([r["sup_prim"] and t <= 0 for r, t in zip(R, tr)])),
                sup_primary_when_truth_lt_delta=float(np.mean([r["sup_prim"] and t < DELTA for r, t in zip(R, tr)])))
    ge = tr >= DELTA; sp = np.array([r["sup_prim"] for r in R]); sh = np.array([r["sup_holm"] for r in R])
    summ["crosstab"] = dict(n_truth_ge_delta=int(ge.sum()), sup_primary_given_ge=int((sp & ge).sum()), sup_holm_given_ge=int((sh & ge).sum()), n_truth_lt_delta=int((~ge).sum()), sup_primary_given_lt=int((sp & ~ge).sum()), sup_holm_given_lt=int((sh & ~ge).sum()))
    (ROOT / "artifacts/tables" / f"sim_jb_primary_{a.scenario}.json").write_text(json.dumps(summ, indent=2)); print(json.dumps(summ, indent=1))
