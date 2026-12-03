"""Full-procedure simulation for JB-v3 (CPU, no LLM calls, SYNTHETIC panel; operating characteristics only).
Per replicate: draw a 527-unit panel, 5-fold cross-fit (R fold assignments averaged per unit), build P0..P6 and A* from
training folds only, then apply the v3 decision rules with a unit-level bootstrap. Truth for each contrast is the mean
of the replicate point estimates (the expected effect of the whole procedure), so coverage is checked against that.
Usage: python scripts/sim_jb.py --scenario S1 --reps 100 --workers 4
"""
import argparse, json, pathlib, sys, time
from multiprocessing import Pool
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from judgedesign.methods import jb  # noqa: E402

N, B_CALLS, DELTA = 527, 4, 0.03

SCEN = {  # base logit of picking the correct response per (rubric, judge); position bias per judge
    "S0": dict(base=np.full((2, 3), 0.55), pos=np.array([0.3, 0.3, 0.3])),                 # homogeneous judges
    "S1": dict(base=np.array([[1.0, 0.55, 0.0], [1.15, 0.65, 0.1]]), pos=np.array([0.2, 0.5, 0.3])),  # heterogeneous
    "S2": dict(base=np.array([[0.4, 0.3, 0.2], [1.6, 0.3, 0.2]]), pos=np.array([0.2, 0.4, 0.3])),     # one strong cell (J1,R2)
}


def make_panel(n, seed, sc, shared_sd=0.9, judge_sd=0.7, rub_sd=0.4, miss=0.02):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, n)
    ori = rng.integers(0, 2, n)
    e = shared_sd * rng.normal(size=n)
    v = judge_sd * rng.normal(size=(n, 3))
    w = rub_sd * rng.normal(size=(n, 2))
    P = np.zeros((n, 12), int)
    for r in range(2):
        for j in range(3):
            k = 3 * r + j
            for o in range(2):
                swapped = ori ^ o
                correct_in_A = ((y == 0) ^ (swapped == 1))
                z = sc["base"][r, j] + e + v[:, j] + w[:, r] + sc["pos"][j] * np.where(correct_in_A, 1, -1) + rng.logistic(size=n)
                pick_correct = z > 0
                P[:, 2 * k + o] = np.where(pick_correct, y, 1 - y)
    P[rng.random(P.shape) < miss] = -1
    return P, y


def crossfit(P, y, seed, R=3, n_anchor=60, b=B_CALLS, gid=None):
    n = len(y)
    gid = np.arange(n) if gid is None else gid
    ug = np.unique(gid)
    names = ["P0", "P1", "P2", "P3", "P4", "P5", "P6", "ASTAR"] + [f"ASTAR_b{k}" for k in (2, 3, 4, 5)]
    H = {k: np.zeros(n) for k in names}
    C6 = np.zeros(n)
    for rep in range(R):
        rng = np.random.default_rng(seed * 1000 + rep)
        gperm = rng.permutation(ug)
        gf = {g: i % 5 for i, g in enumerate(gperm)}
        fid = np.array([gf[g] for g in gid])
        folds = [np.where(fid == f)[0] for f in range(5)]
        for f in range(5):
            te = folds[f]
            tr = np.concatenate([folds[g] for g in range(5) if g != f])
            anc = rng.choice(tr, size=min(n_anchor, len(tr)), replace=False)
            res = jb.fit_predict(P[anc], y[anc], P[tr], P[te], te, b, rng, budgets=(2, 3, 4, 5))
            for k in names:
                H[k][te] += jb.credit(res[k][0], y[te]) / R
            C6[te] += res["P6"][1] / R
    return H, C6


def contrasts(H, C6):
    cbar = C6.mean()
    fl = min(max(int(np.floor(cbar)), 2), 4); cl = min(fl + 1, 5)
    wgt = min(max(cbar - fl, 0.0), 1.0)
    static = (1 - wgt) * H[f"ASTAR_b{fl}"] + wgt * H[f"ASTAR_b{cl}"]
    return np.array([(H["ASTAR"] - H["P2"]).mean(), (H["ASTAR"] - H["P4"]).mean(), (H["P6"] - static).mean()]), float(cbar)


def full_boot(P, y, seed, B=100):
    """Resample units, rebuild folds by original unit id, rerun anchors, A* selection, ranking, m and every policy."""
    rng = np.random.default_rng(seed + 99)
    out = np.zeros((B, 3))
    for b in range(B):
        ix = rng.integers(0, len(y), len(y))
        H, C6 = crossfit(P[ix], y[ix], seed * 7919 + b, R=1, gid=ix)
        out[b] = contrasts(H, C6)[0]
    return out


def decide(H, C6, rng, B=2000, delta=DELTA, alpha=0.025):
    n = len(C6)
    cbar = C6.mean()
    fl = int(np.floor(cbar)); fl = min(max(fl, 2), 4); cl = min(fl + 1, 5)
    wgt = min(max(cbar - fl, 0.0), 1.0)
    static = (1 - wgt) * H[f"ASTAR_b{fl}"] + wgt * H[f"ASTAR_b{cl}"]
    D = {"i_P2": H["ASTAR"] - H["P2"], "i_P4": H["ASTAR"] - H["P4"], "ii": H["P6"] - static}
    ix = rng.integers(0, n, size=(B, n))
    out = {"cbar": float(cbar)}
    bs = {k: d[ix].mean(1) for k, d in D.items()}
    est = {k: float(d.mean()) for k, d in D.items()}
    p = {k: (np.sum(bs[k] <= 0) + 1) / (B + 1) for k in D}
    ub = {k: float(np.percentile(bs[k], 97.5)) for k in D}
    lb = {k: float(np.percentile(bs[k], 2.5)) for k in D}
    p_i = max(p["i_P2"], p["i_P4"])
    ps = {"i": p_i, "ii": p["ii"]}
    order = sorted(ps, key=ps.get)
    rej = {order[0]: ps[order[0]] <= alpha / 2, order[1]: False}
    rej[order[1]] = rej[order[0]] and ps[order[1]] <= alpha
    est_i = min(est["i_P2"], est["i_P4"])
    sup = {"i": bool(rej["i"] and est_i >= delta), "ii": bool(rej["ii"] and est["ii"] >= delta)}
    fut = {"i": bool((not sup["i"]) and (ub["i_P2"] < delta or ub["i_P4"] < delta)), "ii": bool((not sup["ii"]) and ub["ii"] < delta)}
    outcome = "O1" if sup["i"] and sup["ii"] else "O2" if sup["i"] else "O3" if fut["i"] and fut["ii"] else "O4"
    out.update(est=est, ub=ub, lb=lb, sup=sup, fut=fut, outcome=outcome)
    return out


def decide_full(est3, bs, delta=DELTA, alpha=0.025):
    B = len(bs)
    names = ["i_P2", "i_P4", "ii"]
    est = dict(zip(names, est3)); p = {k: (np.sum(bs[:, i] <= 0) + 1) / (B + 1) for i, k in enumerate(names)}
    ub = {k: float(np.percentile(bs[:, i], 97.5)) for i, k in enumerate(names)}
    lb = {k: float(np.percentile(bs[:, i], 2.5)) for i, k in enumerate(names)}
    ps = {"i": max(p["i_P2"], p["i_P4"]), "ii": p["ii"]}
    order = sorted(ps, key=ps.get)
    rej = {order[0]: ps[order[0]] <= alpha / 2}
    rej[order[1]] = rej[order[0]] and ps[order[1]] <= alpha
    est_i = min(est["i_P2"], est["i_P4"])
    sup = {"i": bool(rej["i"] and est_i >= delta), "ii": bool(rej["ii"] and est["ii"] >= delta)}
    fut = {"i": bool((not sup["i"]) and (ub["i_P2"] < delta or ub["i_P4"] < delta)), "ii": bool((not sup["ii"]) and ub["ii"] < delta)}
    outcome = "O1" if sup["i"] and sup["ii"] else "O2" if sup["i"] else "O3" if fut["i"] and fut["ii"] else "O4"
    return dict(est=est, lb=lb, ub=ub, sup=sup, fut=fut, outcome=outcome)


def one(args):
    scn, seed = args[:2]
    fullB = args[2] if len(args) > 2 else 0
    P, y = make_panel(N, seed, SCEN[scn])
    H, C6 = crossfit(P, y, seed)
    d = decide(H, C6, np.random.default_rng(seed + 7))
    if fullB:
        est3, _ = contrasts(H, C6)
        bs = full_boot(P, y, seed, fullB)
        d["full"] = decide_full(est3, bs)
        d["se_unit_boot_vs_full"] = [float((d["ub"][k] - d["lb"][k]) / 3.92) for k in ("i_P2", "i_P4", "ii")] + [float(x) for x in bs.std(0)]
    d["acc"] = {k: float(v.mean()) for k, v in H.items() if not k.startswith("ASTAR_b")}
    d["single_cell_acc"] = float((P[:, 0] == y).mean())
    d["conf_wrong"] = None
    ok = (P >= 0).sum(1) >= 9
    agree1 = ((P == 1).sum(1) / np.maximum((P >= 0).sum(1), 1))
    conf = ok & ((agree1 >= 0.9) | (agree1 <= 0.1))
    if conf.any():
        pred = (agree1 > 0.5).astype(int)
        d["conf_wrong"] = [int(conf.sum()), float((pred[conf] != y[conf]).mean())]
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="S1"); ap.add_argument("--reps", type=int, default=100); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--full-boot", type=int, default=0)
    a = ap.parse_args()
    t = time.time()
    res = [one((a.scenario, s, a.full_boot)) for s in range(a.reps)]  # serial: Pool hung under the Windows shell; run scenarios as separate processes
    est = {k: np.array([r["est"][k] for r in res]) for k in ("i_P2", "i_P4", "ii")}
    truth = {k: float(v.mean()) for k, v in est.items()}
    cov = {k: float(np.mean([r["lb"][k] <= truth[k] <= r["ub"][k] for r in res])) for k in est}
    oc = {o: sum(r["outcome"] == o for r in res) / len(res) for o in ("O1", "O2", "O3", "O4")}
    summ = dict(scenario=a.scenario, reps=a.reps, n_units=N, delta=DELTA, secs=round(time.time() - t),
                mean_acc={k: float(np.mean([r["acc"][k] for r in res])) for k in res[0]["acc"]},
                mean_single_cell_acc=float(np.mean([r["single_cell_acc"] for r in res])),
                truth_pp={k: 100 * v for k, v in truth.items()}, sd_est_pp={k: 100 * float(v.std()) for k, v in est.items()},
                coverage_95_two_sided=cov, P_superior={"i": float(np.mean([r["sup"]["i"] for r in res])), "ii": float(np.mean([r["sup"]["ii"] for r in res]))},
                P_futile={"i": float(np.mean([r["fut"]["i"] for r in res])), "ii": float(np.mean([r["fut"]["ii"] for r in res]))},
                outcome_rates=oc, mean_cbar=float(np.mean([r["cbar"] for r in res])),
                conf_wrong_mean=float(np.mean([r["conf_wrong"][1] for r in res if r["conf_wrong"]])) if any(r["conf_wrong"] for r in res) else None,
                conf_n_mean=float(np.mean([r["conf_wrong"][0] for r in res if r["conf_wrong"]])) if any(r["conf_wrong"] for r in res) else None)
    if a.full_boot:
        f = [r["full"] for r in res]
        summ["full_boot"] = dict(B=a.full_boot, coverage_95={k: float(np.mean([x["lb"][k] <= truth[k] <= x["ub"][k] for x in f])) for k in est},
            P_superior={t: float(np.mean([x["sup"][t] for x in f])) for t in ("i", "ii")}, P_futile={t: float(np.mean([x["fut"][t] for x in f])) for t in ("i", "ii")},
            outcome_rates={o: sum(x["outcome"] == o for x in f) / len(f) for o in ("O1", "O2", "O3", "O4")},
            mean_se_pp_unit_boot={k: 100 * float(np.mean([r["se_unit_boot_vs_full"][i] for r in res])) for i, k in enumerate(est)},
            mean_se_pp_full_boot={k: 100 * float(np.mean([r["se_unit_boot_vs_full"][3 + i] for r in res])) for i, k in enumerate(est)})
    d = ROOT / "artifacts/tables"; d.mkdir(parents=True, exist_ok=True)
    (d / f"sim_jb_{a.scenario}{"_full" if a.full_boot else ""}.json").write_text(json.dumps(summ, indent=2))
    print(json.dumps(summ, indent=1))
