"""JB-v3 Stage A smoke: a hard-capped handful of LIVE calls on real JudgeBench training units. Requires JD_ALLOW_LIVE=1.
Judges are chosen with --judges (0 luna, 1 deepseek, 2 Phi-4-mini). Usage: JD_ALLOW_LIVE=1 python scripts/smoke_jb.py --judges 0 2 --max-calls 14"""
import argparse, json, pathlib, sys, time
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from judgedesign import backends_jb as B, runner_jb as R  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("--judges", type=int, nargs="+", required=True); ap.add_argument("--max-calls", type=int, required=True)
ap.add_argument("--out", default="artifacts/runs/smoke"); ap.add_argument("--workers", type=int, default=1); a = ap.parse_args()
units, y = B.load_units([ROOT / "data/raw/judgebench/gpt.jsonl", ROOT / "data/raw/judgebench/claude.jsonl"])
chats = {0: B.codex_chat(), 1: B.deepseek_chat(), 2: B.local_chat()}
be = B.PanelBackend(units, [chats[j] if j in a.judges else (lambda m, n: (_ for _ in ()).throw(RuntimeError("judge not enabled"))) for j in range(3)])
rng = np.random.default_rng(0)
per = a.max_calls // len(a.judges)
q = []
for j in a.judges:                                    # first `per` requests per judge from the first 5 units, mixed rubrics and orders
    cells = [c for c in range(12) if (c // 2) % 3 == j]
    reqs = [(u, c, 0) for u in range(5) for c in cells]
    q += [reqs[i] for i in rng.permutation(len(reqs))[:per]]
q = [q[i] for i in rng.permutation(len(q))]
log = R.Log(pathlib.Path(a.out) / "calls.jsonl"); t = time.time()
try:
    R.run_stage("A", q, be, log, max_calls=a.max_calls, workers={j: a.workers for j in a.judges})
except R.CapReached as e:
    print("cap:", e)
rows = [json.loads(l) for l in (pathlib.Path(a.out) / "calls.jsonl").read_text().splitlines()]
summ = dict(attempts=len(rows), by_backend={b: sum(r["backend"] == b for r in rows) for b in a.judges}, invalid_first_try={b: int(be.stats.get(b, [0, 0])[1]) for b in a.judges},
            picks={b: [r["pick"] for r in rows if r["backend"] == b and r["final"]] for b in a.judges}, secs=round(time.time() - t))
(pathlib.Path(a.out) / "summary.json").write_text(json.dumps(summ, indent=1)); print(json.dumps(summ))
