"""CPU smoke on a SYNTHETIC panel: accuracy vs the external reference at matched per-item query budgets.
Budget 12 re-reads cells for the repeat baselines because only REP=2 real draws exist per cell, so repeat
policies are optimistic there; read budgets 2 and 6 for the fair comparison."""
import pathlib
import sys

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from judgedesign.data.panel import make_panel, to_A  # noqa: E402
from judgedesign.methods import alloc as A  # noqa: E402

POL = ["B1_repeat", "B2_reversal", "B3_prompt_ens", "B4_judge_ens", "B5_factorial"]
rows = []
for seed in range(20):
    for shared in (0.0, 1.0):
        ref, v = make_panel(900, seed, shared_bias=shared)
        vA = to_A(v)
        comp = A.dev_stats(vA[:300], ref[:300])
        te, rt = vA[300:], ref[300:]
        pr, used = A.run_fixed("B0", te, 1)
        rows.append([seed, shared, 1, "B0", (pr == rt).mean(), used / len(rt)])
        for budget in (2, 6, 12):
            for pol in POL:
                pr, used = A.run_fixed(pol, te, budget)
                rows.append([seed, shared, budget, pol, (pr == rt).mean(), used / len(rt)])
            for name, (pr, used) in [("M_intervention_aware", A.run_aware(te, comp, budget)),
                                     ("B6_var_adaptive_repeat", A.run_variance_adaptive_repeat(te, budget))]:
                rows.append([seed, shared, budget, name, (pr == rt).mean(), used / len(rt)])
d = pd.DataFrame(rows, columns=["seed", "shared_bias", "budget", "policy", "acc", "q_per_item"])
(ROOT / "artifacts/tables").mkdir(parents=True, exist_ok=True)
d.to_csv(ROOT / "artifacts/tables/pilot_smoke_synthetic.csv", index=False)
print(d.groupby(["budget", "policy", "shared_bias"]).acc.mean().unstack().round(3).to_string())
