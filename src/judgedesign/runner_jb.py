"""JB-v3 runner: staged, capped, resumable, label-blind for test units. No network code here: a backend is any object with
call(backend_id, unit, cell, nonce) -> pick in {0, 1} (dataset A/B label space), -1 for a valid reply with no pick (final, not retried), or None for an invalid/empty reply (retried, each try counts).
Cell c = 2k+o, k = 3r+j, judge j = backend id. Log = append-only jsonl; key (stage, unit, cell, nonce); every attempt counts."""
import hashlib, json, pathlib, threading, time
import numpy as np
from judgedesign.methods import jb

STAGES = {"A": 80, "B": 360, "C1": 900, "C2": 5400, "D": 1560}      # protocol section 6 caps
BACKEND_CAPS = (2640, 3010, 2590)                                    # sum 8,240 (reallocated 2026-12-03, protocol 14.16; was 2747/2747/2746)
MAX_TRIES = 2     # protocol: retry once


class CapReached(RuntimeError):
    pass


class TransportError(RuntimeError):
    """A network-level failure (reset, timeout, 429/5xx, truncated body). The attempt may have been billed, so it is logged and counted,
    but it does not use one of the MAX_TRIES and does not stop the run; MAX_TRANSPORT in a row for one request does."""


MAX_TRANSPORT = 4
BACKOFF_S = 5


class Log:
    """Thread-safe: counters are reserved under a lock before a call, so caps hold exactly under concurrency."""
    def __init__(self, path):
        self.path = pathlib.Path(path); self.path.parent.mkdir(parents=True, exist_ok=True)
        self.done, self.attempts_stage, self.attempts_backend = {}, {}, {}
        self.lock = threading.Lock()
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                r = json.loads(line); self._count(r)
                if r["final"]:
                    self.done[(r["stage"], r["unit"], r["cell"], r["nonce"])] = r["pick"]

    def _count(self, r):
        self.attempts_stage[r["stage"]] = self.attempts_stage.get(r["stage"], 0) + 1
        self.attempts_backend[r["backend"]] = self.attempts_backend.get(r["backend"], 0) + 1

    def reserve(self, stage, be, cap):
        """Atomically claim one attempt against the stage and backend caps; raises CapReached instead of exceeding."""
        with self.lock:
            s, b = self.attempts_stage.get(stage, 0), self.attempts_backend.get(be, 0)
            if s >= cap or b >= BACKEND_CAPS[be]:
                raise CapReached(f"{stage}: cap reached (stage {s}/{cap}, backend {be} {b})")
            self.attempts_stage[stage] = s + 1; self.attempts_backend[be] = b + 1

    def add(self, r, counted=False):
        """Append a record. counted=True means reserve() already counted this attempt."""
        with self.lock:
            with open(self.path, "a") as f:
                f.write(json.dumps(r) + "\n")
            if not counted:
                self._count(r)
            if r["final"]:
                self.done[(r["stage"], r["unit"], r["cell"], r["nonce"])] = r["pick"]


def _one(stage, unit, cell, nonce, be, backend, log, cap):
    tries = transport = 0
    while tries < MAX_TRIES:
        log.reserve(stage, be, cap)
        base = dict(stage=stage, unit=int(unit), cell=int(cell), nonce=int(nonce), backend=be)
        try:
            pick = backend.call(be, unit, cell, nonce)
        except TransportError as e:
            transport += 1
            log.add(dict(base, pick=-1, final=False, reply=f"TRANSPORT {e}"[:120]), counted=True)
            if transport >= MAX_TRANSPORT:
                raise
            time.sleep(BACKOFF_S * 2 ** (transport - 1))
            continue
        except Exception as e:                       # anything else may have been billed: keep it counted, log it, stop the run
            log.add(dict(base, pick=-1, final=False, reply="ERROR " + type(e).__name__), counted=True)
            raise
        tries += 1
        final = pick is not None or tries == MAX_TRIES
        rec = dict(base, pick=-1 if pick is None else int(pick), final=final, reply=getattr(backend, "last_reply", None))
        meta = getattr(backend, "last_meta", None)
        if meta:
            rec["meta"] = meta
        log.add(rec, counted=True)
        if final:
            return


def run_stage(stage, requests, backend, log, max_calls=None, workers=None):
    """requests: list of (unit, cell, nonce) already shuffled with the fixed seed. Never exceeds a cap (CapReached).
    workers: {backend_id: n_threads}, default 1 each. Backends run concurrently; order within a backend follows `requests`.
    Any error stops all workers after their in-flight call; the log keeps every attempt, so a rerun resumes."""
    cap = min(max_calls if max_calls is not None else STAGES[stage], STAGES[stage])
    workers = workers or {}
    queues = {0: [], 1: [], 2: []}
    for unit, cell, nonce in requests:
        if (stage, unit, cell, nonce) not in log.done:
            queues[(cell // 2) % 3].append((unit, cell, nonce))
    stop, errors = threading.Event(), []
    qlock = threading.Lock()

    def worker(be):
        q = queues[be]
        while not stop.is_set():
            with qlock:
                if not q:
                    return
                unit, cell, nonce = q.pop(0)
            try:
                _one(stage, unit, cell, nonce, be, backend, log, cap)
            except BaseException as e:
                errors.append(e); stop.set(); return

    threads = [threading.Thread(target=worker, args=(be,)) for be in queues for _ in range(max(1, workers.get(be, 1))) if queues[be]]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    if errors:
        raise next((e for e in errors if isinstance(e, CapReached)), errors[0])


def panel_from_log(log, stage_units, nonce=0):
    """{stage: units} -> matrix of picks (-1 missing) for the listed units across all stages."""
    units = list(stage_units); ix = {u: i for i, u in enumerate(units)}
    P = np.full((len(units), 12), -1, int)
    for (st, u, c, n), p in log.done.items():
        if n == nonce and u in ix:
            P[ix[u], c] = p
    return P


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def freeze_after_c1(Ptrain, ytrain_anchor, b, seed, out):
    rng = np.random.default_rng(seed)
    fz = jb.freeze(Ptrain[:len(ytrain_anchor)], ytrain_anchor, Ptrain, b, rng)
    rec = dict(frozen=fz, sha256=sha(fz)); pathlib.Path(out).write_text(json.dumps(rec, indent=1)); return rec


def load_frozen(path):
    rec = json.loads(pathlib.Path(path).read_text())
    if sha(rec["frozen"]) != rec["sha256"]:
        raise RuntimeError("frozen policy file does not match its recorded hash")
    return rec["frozen"]
