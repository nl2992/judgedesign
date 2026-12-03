"""JB-v3 judge adapters. Nothing here runs at import time and nothing makes a call unless JD_ALLOW_LIVE=1 is set and the caller
passes a live chat function. The runner's log is the call cache; the repeat nonce is part of the request, never a hidden cache key.
Chat function signature: chat(messages: list[{role, content}], nonce: int) -> str (raises on transport error).
Judges: 0 = gpt-6-luna via `codex exec` (effort low, Codex quota), 1 = deepseek-flash (DEEPSEEK_API_KEY from env), 2 = local Qwen2.5-3B-Instruct (replaced Phi-4-mini, amendment 2026-12-03)."""
import http.client, json, os, pathlib, subprocess, tempfile, threading, urllib.error, urllib.request
from judgedesign.runner_jb import TransportError
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
RUBRICS = {0: ROOT / "prompts" / "R1_v1.txt", 1: ROOT / "prompts" / "R2_v1.txt"}   # r in 0..1
PREAMBLE = ("You are being used as a plain chat-completion API inside an evaluation harness. Do not run commands, do not read or write files, "
            "and do not use tools. Reply with only the assistant message.\n\n")


def load_units(paths, seed=0):
    """Units = exact question text (trimmed); primary pair = lexicographically smallest pair_id; seeded unit order and orientation.
    Returns (units list of dicts in frozen order, labels array y: 0 = response A is correct, 1 = B)."""
    best = {}
    for p in paths:
        for line in open(p, encoding="utf-8"):
            r = json.loads(line)
            if r["label"] not in ("A>B", "B>A"):
                continue                                                    # not a binary label
            if not r["response_A"].strip() or not r["response_B"].strip() or r["response_A"].strip() == r["response_B"].strip():
                continue                                                    # empty or identical responses: unusable pair (1 of 620)
            q = r["question"].strip()
            if q not in best or r["pair_id"] < best[q]["pair_id"]:
                best[q] = r
    qs = sorted(best)
    order = np.random.default_rng(seed).permutation(len(qs))
    flip = np.random.default_rng(seed + 1).integers(0, 2, len(qs))            # per-pair orientation re-randomisation
    units, y = [], []
    for i in order:
        r = best[qs[i]]; correct_first = r["label"].startswith("A")
        y.append(0 if correct_first else 1)
        a, b = (r["response_A"], r["response_B"]) if not flip[i] else (r["response_B"], r["response_A"])
        # "order 0" shows the dataset pair as stored if flip == 0, else swapped; dataset-label bookkeeping is in `swap0`
        units.append(dict(pair_id=r["pair_id"], source=r["source"], question=r["question"], resp0=r["response_A"], resp1=r["response_B"], swap0=int(flip[i])))
    return units, np.array(y)


def build_messages(unit, rubric, order):
    """order 0 = the unit's seeded orientation, order 1 = its swap. Returns (messages, shown_swapped) where shown_swapped says whether
    the response shown as 'A' is the dataset's B response."""
    swapped = unit["swap0"] ^ order
    a, b = (unit["resp1"], unit["resp0"]) if swapped else (unit["resp0"], unit["resp1"])
    text = RUBRICS[rubric].read_text(encoding="utf-8").format(question=unit["question"], a=a, b=b)
    return [{"role": "user", "content": text}], bool(swapped)


def parse_pick(reply):
    """Exactly 'A' or 'B' after trimming (surrounding whitespace only); anything else is invalid."""
    t = (reply or "").strip()
    return t if t in ("A", "B") else None


class PanelBackend:
    """Runner backend: call(be, unit_idx, cell, nonce) -> 0 | 1 (dataset label) | None (invalid). Never returns labels' truth."""
    def __init__(self, units, chats):
        self.units, self.chats = units, chats
        self.stats = {}
        self._tl, self._lock = threading.local(), threading.Lock()

    @property
    def last_reply(self):
        return getattr(self._tl, "reply", None)

    @property
    def last_meta(self):
        return getattr(self._tl, "meta", None)

    def call(self, be, unit_idx, cell, nonce):
        k, o = cell // 2, cell % 2
        r, j = k // 3, k % 3
        assert j == be, "cell/backend mismatch"
        msgs, swapped = build_messages(self.units[unit_idx], r, o)
        chat = self.chats[j]
        reply = chat(msgs, nonce)
        tl = getattr(chat, "tl", None)
        self._tl.meta = getattr(tl, "meta", None)
        self._tl.reply = (reply or "")[:200]
        pick = parse_pick(reply)
        with self._lock:
            s = self.stats.setdefault(be, [0, 0]); s[0] += 1; s[1] += pick is None
        if pick is None:
            return None
        shown_b = pick == "B"
        return int(shown_b ^ swapped)       # shown 'A' -> dataset 0 unless swapped


def _need_live():
    if os.environ.get("JD_ALLOW_LIVE") != "1":
        raise RuntimeError("live LLM calls are disabled: set JD_ALLOW_LIVE=1 only after the run is approved (docs/llm_budget.md)")


def codex_chat(model="gpt-6-luna", effort="low", codex_bin=None, timeout_s=600):
    bin_ = codex_bin or os.environ.get("CODEX_BIN") or "codex"
    def chat(messages, nonce):
        _need_live()
        prompt = PREAMBLE + "\n".join(m["content"] for m in messages) + f"\n\n(request {nonce})"   # nonce keeps repeat draws distinct
        with tempfile.TemporaryDirectory(prefix="jd_codex_") as tmp:
            out = pathlib.Path(tmp) / "last.txt"
            cmd = [bin_, "exec", "-m", model, "-c", f"model_reasoning_effort={effort}", "--sandbox", "read-only", "--skip-git-repo-check",
                   "--ephemeral", "--ignore-user-config", "-C", tmp, "-o", str(out), "-"]
            try:
                p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s)
            except subprocess.TimeoutExpired:
                raise TransportError("codex timeout") from None
            log = (p.stdout or "") + (p.stderr or "")
            if "usage limit" in log.lower():
                raise RuntimeError("Codex usage limit reached: stop and re-plan")
            return out.read_text(encoding="utf-8").strip() if out.exists() else ""
    return chat


def deepseek_chat(model="deepseek-flash", max_tokens=16000, timeout_s=900):
    tl = threading.local()
    def chat(messages, nonce):
        _need_live()
        tl.meta = None
        key = os.environ.get("DEEPSEEK_API_KEY", "")
        if not key:
            raise RuntimeError("DEEPSEEK_API_KEY is not set in the environment")
        body = json.dumps({"model": model, "messages": messages, "max_tokens": max_tokens}).encode()
        req = urllib.request.Request("https://api.deepseek.com/chat/completions", data=body, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as r:
                d = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                raise TransportError(f"DeepSeek HTTP {e.code}") from None      # never echo headers or the key
            raise RuntimeError(f"DeepSeek HTTP {e.code}") from None
        except (OSError, http.client.HTTPException, json.JSONDecodeError) as e:
            raise TransportError(type(e).__name__) from None
        ch = d["choices"][0]
        tl.meta = dict(finish=ch.get("finish_reason"), ctok=(d.get("usage") or {}).get("completion_tokens"))
        return (ch["message"]["content"] or "").strip()
    chat.tl = tl
    return chat


def local_chat(model_id="Qwen/Qwen2.5-3B-Instruct", max_new_tokens=4, logit_read=True):
    state = {}
    def chat(messages, nonce):
        _need_live()
        if "m" not in state:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
            state["tok"] = AutoTokenizer.from_pretrained(model_id)
            state["m"] = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.bfloat16, device_map="auto")
        tok, m = state["tok"], state["m"]
        import torch
        ids = tok.apply_chat_template(messages, add_generation_prompt=True, return_tensors="pt")
        if not torch.is_tensor(ids):                 # newer transformers may return a BatchEncoding
            ids = ids["input_ids"]
        ids = ids.to(m.device)
        if logit_read:
            # J3 sampling mode (protocol 14.8): one forward pass, greedy choice between the 'A' and 'B' first tokens.
            if "ab" not in state:
                state["ab"] = [tok.encode(t, add_special_tokens=False)[0] for t in ("A", "B")]
            with torch.no_grad():
                lg = m(ids).logits[0, -1]
            a, b = (float(lg[i]) for i in state["ab"])
            return "A" if a >= b else "B"
        out = m.generate(ids, max_new_tokens=max_new_tokens, do_sample=nonce > 0, temperature=0.7 if nonce > 0 else None)
        return tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()
    return chat
