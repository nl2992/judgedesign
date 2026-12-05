# LLM call ledger (JudgeDesign)
Rules: hard `--max-calls` per stage; Codex quota, `gpt-6-luna` effort low; no expensive models; DeepSeek only after Nige confirms the key (env var). If a cap is hit, log it and re-plan; do not analyse partial results. Record spent calls from each run's `summary.json`.

| Stage | Protocol | Planned | Hard cap | Spent | Status |
|---|---|---|---|---|---|
| A smoke | JB-v2 | 60 | 80 | 0 | not started (protocol is a draft) |
| B technical gate | JB-v2 | 300 | 360 | 0 | not started |
| C main | JB-v2 | 5,964 | 6,300 | 0 | not started |
| D repeat stratum | JB-v2 | 1,440 | 1,500 | 0 | not started |
| **Total** | | **7,764** | **8,240** | 0 | JB-v2 caps are proposals until Nige approves D1/D3 |

Review calls (not judge runs): 1 Codex call, gpt-6.1-terra medium, 2026-12-02 (JB-v1 draft review).

## Smoke test 2026-12-03 (JB-v3 Stage A, approved by Nige: D1 and the 20-call smoke)
Live calls spent: **14 of the 20 allocated** (artifacts/runs/smoke_20261203/summary.json): judge 0 `gpt-6-luna` low, 6 calls on Codex quota, 0 invalid; judge 2 local `Phi-4-mini-instruct`, 8 attempts, 7 cells, 1 cell invalid on both tries (missing). Judge 1 `deepseek-flash` was **not** called: the key has not been confirmed (rule: do not use the key already in the environment until Nige says which). No stage A/B/C/D calls yet; the Stage A cap of 80 is untouched apart from these 14 smoke calls if they are counted toward it (decision: count them, so 66 remain).
Technical finding: Phi-4-mini in bf16 does not fit the 8 GB GPU with long JudgeBench prompts (about 7.9 of 8.2 GB used, layers offloaded to CPU); the 14-call run took about 29 minutes including two model loads, so roughly 2,588 Phi calls are infeasible as configured. Options: 4-bit or 8-bit load, truncation (not allowed: changes the prompt), or the pre-named replacement `Qwen2.5-3B-Instruct` (needs a dated amendment).

## Amendment 2026-12-03: J3 replaced (Phi-4-mini -> Qwen2.5-3B-Instruct), approved by Nige
Reason: technical (throughput; section 6 allows the pre-named replacement). Local calls, no quota: Qwen smoke 5 calls (artifacts/runs/smoke_qwen_20261203, 5/5 valid replies, picks not analysed) plus 5 unlogged timing calls (4 distinct units, 1 repeated shape check; replies not used). Total live calls so far: luna 6, Phi 8, Qwen 10; DeepSeek 0. Memory: Qwen fits the 8 GB GPU (6.5 GB). Latency under contention (another session's LinguaRisk logits jobs were using the GPU at about 54%): 20 to 104 s per call, load about 45 s; at 20 s per call 2,588 calls would take about 14 hours and at 60 s about 43 hours, so throughput is **still unresolved**: re-time with the GPU idle, or reduce to a shorter generation path (single-token logit read of A vs B instead of `generate`, which also gives a deterministic pick and is cheaper).

## Amendment 2026-12-03 (2): J3 logit read
J3 switched to a single-forward-pass A/B logit read (protocol 14.9). No live calls made for this change. Remaining smoke allocation: 6 local calls, to be spent on a timing run when the GPU is idle.

## Smoke 2026-12-03: Qwen logit read (idle GPU)
5 local calls (smoke_qwen_logit_20261203), 5/5 valid, 29 s total including ~9 s model load, so about 4 s per call or less. Ledger: Qwen 15 local calls total (10 earlier + 5), luna 6, Phi 8, DeepSeek 0. 1 smoke call remains of the 6. All 5 reads chose the letter B; with 5 calls this is not informative, but a strong position bias in J3 is possible and the order-swap cells exist to absorb it. Check the B-rate in Stage A.

## DeepSeek smoke 2026-12-03 (3 calls; allocation raised 20 -> 22 by Nige)
Call 1 (runner, max_tokens 1500): empty content. Call 2 (diagnostic, raw structure only): finish_reason=length, content empty, reasoning_content 5,578 chars, all 1,500 completion tokens were reasoning. So deepseek-flash is a thinking model and 1500 tokens is too few. Call 3 (runner, max_tokens 6000): valid pick "B", 56 s. Adapter default is now max_tokens=6000, timeout 300 s (protocol section 2 said ">= 1500", still satisfied). Ledger: DeepSeek 3 calls total (the 2 approved plus the earlier 1). Throughput: about 56 s per call sequentially would be ~40 h for 2,747 calls, so Stage runs must call DeepSeek concurrently (about 8 to 16 workers) or the cap/design must be revisited. Not yet implemented.

## Decisions 2026-12-03
D3 full 527 units (cap 8,240; about 2,600 luna calls on Codex quota); D4 gate kept; D6 primary-only accepted. No calls made for this.

## Stage A, live run live_1 (2026-12-03)
60 requests (5 training units x 12 cells), 60 attempts, cap 80: luna 20, DeepSeek 20, Qwen 20 (logit read); 0 invalid, 0 errors, 0 retries. Shown-letter picks: luna A 14 / B 6, DeepSeek 10 / 10, Qwen 10 / 10 (Qwen's earlier all-B smoke was chance). Wall time 141 s with DeepSeek at 12 workers (no 429s). Remaining caps: stage A 20, backends 2,727 / 2,727 / 2,726. Plan hash 93807431f714; manifest written (code frozen from here). No accuracy computed.

## Stage B, live run live_1 (2026-12-03)
300 requests (25 training units), 318 attempts, cap 360: luna 103, DeepSeek 115, Qwen 100; 790 s. Invalid first-try: luna 2.9%, **DeepSeek 20.9%** (empty content, 23 empty replies; 9 of 100 cells ended with no pick after the retry), Qwen 0%. Shown-letter picks: Qwen B 74 / A 26 (strong B lean; order-swap cells counteract it), luna A 54 / B 46, DeepSeek A 47 / B 44. Cumulative: A+B 378 attempts; backend totals luna 143, DeepSeek 155, Qwen 140. No accuracy computed. Projection: DeepSeek at ~21% invalid needs ~1.2 attempts per request; its planned 2,588 requests would need about 3,100 attempts against a backend cap of 2,747, so the cap would stop the run in C2 unless the invalid rate falls.

## Technical amendment 2026-12-03: DeepSeek max_tokens 16,000 (protocol 14.14)
2 diagnostic DeepSeek calls (outside the stage logs): unit 2 cell 2 at 6,000 tokens answered "A" (3,000 reasoning tokens); unit 354 cell 2 at 16,000 answered "A" (10,085 reasoning tokens). Ledger: DeepSeek calls outside stages now 5 (1 + 2 + 2 earlier diagnostics/smoke ... see smoke section) plus 155 in stages A and B. The two diagnostics do not count toward stage or backend caps (not in calls.jsonl); they count toward the smoke allocation (22 -> 24 requested; approved by Nige 'diagnose and fix'). Cost: 16,000 tokens per call is the ceiling, mean about 3,000 to 10,000.

## Stage C1 partial run 1 (2026-12-03, live_1, after the DeepSeek amendment)
Stopped by a DeepSeek transport error (ConnectionResetError while reading a response body; 3 DeepSeek errors logged, counted as non-final attempts), not by a cap. The shell reported exit 0 only because the output was piped to `tail`; completion is judged from the printed status or `--stage status`. Attempts in C1 so far: 589 (luna 54, DeepSeek 255, Qwen 280). DeepSeek at max_tokens 16,000: 17 empty replies in 255 attempts (about 7%), versus 21% at 6,000; finish_reason is not logged, so length cutoffs are unconfirmed. Resumed with the same command, no code change. Note: a cell whose attempt errored gets two fresh tries on resume, so it can use 3 attempts; all are counted, so caps stay exact.

Transport-error amendment (protocol 14.15) written; applies from the next stage. At the last check C1 had 658 attempts (luna 201, DeepSeek 435, Qwen 400 cumulative across stages A to C1).

## Stage C1 complete, freeze, pre-C2 (2026-12-03)
C1 finished: 861 attempts (cap 900; luna 281, DeepSeek 300, Qwen 280). Cumulative attempts: luna 404, DeepSeek 435, Qwen 400 (1,239). Policies frozen (48716f566b68). Backend caps reallocated to luna 2,640, DeepSeek 3,010, Qwen 2,590 (sum 8,240; protocol 14.16). Projected totals at observed overheads: luna about 2,605, DeepSeek about 2,780, Qwen 2,588; C2 about 5,250 of 5,400; D about 1,480 of 1,560.

## C2 partial run 1 stopped (2026-12-03): DeepSeek HTTP 402
DeepSeek returned HTTP 402 (payment/balance problem on the account; not fixable by the runner). 10 DeepSeek attempts ended as ERROR (counted), 21 transport errors were retried. C2 attempts at the stop: luna 167, DeepSeek 617 (562 final requests done), Qwen 6; backend totals luna 571, DeepSeek 1,052, Qwen 406. Qwen loaded partly on CPU because another session's jobs held about 7.9 GB of the GPU (slow). Continuing luna alone with `--skip 1 2` (code flag added, amended in manifest) until DeepSeek balance and GPU are available.

## PAUSED 2026-12-03 (Nige: pivot for now; DeepSeek needs continued completion)
JudgeDesign live_1 is paused at C2 (about 1,150 DeepSeek requests, about 1,700 Qwen and the rest of luna outstanding; freeze done, hash 48716f566b68). To resume: top up DeepSeek balance (HTTP 402), free the GPU for Qwen (needs about 6.5 GB), then run `scripts/run_jb.py --live --out artifacts/runs/live_1 --stage C2 --amend "<reason if code changed>"`, then D, `analyse`, `scripts/analyse_secondary.py`. DeepSeek caps left: 3,010 - 1,052 = 1,958 attempts; C2 needs about 1,230 and D about 510. luna and Qwen caps are sufficient. luna alone may still be finishing in the background (`--skip 1 2`).

## 2026-12-03 afternoon: luna alone finished its share; session switched to KPES
luna C2 (`--skip 1 2`) completed: luna backend total 2,130 attempts. DeepSeek (402) and Qwen (GPU) C2 requests still outstanding; resume per the PAUSED note above.

## 2026-12-04: resume attempt
DeepSeek C2 retried (--skip 0 2, JD_ALLOW_LIVE=1): HTTP 402 again, run stopped at once (balance not topped up). GPU also busy (7.8 of 8.2 GB used by other processes), so Qwen not attempted. Nothing else changed. Backend attempt totals now per calls.jsonl.

## 2026-12-04: Qwen C2 finished
GPU freed; `--stage C2 --skip 0 1` completed Qwen: 1,708 of 1,708 C2 requests final (process exit 139 segfault at teardown, after all calls were logged). luna C2 complete (1,708). DeepSeek C2: 562 of 1,708 done; account balance still -0.07 USD (unavailable), so remaining 1,146 requests wait for a top-up. Stage D and analyse not started.
