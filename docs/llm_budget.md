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
