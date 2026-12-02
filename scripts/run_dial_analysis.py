"""Execute protocol DIAL-v1 (docs/protocol_dial_v1.md). CPU only, no LLM calls.
Usage: python scripts/run_dial_analysis.py [--budgets 4 2 8] [--n-splits 100] [--anchors 150]
"""
import argparse
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from judgedesign.data.dial import load_mt_bench  # noqa: E402
from judgedesign.methods.policies import run_split  # noqa: E402

POL = ["P0", "P1", "P2", "P3", "P4", "P5", "P6"]


def main(budgets, n_splits, n_anchor, tag):
    V, y, q, judges = load_mt_bench(ROOT / "data/raw/dial")
    uq = np.unique(q)
    qi = {x: i for i, x in enumerate(uq)}
    qidx = np.array([qi[x] for x in q])
    out = {}
    for b in budgets:
        corr = np.zeros((len(uq), len(POL)))   # per-question correct sums (summed over splits where it is in test)
        nrec = np.zeros(len(uq))
        calls = np.zeros(len(POL)); ncalls = 0
        for s in range(n_splits):
            rng = np.random.default_rng(s)
            perm = rng.permutation(uq)
            dev_q, te_q = perm[: len(uq) // 2], perm[len(uq) // 2:]
            dev = np.where(np.isin(q, dev_q))[0]
            te = np.where(np.isin(q, te_q))[0]
            anc = rng.choice(dev, size=min(n_anchor, len(dev)), replace=False)
            res = run_split(V[anc], y[anc], V[dev], V[te], b)
            for j, p in enumerate(POL):
                if p not in res:
                    continue
                pred, c = res[p]
                hit = (pred == y[te]).astype(float)
                np.add.at(corr[:, j], qidx[te], hit)
                calls[j] += c
            np.add.at(nrec, qidx[te], 1.0)
            ncalls += 1
        acc = corr.sum(0) / nrec.sum()
        # paired cluster bootstrap over the 80 questions
        B = 10000
        brng = np.random.default_rng(12345)
        ix = brng.integers(0, len(uq), size=(B, len(uq)))
        bs_corr = corr[ix].sum(1)               # (B, P)
        bs_n = nrec[ix].sum(1)[:, None]
        bs_acc = bs_corr / bs_n
        J = {p: i for i, p in enumerate(POL)}
        def diff(a, bb):  # a, bb = policy names
            return bs_acc[:, J[a]] - bs_acc[:, J[bb]]
        best_a = max(["P3", "P5"], key=lambda p: acc[J[p]])
        best_l = max(["P2", "P4"], key=lambda p: acc[J[p]])
        best_s = best_a  # static anchor comparator for test (ii)
        t1 = diff(best_a, best_l)
        t2 = diff("P6", best_s)
        def summ(d, name, point):
            lo, hi = np.percentile(d, [2.5, 97.5])
            p = (np.sum(d <= 0) + 1) / (B + 1)
            return dict(test=name, point_pp=100 * point, ci_lo_pp=100 * lo, ci_hi_pp=100 * hi, p_one_sided=p)
        r1 = summ(t1, f"(i) {best_a} - {best_l}", acc[J[best_a]] - acc[J[best_l]])
        r2 = summ(t2, f"(ii) P6 - {best_s}", acc[J["P6"]] - acc[J[best_s]])
        ps = sorted([r1["p_one_sided"], r2["p_one_sided"]])
        holm = {r1["test"]: min(1.0, r1["p_one_sided"] * (1 if r1["p_one_sided"] == ps[0] else 1) * (2 if r1["p_one_sided"] == ps[0] else 1)),
                r2["test"]: min(1.0, r2["p_one_sided"] * (2 if r2["p_one_sided"] == ps[0] else 1))}
        # simple Holm: smallest p x2, other x1 (monotone fix)
        pm = {r1["test"]: r1["p_one_sided"], r2["test"]: r2["p_one_sided"]}
        order = sorted(pm, key=pm.get)
        adj = {order[0]: min(1.0, 2 * pm[order[0]])}
        adj[order[1]] = min(1.0, max(adj[order[0]], pm[order[1]]))
        for r in (r1, r2):
            r["holm_p"] = adj[r["test"]]
            r["decision_rule_met"] = bool(r["point_pp"] >= 2.0 and r["ci_lo_pp"] >= 0 and r["holm_p"] <= 0.05)
        out[str(b)] = dict(
            accuracy={p: float(acc[J[p]]) for p in POL},
            mean_calls={p: float(calls[J[p]] / ncalls) for p in POL},
            tests=[r1, r2], n_questions=int(len(uq)), n_records=int(len(y)), n_splits=n_splits, n_anchor=n_anchor,
        )
        print(f"b={b}: " + "  ".join(f"{p}={acc[J[p]]:.3f}({calls[J[p]]/ncalls:.2f}c)" for p in POL))
        for r in (r1, r2):
            print("   ", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    d = ROOT / "artifacts/tables"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"dial_v1_{tag}.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--budgets", type=int, nargs="+", default=[4, 2, 8])
    ap.add_argument("--n-splits", type=int, default=100)
    ap.add_argument("--anchors", type=int, default=150)
    ap.add_argument("--tag", default="primary")
    a = ap.parse_args()
    main(a.budgets, a.n_splits, a.anchors, a.tag)
