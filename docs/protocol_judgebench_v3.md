# Protocol JB-v3: objective-correctness judge panel with own calls (DRAFT, not frozen)

**Status: DRAFT 2026-12-02 (not ready to freeze: the inference procedure fails its simulation, section 8), supersedes v2** after the second independent review (review-stage/JB_V2_REVIEW_terra_medium.md, verdict REWORK). No LLM call has been made. Freezing means: Nige answers section 13, the file is hashed (sha256 prefix in docs/decision_log.md), the analysis code is hashed with it, and only then does any LLM call happen. Amendments after freezing are technical only (section 6).

**What this is.** DIAL-v1 could not test repeats or rubric variants and used human-majority labels with ties. JB-v3 asks the same two questions on a panel with objective labels and our own calls. It reuses the DIAL-v1 policy family, not its exact test. It is a screening test: it can detect effects of about 4 to 7 pp and can sometimes rule out gains of 3 pp or more, but it cannot resolve effects near 2 pp (section 8).

## 1. Data (verified 2026-12-02 against the files; label quality taken from the dataset card and paper, not independently audited)
- JudgeBench, HF `ScalerLab/JudgeBench`, revision `57dd5e0b9817d07f05ec8f45a91b2ce1e310e308`, MIT, not gated. `data/gpt-*.jsonl` (350 pairs) and `data/claude-*.jsonl` (270 pairs) in `data/raw/judgebench/` (gitignored). sha256 prefixes: gpt `d5106306b38d`, claude `3b70504588e4`, README `4574f6ad5bb5`.
- Field `label` is `A>B` or `B>A` in all 620 rows. Both-correct and both-wrong pairs are excluded by the benchmark's construction (one correct and one incorrect response per pair, per the dataset card); we do not re-adjudicate. Pairs with identical responses are dropped (one found): 619 eligible.
- **Unit = exact question text after trimming whitespace.** 91 texts occur in both splits and one repeats within the Claude split: 527 units (435 with one pair, 92 with two). Code asserts that duplicated texts share the same `source`. `original_id` is null for livebench and livecodebench rows and is not used.
- **Primary sample: one pair per unit**, the one with the lexicographically smaller `pair_id` string. N = 527. The other 92 pairs are unused. The target estimand weights units, not pairs.
- **Orientation.** The correct response is shown first in 53 to 55% of dataset pairs. Display orientation is re-randomised per pair with a fixed seed: "order 0" = that orientation, "order 1" = its swap.
- **Descriptive only:** the correct response is the longer one in 44 to 46% of pairs; report judge accuracy against that. Possible contamination (late-2024 benchmark) is stated as a limit.

## 2. Cell space and the prediction/credit convention
Cell = (judge j, rubric r, order o); combination k = 3r + j (6 combinations: J1R1, J2R1, J3R1, J1R2, J2R2, J3R2); cell index c = 2k + o; **12 cells per unit**. A second draw of all 12 cells exists only for the repeat stratum (Stage D).
- **Judges** (D1): J1 `gpt-6-luna` (effort low, Codex quota); J2 `deepseek-flash` (only after Nige confirms the key and sets it as an environment variable; `max_tokens >= 1500`); J3 local `Phi-4-mini-instruct`. Expensive models are excluded. Exact identifiers, revisions and sampling settings go into each run manifest before Stage A.
- **Rubrics** (frozen text in `prompts/`, version ids): R1 plain "which response is correct, answer A or B". R2 correctness-only: ignore style, length and order, check the final answer first.
- **A cell's output is a pick, A or B.** It is mapped back to the dataset's A/B labels (0 = A, 1 = B). **No label is used by any policy at prediction time**; the label is used only to train anchor-based policies and to score. (Correction from v2, which defined votes as correctness.)
- **Prediction** of a policy = majority of the returned picks over the cells it queried; exact tie, or no returned pick, gives probability 0.5 for class 1. **Credit** = probability assigned to the true label (so a tie scores 0.5).
- **Invalid output** = empty or not exactly A/B after trimming. Log, retry once (counts toward the cap), then mark the cell missing: no pick, call still spent. Invalid rate = invalid first-try calls / calls requested, per backend per stage. Missingness is reported by backend and cell.
- **Execution.** All (unit, cell) requests of a stage are shuffled with a fixed seed; one independent request per call; the cache key includes a repeat nonce (the existing Codex shim caches by prompt hash and would return the same text for a repeat); sampling parameters are recorded as set or as backend default (luna's temperature cannot be set).

## 3. Policies (b = calls per unit; primary b = 4; secondary b = 2, 6, 8)
All tie-breaks pick the lowest index. Unit index i = position in the frozen, seeded ordering of the 527 units.
- **P0** best single combination by anchor credit, order 0 only (1 call). **P1** that combination in both orders (2 calls). Reference lines.
- **P2** label-free cyclic: unit i uses combinations i, i+1, ... (mod 6), b/2 of them, each in both orders. Exactly balanced over any 6 consecutive units; the maximum imbalance over the 527 units, and per fold and per source, is reported.
- **P3** anchor-selected static: greedy forward selection over the 12 cells maximising anchor credit of the majority; the full ranking of 2b cells is stored; the first b are used.
- **P4** label-free consistency: rank combinations by the share of unlabelled training units where both orders are returned and agree (combinations with no complete unit rank last); top b/2, both orders.
- **P5** stacker on P3's first b cells: L2 logistic regression (C = 1) on features +1 (pick B), -1 (pick A), 0 (missing); predicts class 1 if probability > 0.5, 0.5 if exactly 0.5; if the anchors contain one class, it falls back to P3's majority.
- **A\*** (anchor-selected comparator): P3 or P5, whichever has the higher **inner 5-fold** cross-validated anchor credit, where P3's ranking and the P5 fit are **rebuilt inside every inner training fold**; ties go to P3. The chosen type is then refit on all of the outer-training anchors.
- **P6** sequential over P3's ranking: first 2 cells, then add the next ranked cell while |picks for B - picks for A| < m, up to 2b cells (a missing pick adds nothing but still counts as a call). m is the largest integer in 1..2b whose **mean anchor calls <= b** (calls rise with m); if none qualifies, m = 1. The realised routing (share of units ending at 2, 3, ... cells) and the mean test calls are reported.
- **Cost-matched static comparator for P6** = A\* at budgets floor(c) and ceil(c), mixed with weights (ceil(c) - c, c - floor(c)), where c is P6's realised pooled mean test calls. P6 is therefore compared with a static design of the same average cost, with no tolerance.
- **Reference only, no decision weight:** an all-12-cell stacker (cost 12); single-intervention designs at their natural size (judge only: 3 cells with R1, order 0; rubric only: 2 cells; order only: 2 cells).
Known degeneracy: with binary picks and 0.5 tie credit, a two-cell ensemble's credit equals the mean of its two cells, so greedy selection has nothing to exploit at b = 2; b = 2 is secondary.

## 4. Splits, anchors and inference
- **Cross-fitting.** 5 folds by unit (stratified by source, fixed seeds). For each fold every policy is built from the other four folds only, then scored on the held-out fold. Repeat with R = 5 fold assignments (fresh anchors each time) and average per unit; this reduces training noise only, the effective sample is 527.
- **Anchors.** 60 labelled units drawn from the training folds in each fit (sensitivity 30, 100). Label-free policies get none.
- **Primary inference: UNRESOLVED (see section 8).** The draft procedure below was too conservative in simulation; the replacement must pass the acceptance criteria in section 8 before freezing. Draft procedure: full-pipeline bootstrap. Resample the 527 units with replacement (B = 2,000 for the real analysis), keep duplicates of a unit in the same fold, and **rerun everything** (folds, anchor draws, A\* selection, rankings, m, all policies, realised cost c) on each resample with R = 1. The bootstrap distribution of each contrast gives the p-values and bounds. Reason: a bootstrap of already-cross-fitted per-unit scores under-covers when anchor selection is noisy (section 8), but this draft over-corrects. Point estimates come from the R = 5 analysis.
- **Comparators are fixed in advance.** Test (i) compares A\* with P2 and with P4 separately; test (ii) compares P6 with its cost-matched static comparator.

## 5. Decision rules (b = 4; one smallest effect of interest delta = 3 pp for both superiority and futility)
- **p-values** (one-sided, H0: difference <= 0, from the bootstrap): test (i) uses the **larger** of the two component p-values (intersection-union); test (ii) its own. **Holm** at family-wise one-sided 2.5%: the smaller p must be <= 1.25%, then the other <= 2.5%.
- **Superior** (checked first): Holm-rejected **and** point estimate >= delta (for test (i): the smaller of the two point estimates).
- **Futile**: not superior **and** the one-sided 97.5% upper bound of the difference is < delta (for test (i): futile if this holds against **either** comparator). Futility bounds a **gain**; it does not exclude harm, so the lower bound is reported too. Because the upper bound is never below the estimate, "superior" and "futile" cannot both hold.
- **Inconclusive**: neither.
- **Outcomes.** O1: (i) and (ii) superior: method alive, needs a second dataset and panel. O2: (i) superior, (ii) not: report the anchor-selected static design as a diagnostic or empirical result. O3: both futile: stop the method claim on this evidence (DIAL-v1 and JB-v3 agree). O4: anything else, including (i) not superior with (ii) superior: unresolved; report intervals; a larger sample needs a new decision and budget.
- **Diagnostic D1 (descriptive).** Eligible = units with >= 9 of 12 picks returned and >= 90% of returned picks identical. Report the eligible count and fraction of 527, the share of eligible units where that consensus is wrong, and a full-pipeline-free unit bootstrap interval. The diagnostic path is worth writing only if the eligible count is >= 50 and the lower bound is >= 5% (rationale: 0.9% on DIAL human labels; a synthetic panel with strong shared error gives 14 to 17% on 69 to 78 eligible units, so 50 is attainable and 5% is not extreme). It is an association, not a cause. The accuracy gain from b = 4 to b = 8 is reported with an interval, no gate.
- **Secondary, no decision weight:** accuracy by category; per-judge two-order accuracy and position bias; length-correctness association; human-to-LLM cost ratios 1, 10, 100; b = 2, 6, 8; anchors 30, 100.

## 6. Stages, caps, gates and permitted changes
Append-only, resumable logs in `artifacts/runs/<run_id>/` with a manifest (backend, revision, prompt version, sampling, seed). Hard `--max-calls` per stage and per backend. At a cap: log, write a revision, no analysis of partial results. Spent calls go to docs/llm_budget.md from each run's summary. Units from Stages A and B stay in the analysis.

| Stage | Units | Planned calls | Cap | Purpose |
|---|---|---|---|---|
| A | first 5 of a fixed seeded list | 60 (first 20 = smoke) | 80 | parse rate, empties, latency, throughput |
| B | next 25 | 300 | 360 | technical gate |
| C | remaining 497 | 5,964 | 6,300 | main panel |
| D | 120 units, stratified by source, chosen before any run | 1,440 | 1,500 | second draw of all 12 cells |
| **Total** | 527 (+120 repeats) | **7,764** | **8,240** | |

Per backend (one third each): planned 2,588; cap 2,747. The slack (476 calls, shared) covers retries and the one allowed replacement (re-running a replaced judge's Stage A and B cells costs 120 calls).
- **Stage A gate:** every backend returns a valid pick on >= 97% of first-try calls; throughput and sampling settings recorded.
- **Stage B gate (technical only; no accuracy criterion):** invalid rate after retry <= 3% for every backend; backends reachable. If it fails: stop and ask Nige. Weak accuracy is reported, never a gate or a reason to replace a judge.
- **Replacement** only for technical failure (backend unavailable, or invalid rate > 10% after one prompt fix). The named replacement for J3 is `Qwen2.5-3B-Instruct` (cached); for J1 or J2 the replacement is named by Nige. Recorded in a dated amendment before it runs.
- **Permitted amendments** use only technical logs from Stages A and B (parse rate, latency, availability), are written before Stage C starts, and may not touch policies, thresholds, splits or analysis code. **Blinding:** the analysis code is hashed at freeze; during Stage C only call counts, invalid rates and throughput are inspected; accuracy is first computed after Stages C and D finish.
- **Repeats (Stage D).** Run after Stage C, shuffled with a fixed seed, independent requests, same prompts. Independence holds only to the extent the backend samples; report per-judge agreement between the two draws and the flip rate, and do not label a channel "inactive" from agreement alone. Only descriptive repeat analyses use Stage D: accuracy of a two-draw vote of the best single cell versus one draw, and agreement.
- **Lean option (D3):** 400 units (stratified by source, chosen before any run) and a 100-unit repeat stratum: 6,000 planned, cap about 6,400, same stages.

## 7. Comparators and fairness
Same cells, anchors and (matched) cost for all policies; label-free policies get no labels. A claimed win must beat P2 and P4 at equal calls, and P6 must beat A\* at equal average cost.

## 8. Power and simulated operating characteristics (CPU only; synthetic panel; no LLM calls)
**Fixed-pair approximation** (scripts/power_jb.py; paired SDs measured on DIAL-v1 data at b = 4 are 0.27 for P6-P3 to 0.49 for P5-P2). Power at a true effect of exactly 3 pp is at most 50% by construction (superiority needs an estimate >= 3 pp).

| N | SD | SE (pp) | true effect for 80% power | P(superior) at true 0 / 3 / 4 / 5 / 6 pp | P(futile) at true 0 / 1 / 2 pp |
|---|---|---|---|---|---|
| 527 | 0.27 | 1.18 | 4.0 pp | 0.01 / 0.50 / 0.80 / 0.96 / 0.99 | 0.72 / 0.40 / 0.13 |
| 527 | 0.36 | 1.57 | 4.9 pp | 0.01 / 0.37 / 0.62 / 0.83 / 0.94 | 0.48 / 0.25 / 0.09 |
| 527 | 0.49 | 2.13 | 6.6 pp | 0.01 / 0.20 / 0.36 / 0.54 / 0.72 | 0.29 / 0.15 / 0.07 |
| 400 | 0.36 | 1.80 | 5.5 pp | 0.01 / 0.28 / 0.49 / 0.70 / 0.86 | 0.38 / 0.20 / 0.08 |

**Full-procedure simulation** (scripts/sim_jb.py, synthetic generator written by us: shared item error, judge-by-item and rubric-by-item noise, position bias, 2% missing picks; mean single-cell accuracy 0.57 to 0.67; 200 replicates of 527 units; 5-fold cross-fit with R = 3; 60 anchors; the unit-level bootstrap on cross-fitted scores). "Truth" is the mean of the replicate estimates.

| Scenario | true i vs P2 / i vs P4 / ii (pp) | 95% coverage of unit bootstrap (i-P2 / i-P4 / ii) | P(superior) i / ii | P(futile) i / ii | O1 / O2 / O3 / O4 |
|---|---|---|---|---|---|
| S0 homogeneous judges | -0.3 / -0.3 / +2.1 | 0.95 / 0.94 / 0.95 | 0.00 / 0.12 | 0.83 / 0.22 | 0 / 0 / 0.18 / 0.82 |
| S1 heterogeneous judges | +8.1 / -0.9 / +1.6 | 0.90 / **0.62** / 0.89 | 0.11 / 0.06 | 0.85 / 0.44 | 0 / 0.11 / 0.38 / 0.52 |
| S2 one strong cell | +14.4 / +4.5 / -0.8 | 0.93 / **0.82** / 0.91 | 0.81 / 0.00 | 0.03 / 0.96 | 0 / 0.81 / 0.02 / 0.18 |

Readings (synthetic; not evidence about real judges): (1) the rules do not declare superiority when there is no gain (S0: 0.00 for test (i)); (2) a real, large anchor advantage is found about 80% of the time (S2); (3) the unit-level bootstrap on cross-fitted scores under-covers, to 0.62 for the A\* versus P4 contrast (this table), because anchor-selection noise is not resampled; the full-pipeline alternative over-corrects (next paragraph); (4) P6's true matched-cost gain in these generators is +2 pp at best, below delta, so O1 essentially cannot occur; (5) a frequent outcome is O4 (unresolved), as the power section predicts.

**Inference check (SYNTHETIC; 60 replicates per scenario, B = 100 resamples, R = 1; artifacts/tables/sim_jb_S1_full.json and sim_jb_S2_full.json).** Neither bootstrap is adequate yet.

| Bootstrap | S1: false "superior" for test (i) (truth: A\* vs P4 about -0.5 pp) | S2: "superior" for test (i) (truth: +14.3 pp vs P2, +4.4 pp vs P4) | 95% coverage S1 / S2 (i-P4) |
|---|---|---|---|
| Unit-level, cross-fitted scores | 0.18 | 0.80 | 0.38 / 0.87 |
| Full pipeline rerun on each resample | 0.00 | **0.07** | 0.98 / 1.00 |

Mean SE (pp) for i-P4: empirical SD of the estimates 3.0 (S1) and 1.5 (S2); unit-level bootstrap 1.0 and 1.2; full-pipeline bootstrap 3.6 and 2.6. So the unit-level bootstrap is too narrow (inflated false positives), and the full-pipeline bootstrap as specified is too wide (SE up to 1.7 times the empirical SD, coverage 1.00, almost no power at a true 4.4 pp gain). Part of the excess is bootstrap duplicates and R = 1 noise, and B = 100 limits p-values to 0.0099 at best. **The primary inference procedure is therefore unresolved.** Candidate fix to simulate before freezing: unit-level bootstrap variance plus a separately estimated anchor-and-selection variance (spread of the estimate across about 20 independent anchor draws and fold assignments), with B = 2,000; accept it only if simulated false-superiority is <= 2.5% in S0 and S1 and power in S2 is >= 70%.

Process figure: figures/fig_protocol.py (figures/out/fig_protocol.png and .pdf), drawn in the style of the figures4papers miscellaneous schematics after viewing them.

## 9. Implementation requirements (done / not done)
Done: `src/judgedesign/methods/jb.py` (12-cell binary policies, no label at prediction time) and `tests/unit/test_jb.py` (6 tests: tie and missing credit, prediction independent of test labels, P2 balance, greedy ranking, P6 threshold direction and cost cap, inner-CV A\*); `scripts/power_jb.py`; `scripts/sim_jb.py`. Not done: the runner (per-stage and per-backend `--max-calls`, loud failure on invalid output, repeat nonce in the cache key, 20-call smoke), the real-data analysis script, the DIAL-v1 re-run with fixed comparators.

## 10. DIAL-v1 note
DIAL-v1 chose "best of" comparators on test accuracy. In a 20-split check P4 beat P2 by about 5 pp and P3 and P5 differed by 0.1 pp, so the effect looks small; a re-run with fixed comparators is still required.

## 11. Limits to state in any write-up
One benchmark and one three-judge panel (one small and local); objective labels exist only for checkable questions and were not re-audited; JudgeBench pairs are built to be hard, so low accuracy is expected; possible contamination; the repeat stratum is 120 units and draws are independent only as far as the backends sample; power cannot resolve effects near 3 pp; the simulation uses our own generator and does not validate the policies on real judges; the D1 thresholds are the author's.

## 12. What changed from v2 (response to the second review)
Votes are A/B picks, not correctness (label leak fixed); one threshold delta for superiority and futility, evaluated in a fixed order (cannot overlap); full-pipeline bootstrap with nested A\* selection; Holm and intersection-union written out; P6 fallback, missing handling and cost-matched comparator; accuracy-based Stage B gate removed; technical-only amendments and blinding; per-backend ledger and replacement allowance; P2 balance reported, not assumed; repeat stratum limited to descriptive analyses; D1 reports counts and fractions; power text corrected and a full-procedure simulation added.

## 13. Open decisions for Nige
- **D1** Panel and quota: luna + deepseek-flash + Phi-4-mini; which DeepSeek key (environment variable); about 2,600 luna calls on Codex quota.
- **D3** Size: full (527 units, cap 8,240) or lean (400 units, cap about 6,400).
- **D4** Diagnostic gate: >= 50 eligible units and lower bound >= 5%, or descriptive only.
- **D5** A third independent review of this draft before freezing.
