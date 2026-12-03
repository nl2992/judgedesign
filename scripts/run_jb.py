"""JB-v3 workflow. Default: DRY RUN on SYNTHETIC data (no LLM, no network): stages A, B, C1, freeze, C2, D, then blinded analysis.
  python scripts/run_jb.py --scenario S2 --seed 1 --out artifacts/runs/dry_S2_1
--live: the real JudgeBench run, one stage per invocation (plan, A, B, C1, freeze, C2, D, analyse, status). Every call stage needs JD_ALLOW_LIVE=1;
a manifest hashes code, prompts and the plan at the first call and later stages refuse to run if they changed.
  python scripts/run_jb.py --live --out artifacts/runs/live_1 --stage plan
  JD_ALLOW_LIVE=1 python scripts/run_jb.py --live --out artifacts/runs/live_1 --stage A [--max-calls N]
--live --stub replaces the three judges with a deterministic fake (plumbing test; output dir must contain 'stub'; results are meaningless)."""
import argparse, hashlib, json, os, pathlib, sys
import numpy as np
from scipy.stats import norm
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import sim_jb as S  # noqa: E402
import sim_jb_vfix as V  # noqa: E402
import sim_jb_split as SP  # noqa: E402
from judgedesign import runner_jb as R  # noqa: E402
from judgedesign.methods import jb  # noqa: E402

DELTA = 0.03


class SynthBackend:
    """Replays a synthetic panel; nonce > 0 flips 10% of picks; 3% of replies are invalid (empty)."""
    def __init__(self, P, seed, invalid=0.03):
        self.P, self.seed, self.invalid, self.n = P, seed, invalid, 0

    def call(self, be, unit, cell, nonce):
        self.n += 1
        r = np.random.default_rng([self.seed, self.n]).random(2)
        if r[0] < self.invalid:
            return None
        p = int(self.P[unit, cell])
        if p < 0:
            return -1
        return p ^ int(nonce > 0 and r[1] < 0.1)


def requests(units, cells, nonce, rng):
    q = [(int(u), c, nonce) for u in units for c in cells]
    return [q[i] for i in rng.permutation(len(q))]


def analyse(P_test, y_test, strata, fz, idx, seed, B=10000):
    """Blinded analysis: the only place test labels are used. Stratified bootstrap, primary test (i), (ii) descriptive."""
    res = jb.apply_frozen(fz, P_test, idx)
    D = SP.contrasts_from(res, y_test, slice(None))
    est = D.mean(1)
    rng = np.random.default_rng(seed)
    nt = D.shape[1]; ix = np.empty((B, nt), int); pos = 0
    for s in np.unique(strata):
        m = np.where(strata == s)[0]; ix[:, pos:pos + len(m)] = rng.choice(m, size=(B, len(m))); pos += len(m)
    se = np.array([D[i][ix].mean(1).std() for i in range(3)])
    p = np.where(se > 0, norm.sf(est / np.where(se > 0, se, 1)), np.where(est > 0, 0.0, 1.0))
    pi, est_i = max(p[0], p[1]), min(est[0], est[1])
    sup = bool(pi <= 0.025 and est_i >= DELTA)
    fut = bool(not sup and (est[0] + 1.96 * se[0] < DELTA or est[1] + 1.96 * se[1] < DELTA))
    return dict(est_pp=(100 * est).tolist(), se_pp=(100 * se).tolist(), p_i=float(pi), primary="superior" if sup else "futile" if fut else "inconclusive",
                test_ii_descriptive=dict(est_pp=100 * est[2], lower_pp=100 * (est[2] - 1.96 * se[2]), upper_pp=100 * (est[2] + 1.96 * se[2])),
                astar=res["ASTAR_type"], mean_p6_calls=float(res["P6"][1].mean()))


def main(a):
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    P, y = S.make_panel(S.N, a.seed, S.SCEN[a.scenario])
    order = np.random.default_rng(a.seed).permutation(S.N)          # frozen seeded unit ordering
    train, test = order[:100], order[100:]
    be = SynthBackend(P, a.seed); log = R.Log(out / "calls.jsonl"); rng = np.random.default_rng(a.seed + 11)
    plan = [("A", train[:5], 80), ("B", train[5:30], 360), ("C1", train[30:100], 900)]
    for st, units, cap in plan:
        R.run_stage(st, requests(units, range(12), 0, rng), be, log, max_calls=a.cap.get(st, cap))
    Ptr = R.panel_from_log(log, train)
    rec = R.freeze_after_c1(Ptr, y[train[:60]], 4, a.seed, out / "frozen.json")          # anchors = first 60 training units
    R.run_stage("C2", requests(test, range(12), 0, rng), be, log)
    rep = rng.permutation(test)[:120]
    R.run_stage("D", requests(rep, range(12), 1, rng), be, log)
    fz = R.load_frozen(out / "frozen.json")
    Pte = R.panel_from_log(log, test)
    strata = np.random.default_rng(a.seed + 7).integers(0, 4, len(test))
    result = analyse(Pte, y[test], strata, fz, 100 + np.arange(len(test)), a.seed)
    result.update(frozen_sha=rec["sha256"][:12], calls=log.attempts_stage, calls_total=sum(log.attempts_stage.values()), backend_calls=log.attempts_backend)
    (out / "result.json").write_text(json.dumps(result, indent=1)); print(json.dumps(result, indent=1))


# ----------------------------------------------------------------------------------------------- live mode
N_TRAIN, N_ANCHOR, N_REP = 100, 60, 120
STAGE_UNITS = {"A": (0, 5), "B": (5, 30), "C1": (30, 100)}          # slices of the plan's training list
STAGE_ORDER = ["A", "B", "C1", "freeze", "C2", "D", "analyse"]
CODE = ["src/judgedesign/runner_jb.py", "src/judgedesign/backends_jb.py", "src/judgedesign/methods/jb.py", "scripts/run_jb.py",
        "prompts/R1_v1.txt", "prompts/R2_v1.txt"]
DATA = [ROOT / "data/raw/judgebench/gpt.jsonl", ROOT / "data/raw/judgebench/claude.jsonl"]
WORKERS = {0: 2, 1: 12, 2: 1}                                         # luna (Codex quota), DeepSeek, local Qwen (one GPU)


def fsha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _alloc(counts, total):
    """Largest-remainder proportional allocation of `total` over strata with sizes `counts` (dict)."""
    n = sum(counts.values()); raw = {k: total * v / n for k, v in counts.items()}
    got = {k: int(r) for k, r in raw.items()}
    for k in sorted(raw, key=lambda k: (-(raw[k] - got[k]), k))[: total - sum(got.values())]:
        got[k] += 1
    return got


def make_plan(units, seed=0):
    """Source-stratified, seeded: 100 training units (first 60 = anchors), 427 test, 120 repeat units drawn from test. Written once."""
    rng = np.random.default_rng(seed + 100)
    by = {}
    for i, u in enumerate(units):
        by.setdefault(u["source"], []).append(i)
    tr_n = _alloc({k: len(v) for k, v in by.items()}, N_TRAIN)
    train, test = [], []
    for k in sorted(by):
        idx = rng.permutation(by[k]).tolist(); train += idx[: tr_n[k]]; test += idx[tr_n[k]:]
    train = [train[i] for i in rng.permutation(len(train))]          # mixed sources in the first 5/30 and in the anchors
    test = sorted(test)
    tby = {}
    for i in test:
        tby.setdefault(units[i]["source"], []).append(i)
    rp_n = _alloc({k: len(v) for k, v in tby.items()}, N_REP)
    rep = sorted(i for k in sorted(tby) for i in rng.permutation(tby[k])[: rp_n[k]].tolist())
    return dict(seed=seed, n_units=len(units), train=[int(i) for i in train], test=[int(i) for i in test], rep=[int(i) for i in rep],
                sources={k: len(v) for k, v in by.items()}, pair_ids_sha=hashlib.sha256(json.dumps([u["pair_id"] for u in units]).encode()).hexdigest())


def _chats(stub):
    from judgedesign import backends_jb as BJ
    if stub:
        def fake(j):
            def chat(msgs, nonce):
                h = hashlib.sha256((str(j) + msgs[0]["content"] + str(nonce)).encode()).digest()[0]
                return None if h % 50 == 0 else ("A" if h % 2 else "B")
            return chat
        return {j: fake(j) for j in range(3)}
    return {0: BJ.codex_chat(), 1: BJ.deepseek_chat(), 2: BJ.local_chat()}


def _manifest(out, stub, amend=None):
    cur = dict(code={f: fsha(ROOT / f) for f in CODE}, protocol=fsha(ROOT / "docs/protocol_judgebench_v3.md"), stub=stub,
               judges=["gpt-6-luna(codex,low)", "deepseek-flash(max_tokens=16000)", "Qwen/Qwen2.5-3B-Instruct(logit read)"], caps=dict(R.STAGES), backend_caps=list(R.BACKEND_CAPS))
    path = out / "manifest.json"
    if not path.exists():
        path.write_text(json.dumps(dict(cur, created=__import__("time").strftime("%Y-%m-%d %H:%M:%S")), indent=1)); return
    old = json.loads(path.read_text())
    same_total = sum(old["backend_caps"]) == sum(cur["backend_caps"])          # a reallocation among backends keeps the total
    if amend and (old["code"] != cur["code"] or old["backend_caps"] != cur["backend_caps"]) and old["stub"] == cur["stub"] and old["caps"] == cur["caps"] and same_total:
        old.setdefault("amendments", []).append(dict(time=__import__("time").strftime("%Y-%m-%d %H:%M:%S"), reason=amend, changed=[f for f in cur["code"] if cur["code"][f] != old["code"].get(f)],
                                                      old_code=old["code"], new_code=cur["code"]))
        old["amendments"][-1].update(old_backend_caps=old["backend_caps"], new_backend_caps=cur["backend_caps"])
        old["code"] = cur["code"]; old["judges"] = cur["judges"]; old["backend_caps"] = cur["backend_caps"]; path.write_text(json.dumps(old, indent=1))
    if old["code"] != cur["code"] or old["stub"] != cur["stub"] or old["caps"] != cur["caps"] or old["backend_caps"] != cur["backend_caps"]:
        raise SystemExit("REFUSED: code, prompts, caps or mode changed since the first call (see manifest.json). Start a new run directory or revert.")
    if old["protocol"] != cur["protocol"]:
        print("WARNING: protocol document changed since the first call (allowed only for ledger or amendment text).")


def _reqs(units, nonce, rng):
    return requests(units, range(12), nonce, rng)


def _complete(log, stage, reqs):
    return all((stage, u, c, n) in log.done for u, c, n in reqs)


def live(a):
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if a.stub and "stub" not in out.name:
        raise SystemExit("--stub output directory name must contain 'stub'")
    from judgedesign import backends_jb as BJ
    units, y = BJ.load_units(DATA)
    pp = out / "plan.json"
    if a.stage == "plan":
        if pp.exists():
            raise SystemExit("plan.json already exists; it is frozen and is never overwritten")
        plan = make_plan(units); plan["sha256"] = R.sha({k: v for k, v in plan.items()}); pp.write_text(json.dumps(plan, indent=1))
        print(f"plan written: train {len(plan['train'])} test {len(plan['test'])} rep {len(plan['rep'])} sha {plan['sha256'][:12]}"); return
    if not pp.exists():
        raise SystemExit("run --stage plan first")
    plan = json.loads(pp.read_text()); chk = {k: v for k, v in plan.items() if k != "sha256"}
    if R.sha(chk) != plan["sha256"] or plan["pair_ids_sha"] != hashlib.sha256(json.dumps([u["pair_id"] for u in units]).encode()).hexdigest():
        raise SystemExit("plan.json does not match its hash or the data")
    train, test, rep = plan["train"], plan["test"], plan["rep"]
    log = R.Log(out / "calls.jsonl")
    if a.stage == "status":
        print(json.dumps(dict(attempts_stage=log.attempts_stage, attempts_backend=log.attempts_backend, done=len(log.done)), indent=1)); return
    seeds = {s: np.random.default_rng([plan["seed"], 500 + i]) for i, s in enumerate(["A", "B", "C1", "C2", "D"])}
    ix = STAGE_ORDER.index(a.stage)
    # stage gates: everything earlier must be complete
    pre = {"A": [], "B": ["A"], "C1": ["A", "B"], "C2": ["A", "B", "C1"], "D": ["C2"]}.get(a.stage, ["A", "B", "C1", "C2"] if a.stage == "analyse" else ["A", "B", "C1"])
    for st in pre:
        sl = STAGE_UNITS.get(st); un = [train[i] for i in range(*sl)] if sl else test if st == "C2" else rep
        if not _complete(log, st, _reqs(un, 0, np.random.default_rng(0))):
            raise SystemExit(f"gate: stage {st} is not complete; finish it before {a.stage}")
    if a.stage == "analyse":
        fz = R.load_frozen(out / "frozen.json")                                   # hash-checked
        test_arr = np.array(test); Pte = R.panel_from_log(log, test_arr)
        strata_names = sorted({units[i]["source"] for i in test}); strata = np.array([strata_names.index(units[i]["source"]) for i in test])
        res = analyse(Pte, y[test_arr], strata, fz, 100 + np.arange(len(test)), plan["seed"])
        res.update(frozen_sha=json.loads((out / "frozen.json").read_text())["sha256"][:12], calls=log.attempts_stage, calls_total=sum(log.attempts_stage.values()), backend_calls=log.attempts_backend,
                   stub=a.stub)
        (out / "result.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1)); return
    if a.stage == "freeze":
        fp = out / "frozen.json"
        if fp.exists():
            raise SystemExit("frozen.json exists; policies are frozen once")
        tr = np.array(train); Ptr = R.panel_from_log(log, tr)                      # uses training labels only (anchors); test labels untouched
        rec = R.freeze_after_c1(Ptr, y[tr[:N_ANCHOR]], 4, plan["seed"], fp)
        print("frozen", rec["sha256"][:12]); return
    # call stages
    if not a.stub and os.environ.get("JD_ALLOW_LIVE") != "1":
        raise SystemExit("set JD_ALLOW_LIVE=1 to make live calls (approved runs only; see docs/llm_budget.md)")
    if a.stage in ("C2", "D") and not (out / "frozen.json").exists():
        raise SystemExit("freeze first: C2 and D run only after the policies are frozen")
    if a.stage in ("C2", "D"):
        R.load_frozen(out / "frozen.json")
    _manifest(out, a.stub, a.amend)
    if a.stage in STAGE_UNITS:
        lo, hi = STAGE_UNITS[a.stage]; un, nonce = [train[i] for i in range(lo, hi)], 0
    else:
        un, nonce = (test, 0) if a.stage == "C2" else (rep, 1)
    reqs = _reqs(un, nonce, seeds[a.stage])
    skip = set(a.skip or [])
    run_reqs = [r for r in reqs if (r[1] // 2) % 3 not in skip]        # --skip lets the other backends proceed while one is blocked (billing, GPU); completeness is still judged on all
    ch = _chats(a.stub); be = BJ.PanelBackend(units, [ch[j] for j in range(3)])
    workers = {0: a.w0, 1: a.w1, 2: a.w2}
    cap = a.max_calls if a.max_calls is not None else R.STAGES[a.stage]
    t = __import__("time").time()
    try:
        R.run_stage(a.stage, run_reqs, be, log, max_calls=cap, workers=workers)
        status = "complete" if _complete(log, a.stage, reqs) else "incomplete"
    except R.CapReached as e:
        status = f"CAP REACHED: {e}"
    brate = {b: (round(be.stats[b][1] / be.stats[b][0], 3) if b in be.stats else None) for b in range(3)}
    print(json.dumps(dict(stage=a.stage, status=status, attempts_stage=log.attempts_stage, attempts_backend=log.attempts_backend,
                          invalid_first_try_rate=brate, secs=round(__import__("time").time() - t)), indent=1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--scenario", default="S2"); ap.add_argument("--seed", type=int, default=1); ap.add_argument("--out", default="artifacts/runs/dry")
    ap.add_argument("--live", action="store_true"); ap.add_argument("--stub", action="store_true"); ap.add_argument("--stage", choices=["plan", "status"] + STAGE_ORDER)
    ap.add_argument("--amend", default=None, help="record a technical amendment (reason text) when code changed since the manifest; caps and mode cannot change")
    ap.add_argument("--skip", type=int, nargs="*", help="backend ids to leave out of this invocation (0 luna, 1 deepseek, 2 qwen)")
    ap.add_argument("--max-calls", type=int, default=None, help="lower the stage cap (never raises it)")
    ap.add_argument("--w0", type=int, default=WORKERS[0]); ap.add_argument("--w1", type=int, default=WORKERS[1]); ap.add_argument("--w2", type=int, default=WORKERS[2])
    a = ap.parse_args()
    if a.live:
        if not a.stage:
            ap.error("--live needs --stage")
        live(a)
    else:
        a.cap = {}; main(a)
