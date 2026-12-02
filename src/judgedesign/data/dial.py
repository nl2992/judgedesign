"""Load the DIAL MT-Bench panel as a vote matrix.

V[r, c] in {0: A, 1: B, 2: tie, -1: missing/invalid}, c = 2*judge + order (order 0 original, 1 swapped).
Duplicate (record, judge, order) rows: first kept. y[r] human majority label in {0,1,2}. q[r] = question id.
"""
import pathlib

import numpy as np
import pandas as pd

CLS = {"model_a": 0, "model_b": 1, "tie": 2}
ORD = {"original_anonymous": 0, "swapped_anonymous": 1}


def load_mt_bench(root):
    root = pathlib.Path(root)
    b = pd.read_parquet(root / "mt_bench/data/mt_bench_prepared.parquet")
    r = pd.read_parquet(root / "mt_bench/responses.parquet")
    judges = sorted(r["panel_judge"].unique())
    jix = {j: i for i, j in enumerate(judges)}
    rid = {x: i for i, x in enumerate(b["id"])}
    r = r[r["canonical_verdict"].isin(CLS) & r["condition_id"].isin(ORD) & r["record_id"].isin(rid)].copy()
    r["row"] = r["record_id"].map(rid)
    r["col"] = r["panel_judge"].map(jix) * 2 + r["condition_id"].map(ORD)
    r = r.drop_duplicates(["row", "col"])
    V = -np.ones((len(b), 2 * len(judges)), dtype=int)
    V[r["row"].to_numpy(), r["col"].to_numpy()] = r["canonical_verdict"].map(CLS).to_numpy()
    y = b["winner"].map(CLS).to_numpy()
    q = b["question_id"].to_numpy()
    return V, y, q, judges
