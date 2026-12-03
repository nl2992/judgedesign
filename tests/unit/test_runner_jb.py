import sys, pathlib, json, numpy as np, pytest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src")); sys.path.insert(0, str(ROOT / "scripts"))
import run_jb as RJ
from judgedesign import runner_jb as R
import sim_jb as S


def _be():
    P, y = S.make_panel(527, 1, S.SCEN["S2"]); return RJ.SynthBackend(P, 1), P, y


def test_cap_stops_and_resume_completes(tmp_path):
    be, P, y = _be(); log = R.Log(tmp_path / "c.jsonl"); rng = np.random.default_rng(0)
    q = RJ.requests(range(5), range(12), 0, rng)
    with pytest.raises(R.CapReached):
        R.run_stage("A", q, be, log, max_calls=30)
    assert log.attempts_stage["A"] == 30                       # never exceeds the cap, retries included
    log2 = R.Log(tmp_path / "c.jsonl")                          # resume from disk
    assert log2.attempts_stage["A"] == 30 and len(log2.done) <= 30
    R.run_stage("A", q, be, log2)                               # finishes under the real cap (80)
    assert all(("A", u, c, 0) in log2.done for u in range(5) for c in range(12))


def test_repeat_nonce_is_a_separate_key(tmp_path):
    be, P, y = _be(); log = R.Log(tmp_path / "c.jsonl")
    R.run_stage("D", [(0, 0, 0), (0, 0, 1)], be, log)
    assert ("D", 0, 0, 0) in log.done and ("D", 0, 0, 1) in log.done


def test_frozen_hash_detects_edit(tmp_path):
    be, P, y = _be(); Ptr = P[:100]
    R.freeze_after_c1(Ptr, y[:60], 4, 1, tmp_path / "f.json")
    R.load_frozen(tmp_path / "f.json")
    rec = json.loads((tmp_path / "f.json").read_text()); rec["frozen"]["m"] += 1; (tmp_path / "f.json").write_text(json.dumps(rec))
    with pytest.raises(RuntimeError):
        R.load_frozen(tmp_path / "f.json")


class _Fake:
    """Thread-safe fake: pick = (unit+cell)%2, invalid on first try for every 7th cell to exercise retries."""
    def __init__(self, boom_after=None):
        import threading; self.n = 0; self.l = threading.Lock(); self.boom_after = boom_after; self.seen = {}
    def call(self, be, unit, cell, nonce):
        import time; time.sleep(0.002)
        with self.l:
            self.n += 1
            if self.boom_after is not None and self.n > self.boom_after:
                raise RuntimeError("HTTP 429")
            k = (unit, cell); self.seen[k] = self.seen.get(k, 0) + 1
            if cell % 7 == 0 and self.seen[k] == 1:
                return None
        return (unit + cell) % 2


def _reqs(n_units=5):
    return [(u, c, 0) for u in range(n_units) for c in range(12)]


def test_concurrent_matches_sequential(tmp_path):
    l1, l2 = R.Log(tmp_path / "s.jsonl"), R.Log(tmp_path / "p.jsonl")
    R.run_stage("A", _reqs(), _Fake(), l1)
    R.run_stage("A", _reqs(), _Fake(), l2, workers={0: 3, 1: 8, 2: 2})
    assert l1.done == l2.done and l1.attempts_stage == l2.attempts_stage


def test_concurrent_cap_is_exact(tmp_path):
    log = R.Log(tmp_path / "c.jsonl")
    with pytest.raises(R.CapReached):
        R.run_stage("A", _reqs(), _Fake(), log, max_calls=25, workers={0: 4, 1: 4, 2: 4})
    assert log.attempts_stage["A"] == 25
    assert len((tmp_path / "c.jsonl").read_text().splitlines()) == 25          # every counted attempt is on disk
    assert R.Log(tmp_path / "c.jsonl").attempts_stage["A"] == 25


def test_error_is_logged_and_counted_then_resumable(tmp_path):
    log = R.Log(tmp_path / "e.jsonl")
    with pytest.raises(RuntimeError):
        R.run_stage("A", _reqs(), _Fake(boom_after=10), log, workers={0: 2, 1: 2, 2: 2})
    rows = [json.loads(l) for l in (tmp_path / "e.jsonl").read_text().splitlines()]
    assert any(r["reply"] == "ERROR RuntimeError" and not r["final"] for r in rows)
    log2 = R.Log(tmp_path / "e.jsonl")
    assert log2.attempts_stage["A"] == len(rows)                               # failed attempts stay counted on resume
    R.run_stage("A", _reqs(), _Fake(), log2, workers={1: 4})
    assert all(("A", u, c, 0) in log2.done for u in range(5) for c in range(12))


def test_live_plan_is_stratified_and_disjoint():
    from judgedesign import backends_jb as BJ
    units, y = BJ.load_units(RJ.DATA)
    pl = RJ.make_plan(units)
    tr, te, rp = set(pl["train"]), set(pl["test"]), set(pl["rep"])
    assert len(tr) == 100 and len(te) == 427 and not tr & te and tr | te == set(range(len(units)))
    assert len(rp) == 120 and rp <= te
    for k, n in pl["sources"].items():                         # proportional allocation within one unit of exact
        got = sum(units[i]["source"] == k for i in tr)
        assert abs(got - 100 * n / len(units)) < 1
    assert RJ.make_plan(units) == pl                            # deterministic


class _Flaky(_Fake):
    """Raises TransportError on every 5th call; records meta."""
    def __init__(self, always=False):
        super().__init__(); self.always = always; self.last_meta = None
    def call(self, be, unit, cell, nonce):
        with self.l:
            self.n += 1; n = self.n
        if self.always or n % 5 == 0:
            raise R.TransportError("ConnectionResetError")
        self.last_meta = {"finish": "stop"}
        return (unit + cell) % 2


def test_transport_errors_are_counted_not_fatal_and_do_not_use_tries(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "BACKOFF_S", 0)
    log = R.Log(tmp_path / "t.jsonl")
    R.run_stage("A", _reqs(), _Flaky(), log, workers={0: 3, 1: 3, 2: 3})        # no exception: the run finishes
    assert all(("A", u, c, 0) in log.done for u in range(5) for c in range(12))
    rows = [json.loads(l) for l in (tmp_path / "t.jsonl").read_text().splitlines()]
    tr = [r for r in rows if (r["reply"] or "").startswith("TRANSPORT")]
    assert tr and all(not r["final"] for r in tr)
    assert log.attempts_stage["A"] == len(rows)                                  # every attempt counted, including failed ones
    assert any(r.get("meta") == {"finish": "stop"} for r in rows)                # finish reason is logged


def test_transport_errors_give_up_after_max_in_a_row(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "BACKOFF_S", 0)
    log = R.Log(tmp_path / "g.jsonl")
    with pytest.raises(R.TransportError):
        R.run_stage("A", _reqs(), _Flaky(always=True), log)
    assert log.attempts_stage["A"] == R.MAX_TRANSPORT * 3 or log.attempts_stage["A"] >= R.MAX_TRANSPORT   # stops, does not loop forever


def test_transport_errors_still_respect_caps(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "BACKOFF_S", 0)
    log = R.Log(tmp_path / "c.jsonl")
    with pytest.raises(R.CapReached):
        R.run_stage("A", _reqs(), _Flaky(), log, max_calls=20, workers={0: 2, 1: 2, 2: 2})
    assert log.attempts_stage["A"] == 20
