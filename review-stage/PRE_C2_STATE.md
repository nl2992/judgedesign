# JudgeDesign JB-v3.1 live run: state before Stage C2 (2026-12-03)

Protocol: docs/protocol_judgebench_v3.md (sections 5 and 14.x). Run dir: artifacts/runs/live_1 (plan.json, manifest.json, calls.jsonl, frozen.json).
Design: 12 cells = 3 judges x 2 rubrics x 2 orders; cell c = 2k+o, k = 3r+j; judges j=0 luna (cells 0,1,6,7), j=1 deepseek-flash (2,3,8,9), j=2 Qwen2.5-3B logit read (4,5,10,11).
Primary hypothesis (single): A* (P3 or P5 chosen by inner CV on 60 training anchors) beats BOTH label-free P2 (cyclic combos) and P4 (most order-consistent combos) at equal requested cells (b = 4) by >= 3 pp, one-sided 2.5%, stratified bootstrap over 427 test units. Futile if the 97.5% upper bound < 3 pp for either.

## Done
Stages A, B, C1 complete (100 training units x 12 cells, 1,239 attempts). No test unit has been called. No test label has been read.
Policies frozen on the 60 training anchors + 100 unlabelled training units, hash 48716f566b68: b=4; best single combination k=4; A* type = P3; P3 ranking [3,8,4,2,10,9,0,7]; P4 cells [2,3,8,9]; P6 m=2 (feasible).

## Technical findings so far (label-free unless stated)
- Invalid first-try: luna ~1%, Qwen 0%, DeepSeek 21% at max_tokens 6000 (stage B), ~7% at 16000 (C1, incl. 3 transport errors). Final no-picks on training units: DeepSeek 14 of 380 (3.7%), luna 0, Qwen 0.
- Missing share per cell on training units: 4% on DeepSeek cells 2,3 and 3% on cells 8,9; 0 elsewhere.
- Pick-B share in dataset-label space is 0.45 to 0.50 for every cell (Qwen's shown-letter B lean of 74% is offset by the order swap).
- Training-anchor accuracy (60 labelled anchors; training use is allowed) per cell 0..11: .72 .70 .98 1.00 .48 .68 .72 .77 .98 .98 .40 .68. DeepSeek cells (2,3,8,9) are about 98%; luna 70 to 77%; Qwen 40 to 68%.
- Consequence to evaluate: P4 (consistency) selected exactly the four DeepSeek cells, and P3 ranks DeepSeek cells first but its top-4 includes one Qwen cell (cell 4). A single strong judge dominates, so A* may not beat P4; a futile outcome for the primary hypothesis is plausible.

## Budget (docs/llm_budget.md)
Attempts so far: luna 404, DeepSeek 435, Qwen 400 (1,239 total; stages A 60, B 318, C1 861).
Planned: C2 = 427 units x 12 = 5,124 requests (stage cap 5,400); D = 120 units x 12 = 1,440 requests (cap 1,560).
Observed DeepSeek overhead ~1.07 attempts/request => DeepSeek total about 2,780 against its old backend cap of 2,747. Proposed: reallocate backend caps keeping the total 8,240: luna 2,640, DeepSeek 3,010, Qwen 2,590 (was 2,747/2,747/2,746). Caps are re-checked per attempt, transport errors count.

## Questions for the reviewer
1. Any blinding or validity problem in proceeding to C2 now (frozen hash, manifest amendments for max_tokens 16000, transport handling, backend cap reallocation)?
2. Is reallocating per-backend caps (same total) an acceptable technical amendment, or should D simply be allowed to stop at the DeepSeek cap?
3. Given the DeepSeek dominance seen on training anchors, what should be pre-specified now (before test data) as secondary descriptive analyses so the result is informative whatever the primary outcome is? Do not suggest changing the primary hypothesis or the frozen policies.
Be fair: give the design the benefit of the doubt where the evidence is thin; flag only what would invalidate or mislead.
