# JudgeDesign (Paper 10): plan
## Gates
1. Phase 0: summarise mandatory papers; fill comparison_matrix.csv; independent novelty review.
2. Data: download and validate; hash-pin; freeze splits by independent unit.
3. Phase 1: hardware/throughput benchmark; pilot (30-pair factorial panel first (latency + evaluator validation), then 150 pairs x 3 rubrics x 2 orders x 3 judges x 2 reps = 5,400 calls, short verdict outputs, local small models (cached: Phi-4-mini, Qwen3-1.7B, Qwen2.5-3B).).
4. Go/no-go per docs/decision_log.md.

## Done so far
JudgeDesign synthetic panel smoke (CPU). Tests: tests/unit/test_alloc.py (5 tests incl. reversal-cancels-position-bias, shared-bias cap, budget accounting).

## Next
Paper summaries -> data download/validation -> baseline reproduction -> pilot.

## Update 2026-12-02 (Phase 0)
Papers summarised: second-order (main text), Messing (key sections), Saha, CyclicJudge, Design Choices, JudgeSense (abstracts). Novelty narrowed to C5/C6 (NOVELTY_DOSSIER.md). **Do not launch the 5,400-call pilot yet.** Next: independent review of the dossier -> read supplements -> implement B-Messing, B-Cyclic and a label-aware bias term -> 30-pair latency/validity panel (<=~1,100 calls with a ledger entry) -> go/no-go.

## Update after independent review
Status: pivot-to-diagnostic pending the real-panel check in review-stage/AUTO_REVIEW.md. The 5,400-call pilot stays blocked. Next actions in docs/decision_log.md (1)-(5).

## Final status 2026-12-02
JudgeDesign: the first pre-declared test (DIAL, judge/order only) did not support C5. Paused, not dropped. Next: a JudgeBench-style objective-correctness panel with own calls including repeats and rubric variants (hard max-calls and ledger entry first), using the same frozen policy set and decision thresholds.
