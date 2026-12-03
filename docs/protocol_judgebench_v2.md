**SUPERSEDED by docs/protocol_judgebench_v3.md (2026-12-02) after the second review (REWORK). Kept for history; do not run.**

# Protocol JB-v2: objective-correctness judge panel with own calls (DRAFT, not frozen)

**Status: DRAFT 2026-12-02, supersedes docs/protocol_judgebench_v1.md** after the independent review in review-stage/JB_V1_REVIEW_terra_medium.md (verdict REWORK). Nothing here has been run on an LLM. Freezing means: Nige answers the open decisions in section 12, the file is hashed (sha256 prefix in docs/decision_log.md), and only then does any LLM call happen. After freezing, changes are dated amendments made before any Stage C analysis.

**Purpose.** DIAL-v1 could not test repeats or rubric variants and used human-majority labels with 30% ties. JB-v2 asks the same two questions on a panel with objective labels and our own calls. It reuses the DIAL-v1 policy family, not its exact test: the population, label type, cell space and inference changed, so a JB result is a new test, not a replication. It is a screening test: it can detect large effects (roughly 4 to 6 pp) and can rule out large effects, but it cannot resolve effects near 2 pp (section 7).

## 1. Data (verified 2026-12-02)
- JudgeBench, HF `ScalerLab/JudgeBench`, revision `57dd5e0b9817d07f05ec8f45a91b2ce1e310e308`, licence MIT, not gated. Files `data/gpt-*.jsonl` (350 pairs) and `data/claude-*.jsonl` (270 pairs), downloaded to `data/raw/judgebench/` (gitignored). sha256: gpt `d5106306b38d...`, claude `3b70504588e4...`, README `4574f6ad5bb5...`.
- **Label.** Field `label` is `A>B` or `B>A` in every row: exactly one response is objectively correct, no ties. Pairs by source: livebench-reasoning, livebench-math, livecodebench, and 14 MMLU-Pro subjects.
- **Eligibility.** 619 of 620 pairs (one Claude-split pair has identical responses A = B and is dropped).
- **Independent unit = question text.** `original_id` is null for all livebench and livecodebench rows, so it cannot be the key. 91 question texts appear in both splits and one repeats within the Claude split: 619 eligible pairs cover **527 unique questions** (435 with one pair, 92 with two). All analysis is at question level.
- **Primary sample: one pair per question** (the pair with the lexicographically smaller `pair_id`), so N = **527 units**. The other 92 pairs are held back, unused.
- **Position of the correct answer.** The correct response is A in 55% (gpt) and 53% (claude) of pairs. To keep a single-order policy from profiting from this, display orientation is **re-randomised per pair with a fixed seed**: "order 0" is that random orientation, "order 1" is its swap.
- **Length (descriptive).** The correct response is the longer one in only 46% (gpt) and 44% (claude) of pairs. Judges that favour length will score below chance. Report this per judge; it is a possible source of shared error.
- **Contamination.** JudgeBench is from late 2024, so any judge may have seen it. State as a limit; no test is planned.
- Median prompt size is about 5,200 characters (gpt) and 3,000 (claude); maximum about 9,000.

## 2. Cell space
A cell = (judge j, rubric r, order o) = 3 x 2 x 2 = **12 cells per unit**. A second independent draw of all 12 cells exists only for the repeat stratum (section 6, Stage D).
- **Judges** (D1): J1 `gpt-6-luna`, effort low, Codex quota; J2 `deepseek-flash`, only after Nige confirms the key and sets it as an environment variable, `max_tokens >= 1500`; J3 local `Phi-4-mini-instruct` (cached; RTX 4060 8 GB). `gpt-6.1-sol` and other expensive models are excluded. Exact model identifiers, revisions and decoding are recorded in each run manifest before Stage A.
- **Rubrics** (frozen text in `prompts/` with version ids): R1 plain "which response is correct, answer A or B". R2 correctness-only: ignore style, length and order, check the final answer first, then answer A or B.
- **Output:** a single token A or B. Cell vote = 1 if it picks the correct response after mapping the displayed orientation back, else 0.
- **Invalid output** = empty or not exactly A/B after trimming. Fail loudly: log it, retry once (the retry counts toward the cap), then mark the cell missing. A missing cell returns no vote and still counts as a spent call. Denominator for invalid rates = calls requested per backend per stage.
- **Execution.** Randomise call order over all (unit, cell) requests with a fixed seed; independent request per call; the cache key must include a repeat nonce (the existing Codex shim caches by prompt hash and would silently return identical text for a repeat). Record any sampling parameter the backend lets us set; luna cannot set temperature through `codex exec`.

## 3. Policies (frozen definitions; budgets b in {4 primary; 2, 6, 8 secondary}; repeats are not used by any primary policy)
Cell vote aggregation: majority of returned votes; exact tie gets 0.5 credit; no returned votes gets 0.5 credit. Every deterministic tie-break picks the lowest cell index.
- **P0** best single (judge, rubric) by anchor accuracy, order 0, 1 call. **P1** same (judge, rubric), both orders, 2 calls.
- **P2** label-free cyclic: order the six (judge, rubric) combinations as [J1R1, J2R1, J3R1, J1R2, J2R2, J3R2]; unit i uses combinations i, i+1, ... (mod 6), b/2 of them, each in both orders. Balanced in judge, rubric and order across units by construction (verified in a unit test).
- **P3** anchor-selected static: greedy forward selection over the 12 cells maximising ensemble accuracy on the anchors; the full ranking of 12 is stored; the first b cells are used.
- **P4** label-free consistency: rank the six combinations by order-consistency (agreement of the two orders) on unlabelled training units; top b/2, both orders.
- **P5** anchor-trained stacker: L2 logistic regression (C = 1) on binary vote features of P3's first b cells, trained on the anchors; falls back to majority vote if the anchors are single-class.
- **A\*** (the anchor-selected comparator used in the tests) = whichever of P3 and P5 has the higher 5-fold cross-validated accuracy **on the anchors inside the training data**, never on test.
- **P6** sequential over P3's ranking: start with the first 2 cells, keep adding the next ranked cell while the margin (returned votes for the majority class minus the other) is below m, up to 2b cells; m = the largest integer in 1..2b whose mean calls on the anchors is <= b. Report the realised routing (share of units stopping at 2, 3, 4, ... cells).
- **Reference only, no decision weight:** a stacker over all 12 cells (cost 12); P6r (sequential over repeats of the best single cell, Stage D units only); P3 restricted to one intervention class at a time (judge only, rubric only, order only), with the available distinct cells stated.
Known degeneracy, stated up front: with binary votes and 0.5 tie credit, a two-cell ensemble's accuracy is the mean of its cells, so greedy selection has nothing to exploit at b = 2 (secondary only). Complementarity can appear from the third cell, so b = 4 is the primary budget.

## 4. Splits, anchors and inference (no test-based selection anywhere)
- **Cross-fitting.** 5 folds by unit, stratified by source, fixed seeds. For each fold, every policy is built from the other four folds only, then scored on the held-out fold. Every one of the 527 units is scored exactly once per repetition; repeat with 20 different fold assignments and average per unit. Repetitions reduce training noise only; the effective sample size is 527.
- **Anchors.** 60 labelled units sampled from the training folds in each fit (sensitivity: 30 and 100). Label-free policies receive none and use unlabelled training votes only.
- **Unit-level paired bootstrap** (10,000 resamples of the 527 units) for all differences; one-sided 97.5% bounds as stated below.
- **Comparators are fixed in advance, not chosen on test.** Test (i) compares A\* with P2 and with P4 separately; test (ii) compares P6 with A\*.

## 5. Decision rules (b = 4)
Smallest effect of interest delta = 4 pp (below that a policy is not worth its complexity). Multiplicity: Holm over tests (i) and (ii) at one-sided 2.5% for the smaller p-value and 5% for the other.
- **Superior:** point estimate >= 2.0 pp and the one-sided lower bound > 0 after Holm. Test (i) needs this against **both** P2 and P4 (intersection-union). Test (ii) additionally needs P6's realised mean test calls <= b + 0.25 and is compared with A\* at cost b.
- **Futile:** the one-sided upper bound of the difference < 4 pp. Test (i) is futile if futile against **either** P2 or P4.
- **Inconclusive:** neither.
- **Outcomes.** O1: (i) superior and (ii) superior: method alive; needs a second dataset and panel before any claim. O2: (i) superior, (ii) not superior: write the static anchor-design result as a diagnostic or empirical paper. O3: (i) futile and (ii) futile: stop the method claim (with DIAL-v1, two datasets agree); this does not rule out other panels. O4: anything else, including (i) not superior with (ii) superior: unresolved; report intervals; no stop; enlarging the sample needs a fresh decision and budget from Nige.
- **Diagnostic D1 (shared error, descriptive).** Among units with at least 9 of 12 cells returned and >= 90% of returned votes in agreement, the share where that consensus is wrong, with a unit-bootstrap interval and the eligible-unit count (DIAL-v1: 0.9% against human labels). The diagnostic path is worth writing only if the interval's lower bound is >= 5% and the eligible count is >= 100; otherwise it is reported as descriptive. It is an association, not evidence of a cause. The "gain from doubling the budget" is reported as an estimate with interval, with no gate.
- **Secondary, no decision weight:** per-category accuracy; per-judge two-order accuracy and position bias; length-correctness association; cost-weighted budget at human-to-LLM cost ratios 1, 10, 100; b = 2, 6, 8; anchors 30 and 100.

## 6. Stages, caps and ledger
Append-only, resumable logs under `artifacts/runs/<run_id>/` with a manifest (backend, revision, prompt version, decoding, seed). Each stage has a hard `--max-calls`, enforced per stage and per backend. If a cap is hit: log it, write a revision, and do not analyse partial results. Units from Stages A and B stay in the analysis, so no unit is ever excluded because of its outcome. Spent calls are recorded in docs/llm_budget.md from each run's summary.

| Stage | Units | Calls (planned) | Hard cap | Purpose |
|---|---|---|---|---|
| A | 5 (fixed list) | 60 (the first 20 are the smoke test) | 80 | parse rate, empties, latency, per-backend throughput |
| B | next 25 (fixed list) | 300 | 360 | technical gate (below) |
| C | remaining 497 | 5,964 | 6,300 | main panel |
| D | 120 units, stratified by source, seeded, drawn before any run | 1,440 | 1,500 | second independent draw of all 12 cells (repeat stratum, secondary) |
| **Total** | 527 (+120 repeats) | **7,764** | **8,240** | |

About one third of calls go to each backend (about 2,600 each). A leaner option is D3-lean: 400 units and a 100-unit repeat stratum, 6,000 planned, cap about 6,400.

**Stage A gate:** every backend returns a valid verdict on at least 97% of first-try calls; throughput is recorded; sampling configuration is recorded. **Stage B gate (technical only):** invalid rate after retry <= 3% for every backend; and the majority vote of all 12 cells is above 50% on the 30 units. If a gate fails, stop and ask Nige; no automatic substitution. A judge is replaced only for technical failure (backend unavailable, or invalid rate > 10% after one prompt fix), by a named replacement fixed in a dated amendment before use, and its earlier calls are re-run inside the cap. Weak accuracy is reported, never a reason for substitution.

## 7. Power (script scripts/power_jb.py, no LLM calls)
The paired SD of per-unit differences at b = 4, measured on DIAL-v1 data over 20 splits, is 0.27 (P6 vs P3), 0.33 to 0.36 (P3 vs P5 and P4) and 0.47 to 0.49 (P3 and P5 vs P2). JudgeBench is binary, so these are indicative. With one-sided 97.5% bounds, the point-estimate floor of 2 pp, and N units:

| N | SD | SE (pp) | true effect for 80% power | P(superior) at true 0 / 2 / 4 pp | P(futile) at true 0 / 2 pp |
|---|---|---|---|---|---|
| 527 | 0.27 | 1.18 | 3.3 pp | 0.02 / 0.40 / 0.93 | 0.93 / 0.40 |
| 527 | 0.36 | 1.57 | 4.4 pp | 0.02 / 0.25 / 0.72 | 0.72 / 0.25 |
| 527 | 0.49 | 2.13 | 6.0 pp | 0.02 / 0.15 / 0.47 | 0.47 / 0.15 |
| 270 | 0.36 | 2.19 | 6.2 pp | 0.02 / 0.15 / 0.45 | 0.45 / 0.15 |

Reading: a true 2 pp effect is mostly inconclusive at any feasible N (roughly 1,800 to 2,500 units would be needed for 80% power at SD 0.30 to 0.36, ignoring multiplicity); a 4 to 6 pp effect is detectable; a true null is declared futile with probability about 0.5 to 0.9 depending on the SD. Test (i) needs superiority over two comparators, so its power is lower than shown. The numbers use a normal approximation for a fixed policy pair and omit the effect of training noise; they are not a simulation of the full cross-fitted procedure, which should be run on pilot output after Stage B.

## 8. Comparators and fairness
Same cells, same anchors, same budget for every policy; label-free policies get no labels. The all-cell stacker is a cost-12 reference. A claimed win must beat P2 and P4 at equal calls and A\* at cost b + 0.25 at most.

## 9. Implementation requirements (not started)
Generalise `src/judgedesign/methods/policies.py` to the 12-cell binary space; unit tests for orientation mapping, tie and missing credit, P2 balance, P6 threshold direction and call accounting; runner with per-stage and per-backend `--max-calls`, loud failure on invalid output, repeat nonce in the cache key, a 20-call smoke before any stage; analysis script that reads only frozen splits and writes numbers with run IDs. Add the DIAL-v1 re-check with fixed (non-test-selected) comparators to see whether the earlier conclusion changes.

## 10. DIAL-v1 note
DIAL-v1 picked "best of" comparators using test accuracy. In the 20-split check above, P4 beat P2 by about 5 pp and P3 and P5 differed by 0.1 pp, so the selection effect on that conclusion looks small, but it is not zero and should be re-run with fixed comparators (section 9).

## 11. Limits to state in any write-up
One benchmark, one three-judge panel (one small and local); objective labels exist only for checkable questions; JudgeBench pairs were built to be hard for strong judges, so low accuracy is expected; possible contamination; the repeat stratum is 120 units; power cannot resolve 2 pp effects; D1 thresholds are the author's; the power table is an approximation.

## 12. Open decisions for Nige
- **D1 Panel and quota.** luna + deepseek-flash + Phi-4-mini; your confirmation of which DeepSeek key (environment variable) and use of about 2,600 luna calls on Codex quota.
- **D3 Size.** Full: 527 units, cap 8,240. Lean: 400 units, cap about 6,400. The lean option loses about one pp of detectable effect.
- **D4 Diagnostic gate.** Keep the 5% lower bound with at least 100 eligible units, or report D1 as descriptive only.
- **D5 Second review.** Run one more independent review of this draft (Codex 6.1 terra, medium, one call) before freezing.
