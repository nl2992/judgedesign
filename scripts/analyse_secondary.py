"""JB-v3.1 pre-specified secondary and exploratory analyses (protocol 14.17). No decision weight.
Written from the 14.17 text only, before any test unit was called. Reads test labels, so run it only after `run_jb.py --live --stage analyse`.
Usage: python scripts/analyse_secondary.py --out artifacts/runs/live_1 [--B 10000]
Writes <out>/secondary.json and <out>/secondary.md."""
import argparse, json, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from judgedesign import backends_jb as BJ, runner_jb as R  # noqa: E402
from judgedesign.methods import jb  # noqa: E402

DATA = [ROOT / "data/raw/judgebench/gpt.jsonl", ROOT / "data/raw/judgebench/claude.jsonl"]
JUDGES = ["luna", "deepseek", "qwen"]


def boot_idx(strata, B, seed):
    rng = np.random.default_rng(seed); n = len(strata); ix = np.empty((B, n), int); pos = 0
    for s in np.unique(strata):
        m = np.where(strata == s)[0]; ix[:, pos:pos + len(m)] = rng.choice(m, size=(B, len(m))); pos += len(m)
    return ix


def ci(v, ix):
    """mean, se, 95% percentile interval of a per-unit vector under the stratified bootstrap (ix: B x n)."""
    m = v[ix].mean(1)
    return dict(est=float(v.mean()), se=float(m.std()), lo=float(np.percentile(m, 2.5)), hi=float(np.percentile(m, 97.5)))


def pp(d):
    return {k: (100 * v if k != "n" else v) for k, v in d.items()}


def main(a):
    out = pathlib.Path(a.out)
    units, y = BJ.load_units(DATA)
    plan = json.loads((out / "plan.json").read_text()); log = R.Log(out / "calls.jsonl"); fz = R.load_frozen(out / "frozen.json")
    test = np.array(plan["test"]); rep = np.array(plan["rep"]); allu = np.arange(len(units))
    yt = y[test]; P = R.panel_from_log(log, test); Pall = R.panel_from_log(log, allu)
    names = sorted({units[i]["source"] for i in test}); strata = np.array([names.index(units[i]["source"]) for i in test])
    ix = boot_idx(strata, a.B, plan["seed"] + 21)
    res = jb.apply_frozen(fz, P, 100 + np.arange(len(test)))
    H = {k: jb.credit(res[k][0], yt) for k in ("P0", "P1", "P2", "P3", "P4", "P5", "ASTAR", "P6")}
    out_j = {}
    # (1) accuracy and paired differences
    out_j["accuracy_pct"] = {k: pp(ci(H[k], ix)) for k in H}
    out_j["diff_pp"] = {"ASTAR-P2": pp(ci(H["ASTAR"] - H["P2"], ix)), "ASTAR-P4": pp(ci(H["ASTAR"] - H["P4"], ix)), "P4-P2": pp(ci(H["P4"] - H["P2"], ix))}
    # reference line: all four DeepSeek cells (judge-only vote), not a decision comparator
    ds = jb.credit(jb.predict_majority(P, [2, 3, 8, 9]), yt)
    out_j["reference_deepseek_only_4cell_vote_pct"] = pp(ci(ds, ix)); out_j["diff_pp"]["ASTAR-DEEPSEEKONLY"] = pp(ci(H["ASTAR"] - ds, ix))
    # (2) per-cell, per-judge, position bias, order agreement, composition
    swap0 = np.array([units[i]["swap0"] for i in test])
    cells = []
    for c in range(12):
        k, o = c // 2, c % 2; r, j = k // 3, k % 3; p = P[:, c]; ok = p >= 0
        shownB = (p ^ (swap0 ^ o))[ok]                             # label ^ swapped = letter shown as B
        cells.append(dict(cell=c, judge=JUDGES[j], rubric=f"R{r + 1}", order=o, missing_pct=float(100 * (~ok).mean()),
                          acc_pct=float(100 * (p[ok] == yt[ok]).mean()) if ok.any() else None, shown_B_pct=float(100 * shownB.mean()) if ok.any() else None))
    out_j["per_cell"] = cells
    combos = []
    for k in range(6):
        a0, a1 = P[:, 2 * k], P[:, 2 * k + 1]; both = (a0 >= 0) & (a1 >= 0)
        combos.append(dict(combo=k, judge=JUDGES[k % 3], rubric=f"R{k // 3 + 1}", agree_pct=float(100 * (a0[both] == a1[both]).mean()) if both.any() else None,
                           two_order_acc_pct=float(100 * jb.credit(jb.predict_majority(P, [2 * k, 2 * k + 1]), yt).mean())))
    out_j["per_combination"] = combos
    ranked = fz["rank"][:fz["b"]]
    comp = lambda cs: {JUDGES[j]: sum(1 for c in cs if (c // 2) % 3 == j) for j in range(3)}
    out_j["composition"] = dict(ASTAR_cells=ranked, ASTAR_type=fz["typ"], ASTAR_judges=comp(ranked), P4_cells=fz["p4"], P4_judges=comp(fz["p4"]), P2="cyclic: every combination equally often")
    # (3) missing handling
    out_j["missing_by_policy_pct_units_with_any_missing"] = {
        "ASTAR": float(100 * (P[:, ranked] < 0).any(1).mean()), "P4": float(100 * (P[:, fz["p4"]] < 0).any(1).mean())}
    wrong_tie = lambda pol: (res[pol][0] == yt).astype(float)         # tie (0.5) counts as wrong
    out_j["sensitivity_tie_as_wrong_diff_pp"] = {"ASTAR-P4": pp(ci(wrong_tie("ASTAR") - wrong_tie("P4"), ix)), "ASTAR-P2": pp(ci(wrong_tie("ASTAR") - wrong_tie("P2"), ix))}
    comp_u = ~((P[:, ranked] < 0).any(1) | (P[:, fz["p4"]] < 0).any(1))
    if comp_u.sum() > 20:
        ixc = boot_idx(strata[comp_u], a.B, plan["seed"] + 22)
        out_j["sensitivity_complete_cases"] = dict(n=int(comp_u.sum()), ASTAR_minus_P4_pp=pp(ci((H["ASTAR"] - H["P4"])[comp_u], ixc)))
    # (4) D1 diagnostic on all 527 units, and repeats
    got = (Pall >= 0).sum(1); n1 = (Pall == 1).sum(1); n0 = (Pall == 0).sum(1)
    elig = (got >= 9) & (np.maximum(n0, n1) >= 0.9 * np.maximum(got, 1))
    cons = (n1 > n0).astype(int); wrong = (cons != y)
    sU = np.array([names.index(units[i]["source"]) if units[i]["source"] in names else len(names) for i in allu])
    d1 = dict(eligible=int(elig.sum()), eligible_frac=float(elig.mean()), consensus_wrong_share=float(wrong[elig].mean()) if elig.any() else None)
    if elig.sum() > 5:
        ixd = boot_idx(sU[elig], a.B, plan["seed"] + 23); d1["interval_95"] = [float(np.percentile(wrong[elig][ixd].mean(1), q)) for q in (2.5, 97.5)]
    d1["gate_met"] = bool(d1["eligible"] >= 50 and d1.get("interval_95", [0])[0] >= 0.05); out_j["D1"] = d1
    if (plan["rep"] and any(k[0] == "D" for k in log.done)):
        P1 = R.panel_from_log(log, rep, nonce=1); P0 = R.panel_from_log(log, rep, nonce=0); rr = []
        for c in range(12):
            both = (P0[:, c] >= 0) & (P1[:, c] >= 0)
            rr.append(dict(cell=c, judge=JUDGES[(c // 2) % 3], agree_pct=float(100 * (P0[both, c] == P1[both, c]).mean()) if both.any() else None, flip_pct=float(100 * (P0[both, c] != P1[both, c]).mean()) if both.any() else None))
        out_j["repeats"] = dict(per_cell=rr, note="Qwen is deterministic (logit read), so its flip rate is 0 by construction")
    (out / "secondary.json").write_text(json.dumps(out_j, indent=1))
    md = ["# Secondary analyses (exploratory, no decision weight)", "", "| policy | acc % | 95% interval |", "|---|---|---|"]
    md += [f"| {k} | {v['est']:.1f} | {v['lo']:.1f} to {v['hi']:.1f} |" for k, v in out_j["accuracy_pct"].items()]
    md += ["", "| difference | pp | 95% interval |", "|---|---|---|"] + [f"| {k} | {v['est']:.2f} | {v['lo']:.2f} to {v['hi']:.2f} |" for k, v in out_j["diff_pp"].items()]
    md += ["", "| cell | judge | rubric | order | missing % | acc % | shown-B % |", "|---|---|---|---|---|---|---|"]
    md += [f"| {c['cell']} | {c['judge']} | {c['rubric']} | {c['order']} | {c['missing_pct']:.1f} | {c['acc_pct']:.1f} | {c['shown_B_pct']:.1f} |" for c in cells if c["acc_pct"] is not None]
    (out / "secondary.md").write_text("\n".join(md)); print("\n".join(md))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--B", type=int, default=10000)
    main(ap.parse_args())
