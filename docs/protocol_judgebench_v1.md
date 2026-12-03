**SUPERSEDED by docs/protocol_judgebench_v2.md (2026-12-02) after the REWORK review. Kept for history; do not run.**

# Protocol JB-v1: objective-correctness judge panel with own calls (DRAFT, not frozen)

**Status: DRAFT 2026-12-02.** Nothing below has been run. Freezing means: Nige approves the open decisions in section 11, the file is hashed (sha256 prefix recorded in docs/decision_log.md), and only then does any LLM call happen. After freezing, changes go in as dated amendments that are made before any Stage C analysis.

**Purpose.** DIAL-v1 (docs/protocol_dial_v1.md) did not support C5. It could not test repeats or rubric variants, and its labels were human majorities with 30% ties. JB-v1 repeats the same two pre-declared tests on a panel where (a) the label is objective correctness, (b) repeats and rubric variants come from our own calls, and (c) shared judge error can be measured directly. It uses the DIAL-v1 policy set and thresholds unchanged, so a second null is a clean second null rather than a moving target.

Calibration note: a pass here would make C5 conditionally alive only. A fail on this panel is still one dataset and one panel, so it supports "not shown", not "refuted".

## 1. Data
- **JudgeBench** (HF `ScalerLab/JudgeBench`): response pairs with an objective correctness label (knowledge, reasoning, math, coding), built from GPT-4o and Claude-3.5-Sonnet responses. Licence, field names, pair counts and the grouping key are **to be verified at download** (docs/data_readiness.md says only that the metadata endpoint is reachable). Pin the dataset revision and file hashes in `artifacts/manifests/`.
- **Label.** Which of the two responses is correct, from the benchmark's own ground-truth check. This is objective correctness, not preference, and the write-up must say so.
- **Sample.** N = 300 pairs, stratified by category and source model, drawn once with a fixed seed. If the benchmark has fewer than 300 usable pairs, N becomes all of them and section 7 is recomputed before Stage C.
- **Contamination.** JudgeBench was published in late 2024, so any judge may have seen it. Report this as a limit. No per-judge contamination test is planned.

## 2. Unit and splits
- Independent unit = **question/prompt** (group key to be confirmed; if each pair has a unique question, the unit is the pair, and this is stated).
- Stage B pairs (30, section 6) are **development-only** and never enter the Stage C test halves.
- Stage C: 270 pairs. 100 random 50/50 dev/test splits by unit, seeds 0..99. Anchors = 60 labelled pairs sampled from the dev half (primary); sensitivities at 30 and 100. Label-free policies get no labels. Nothing is tuned on test.

## 3. Cell space (interventions)
A cell = (judge j, rubric r, order o, repeat k). Per pair: 3 judges x 2 rubrics x 2 orders x 2 repeats = **24 calls**.
- **Judges** (backend list is open decision D1): J1 `gpt-6-luna`, effort low, via Codex quota; J2 `deepseek-flash`, only after Nige confirms the key and sets it as an env var, `max_tokens >= 1500`; J3 local Phi-4-mini-instruct (cached, 4060 8 GB). `gpt-6.1-sol` and any expensive model are excluded.
- **Rubrics** (frozen text stored in `prompts/` with a version id): R1 = JudgeBench-style plain prompt, "which response is correct, answer A or B". R2 = correctness-only rubric that states: ignore style, length and order, check the final answer first, then answer A or B.
- **Orders**: A first, B first.
- **Repeats**: two independent draws per cell at the backend's default stochastic decoding (local and DeepSeek: temperature 0.7; luna: backend default, recorded in the manifest). If a backend returns identical output in >= 98% of repeat pairs, its repeat channel is marked inactive and reported. This is a finding, not an error.
- **Output**: a single verdict token A or B, no tie class. A cell vote is 1 for the correct response, 0 otherwise, after mapping the displayed order back.
- **Parse rule.** Empty or unparsable output fails loudly: log it, retry once (the retry counts toward the cap), then record the cell as missing. A missing cell contributes no vote but still counts as a spent call. Stop a stage if the empty rate exceeds 3%.

## 4. Policies (the DIAL-v1 set, mapped to the new cell space)
Budget b = average calls per pair; primary b = 4, also b = 2 and 8. Vote = majority over returned cells; an exact tie is scored 0.5 credit (no tie class exists).
- **P0** best single (judge, rubric) by anchor accuracy, original order, 1 call.
- **P1** that cell in both orders, 2 calls.
- **P2** label-free cyclic panel: pair i uses b cells taken round-robin from the 12 (judge, rubric, order) cells with offset i, balanced over judge and order (CyclicJudge-style). Repeat slots unused.
- **P3** anchor-selected static design: greedy forward selection of b cells over all 24 cells maximising ensemble accuracy on the anchors.
- **P4** label-free design: rank (judge, rubric) combinations by order-consistency on unlabelled dev pairs; take the top b/2 in both orders. This is the variance/consistency stand-in for Messing-style selection, as in DIAL-v1.
- **P5** anchor-trained stacker: L2 logistic regression (C = 1) on one-hot votes of P3's b cells, trained on the anchors.
- **P6** per-item sequential over P3's greedy order: start with 2 cells, keep adding while the vote margin is below m, cap 2b; m is the largest value whose mean calls on the anchors is <= b. P6 is compared with static designs at ceil(mean calls).
- **Ablations (secondary, no decision weight, declared now):** P6r = P6 restricted to repeats of the best single cell (item-adaptive only, no intervention choice); P3-class = P3 restricted to one intervention class at a time (judge only, rubric only, order only, repeat only).
The code in `src/judgedesign/methods/policies.py` hard-codes two orders per judge. It must be generalised and its unit tests extended before Stage C (section 9).

## 5. Endpoints and decision rules
- **Primary endpoint.** Accuracy against the objective label on all test pairs. Aggregate per unit over the splits in which it was in the test half, then **cluster bootstrap over units** (10,000 resamples) for paired 95% CIs. Holm correction over the two tests.
- **Test (i), b = 4.** best of {P3, P5} minus best of {P2, P4} >= **2.0 pp** with lower 95% CI bound >= 0. True means anchors earn their cost.
- **Test (ii), b = 4.** P6 minus best of {P3, P5} >= **2.0 pp** with lower CI bound >= 0 at no more than +0.25 mean calls. If |difference| < 1.0 pp with both CI bounds inside +/-1.0 pp, report equivalence. Otherwise inconclusive.
- **Mapping (from the independent review and DIAL-v1):** (i) true and (ii) false: the diagnostic paper path. Both false: stop the method claim and do not run more panels. Both true: C5 is conditionally alive and needs confirmation on a second dataset and a second panel.
- **Diagnostic D1 (C6, shared error), pre-declared here.** Among pairs where >= 90% of returned cells agree, the share where the consensus is wrong (DIAL-v1 gave 0.9% against human labels). The diagnostic path needs the lower 95% bound of this share >= 5% **and** P2 gaining <= 1.0 pp when b goes from 4 to 8. Thresholds are mine and are open decision D4.
- **Secondary, no decision weight:** accuracy by category; per-judge two-order accuracy; position-bias size per judge; repeat agreement per judge; cost-weighted budget with human-to-LLM cost ratios 1, 10, 100.

## 6. Stages, call caps and ledger
All calls are append-only and resumable under `artifacts/runs/<run_id>/` with a manifest (backend, model revision, prompt version, decoding, seed). Every stage has a hard `--max-calls`. If a stage hits its cap: log it, re-plan with a written revision, and **do not analyse partial results**. Skip a later stage if an earlier result already answers its question. Record spent calls from each run's `summary.json` in `docs/llm_budget.md`.

| Stage | What | Pairs x cells | Planned | Hard cap |
|---|---|---|---|---|
| A smoke | parse check, empties, latency, repeat channel per backend | 5 x 24 | 120 | 150 |
| B validity gate | judge sanity and variance estimate (dev-only) | 25 x 24 | 600 | 700 |
| C main | full panel for the test | 270 x 24 | 6,480 | 6,800 |
| **Total** | | 300 pairs | **7,200** | **7,650** |

Per backend, planned calls are one third of each stage (about 2,400 for luna, DeepSeek and Phi-4-mini). Local throughput must be measured in Stage A before Stage B starts.

**Stage A gate:** every backend returns parsable verdicts for >= 97% of calls; the empty rate is reported per backend; the repeat channel status is recorded.

**Stage B gate (gross-failure check only; 30 pairs gives about +/-9 pp, so it cannot rank judges):**
1. At least two of the three judges have two-order accuracy >= 55% on the 30 dev pairs. Phi-4-mini is expected to be weak; if it is at or below 52% it is replaced before Stage C by a judge named in an amendment, and Stage B for the new judge is re-run within the cap.
2. Judges are not all equal in their errors: report the share of pairs where all judges are wrong. If all judges are at chance, JudgeBench is too hard for this panel and the protocol stops.
3. Estimate sigma_d, the SD of per-pair paired accuracy differences between two plausible policies. It feeds section 7.

## 7. Power (stated before running)
With about 135 test pairs per split but only 270 independent pairs, the paired SE of a policy difference is about sigma_d / sqrt(270). For sigma_d = 0.30 that is 1.8 pp, so an observed difference of about 3 pp is needed for the lower bound to clear 0, and the minimum effect detectable with 80% power is about 4.5 pp. A 2.0 pp true effect will usually come out inconclusive. This is a limit of the design, not of the policies. The 100 splits do not add independent information. Recompute with the Stage B sigma_d before Stage C; if the minimum detectable effect exceeds 5 pp, apply the fallback in D2.

## 8. Comparators and fairness
Same cells, same budget, same anchors for every anchor-using policy; label-free policies get none. The strongest baseline is the anchor-trained stacker (P5), per the review. Equal calls are the primary budget; the cost-weighted sensitivity covers unequal costs. A policy only counts as a win if it also beats P2 and P4 at equal calls.

## 9. Implementation requirements (not started)
- Runner enforces `--max-calls` per stage and per backend, raises on empty output, logs empties, never defaults silently, and verifies that every flag reaches the code that uses it (diff outputs between modes that should differ).
- Smoke 20 calls before any large run.
- Generalise `policies.py` to the 24-cell space; tests for vote mapping under order reversal, tie credit, cap accounting, and P6 threshold direction (largest m).
- Analysis script reads only the frozen splits and writes numbers with run IDs.

## 10. Limits to state in any write-up
One benchmark and one panel; objective correctness only for questions with checkable answers; three judges, one of them small and local; possible contamination; repeat channel may be inactive for some backends; 30-pair Stage B gate is coarse; N = 270 limits power (section 7); thresholds D1 are the author's.

## 11. Open decisions for Nige (answers go into the freeze)
- **D1 Judges and quota.** Is luna + deepseek-flash + Phi-4-mini the right panel? DeepSeek needs your confirmation of which key and an env var; Codex quota use is about 2,400 luna calls.
- **D2 Power.** Accept N = 270 and the 4.5 pp minimum detectable effect, or choose a larger design (all 620 JudgeBench pairs at 12 cells = about 7,400 calls, no repeat channel) or a hybrid (12 cells on all pairs, repeats on a 150-pair subset)?
- **D3 Total cap.** Is 7,650 calls acceptable, or lean to N = 200 (about 5,100 calls)?
- **D4 Diagnostic thresholds.** Keep 5% confident-consensus error and the <= 1.0 pp doubling gain, or change them before the freeze?
- **D5 Reviewer.** Run the independent reviewer (at "high" only) on this draft before freezing?
