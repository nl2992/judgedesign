"""Stress tests for the 100/427 sample-splitting design (SYNTHETIC; CPU only; no LLM calls).
Stresses: clustered items (groups share a difficulty shift), heavy shared error, 15% missing picks, train-to-test drift
(all test items get a base-logit shift), small test strata are covered by the stratified bootstrap and not simulated here.
Per replicate: fit policies on 100 units (60 anchors), freeze, score 427 test units and a 6000-unit oracle panel (same
generator, drift applied, no clusters) to get the conditional truth. Report coverage of the conditional truth for the
unit bootstrap (ignores clusters) and the cluster bootstrap, and decisions for test (i) at b=4.
Usage: python scripts/sim_jb_stress.py --reps 150 --workers 4"""
import argparse, json, pathlib, sys
from multiprocessing import Pool
import numpy as np
from scipy.stats import norm
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import sim_jb as S  # noqa: E402
from judgedesign.methods import jb  # noqa: E402

STRESS = {"base": {}, "cluster": dict(gsize=4, csd=1.2), "heavy_shared": dict(shared_sd=1.6), "missing15": dict(miss=0.15),
          "drift": dict(shift=-0.5)}


def panel(n, seed, sc, shared_sd=0.9, miss=0.02, gsize=1, csd=0.0, shift=0.0):
    rng = np.random.default_rng(seed); y = rng.integers(0, 2, n); ori = rng.integers(0, 2, n)
    gid = np.arange(n) // gsize
    e = shared_sd * rng.normal(size=n) + csd * rng.normal(size=gid.max() + 1)[gid]
    v = 0.7 * rng.normal(size=(n, 3)); w = 0.4 * rng.normal(size=(n, 2)); P = np.zeros((n, 12), int)
    for r in range(2):
        for j in range(3):
            k = 3 * r + j
            for o in range(2):
                cA = (y == 0) ^ ((ori ^ o) == 1)
                z = sc["base"][r, j] + shift + e + v[:, j] + w[:, r] + sc["pos"][j] * np.where(cA, 1, -1) + rng.logistic(size=n)
                P[:, 2 * k + o] = np.where(z > 0, y, 1 - y)
    P[rng.random(P.shape) < miss] = -1
    return P, y, gid


def one(args):
    scn, st, seed = args; kw = STRESS[st]; T, n_or = 100, 6000
    # train units: no drift; test units: drift. Build one panel, then overwrite test rows with a drifted panel.
    tr_kw = {k: v for k, v in kw.items() if k != "shift"}
    P, y, gid = panel(S.N, seed, S.SCEN[scn], **tr_kw)
    if "shift" in kw:
        Pd, yd, _ = panel(S.N, seed + 777, S.SCEN[scn], **kw)
    rng = np.random.default_rng(seed + 1); perm = rng.permutation(S.N); tr, te = perm[:T], perm[T:]
    anc = rng.choice(tr, 60, replace=False)
    Pte, yte = (Pd[te], yd[te]) if "shift" in kw else (P[te], y[te])
    Po, yo, _ = panel(n_or, 10_000_000 + seed, S.SCEN[scn], **kw)
    Pall = np.vstack([Pte, Po]); yall = np.concatenate([yte, yo]); idx = np.concatenate([te, S.N + np.arange(n_or)])
    res = jb.fit_predict(P[anc], y[anc], P[tr], Pall, idx, 4, rng)
    nt = len(te); h = lambda k, sl: jb.credit(res[k][0][sl], yall[sl])
    D = np.stack([h("ASTAR", slice(0, nt)) - h("P2", slice(0, nt)), h("ASTAR", slice(0, nt)) - h("P4", slice(0, nt))])
    Dor = np.stack([h("ASTAR", slice(nt, None)) - h("P2", slice(nt, None)), h("ASTAR", slice(nt, None)) - h("P4", slice(nt, None))])
    est, truth = D.mean(1), Dor.mean(1)
    brng = np.random.default_rng(seed + 9)
    ixu = brng.integers(0, nt, size=(1000, nt)); se_u = np.array([D[i][ixu].mean(1).std() for i in range(2)])
    g = gid[te]; ug = np.unique(g); mem = [np.where(g == u)[0] for u in ug]
    se_c = np.zeros(2); bm = np.zeros((1000, 2))
    for b in range(1000):
        pick = brng.integers(0, len(ug), len(ug)); ii = np.concatenate([mem[p] for p in pick]); bm[b] = D[:, ii].mean(1)
    se_c = bm.std(0)
    out = {}
    for nm, se in (("unit", se_u), ("cluster", se_c)):
        p = norm.sf(est / se); sup = bool(max(p) <= 0.025 and est.min() >= 0.03)
        out[nm] = dict(cover=[bool(abs(est[i] - truth[i]) <= 1.96 * se[i]) for i in range(2)], sup=sup, se=se.tolist())
    return dict(est=est.tolist(), truth=truth.tolist(), **out)


def summarise(rs):
    truth = np.array([r["truth"] for r in rs]); est = np.array([r["est"] for r in rs]); s = {}
    for nm in ("unit", "cluster"):
        s[nm] = dict(coverage_i_P2=float(np.mean([r[nm]["cover"][0] for r in rs])), coverage_i_P4=float(np.mean([r[nm]["cover"][1] for r in rs])),
                     P_superior=float(np.mean([r[nm]["sup"] for r in rs])),
                     false_superior_when_truth_le_0=float(np.mean([r[nm]["sup"] and truth[i].min() <= 0 for i, r in enumerate(rs)])),
                     mean_se_pp=float(100 * np.mean([np.mean(r[nm]["se"]) for r in rs])))
    s["mean_truth_pp"] = (100 * truth.mean(0)).tolist(); s["sd_truth_pp"] = (100 * truth.std(0)).tolist()
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--reps", type=int, default=150); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--scenarios", default="S1,S2"); ap.add_argument("--stress", default=",".join(STRESS)); a = ap.parse_args()
    out = {}
    with Pool(a.workers) as pool:
        for scn in a.scenarios.split(","):
            for st in a.stress.split(","):
                out[f"{scn}/{st}"] = summarise(pool.map(one, [(scn, st, s) for s in range(a.reps)])); print(scn, st, json.dumps(out[f"{scn}/{st}"]), flush=True)
    (ROOT / ("artifacts/tables/sim_jb_stress_" + a.stress.replace(",", "_") + ".json")).write_text(json.dumps(out, indent=1))
