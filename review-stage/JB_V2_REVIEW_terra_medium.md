# Second independent review of docs/protocol_judgebench_v2.md DRAFT (2026-12-02)

Reviewer: Codex CLI 0.171, `gpt-6.1-terra`, effort medium, read-only, ephemeral, 1 call, inline bundle (v2 protocol, first review, power script, measured DIAL SDs). Findings are reviewer-reported; items I verified are marked in docs/decision_log.md.

1. **Findings still open or newly introduced**

   1. **FATAL — The inference does not account for policy training and selection.** Section 4 says to “average per unit” over 20 cross-fits and then bootstrap “the 527 units.” Those scores share training observations, including anchors used to select A\*. A bootstrap of already-computed scores does not reproduce that dependence or the selection procedure, so its coverage is not established. Specify a resampling procedure that repeats the full training, anchor sampling, selection and evaluation pipeline, and assess its operating characteristics by simulation. Repeated folds do not create independent replications.

   2. **FATAL — Superiority and futility can both be true.** Section 5 sets a superiority point floor of **2 pp** but defines futility as an upper bound below **4 pp**. A sufficiently precise estimate between those values can satisfy both rules. The outcome map assumes mutually exclusive statuses. Set a non-overlapping decision hierarchy or align the effect thresholds, and state whether “superior” means evidence of any positive effect or a practically worthwhile effect. Also, “futile” supports an upper bound on *gain*, not equivalence: it does not exclude substantial harm.

   3. **MAJOR — P6 remains incompletely defined and its cost comparison is unresolved.** Section 3 chooses the largest margin whose anchor cost is at most \(b\), but gives no fallback if none qualifies, no handling of missing votes in the stopping margin, and no definition of whether failed attempts and retries count toward cost. Section 5 compares its mean cost up to 4.25 calls against A\* at 4 calls; that is a tolerated cost difference, not equal cost. The prior request for a static comparison at matched actual cost, including P1 and an appropriate static design, remains open. Freeze the target cost estimand, fallback, routing rules, and matched-cost analysis.

   4. **MAJOR — A\* selection needs genuinely nested training.** “5-fold cross-validated accuracy on the anchors” does not say whether P3’s ranking is rebuilt within each inner training fold before evaluating P3 and P5. Reusing a ranking fitted on all anchors leaks inner validation labels. Define inner folds, anchor sampling and ties, then refit the selected policy on the full outer-training anchors. P5 also needs a prespecified prediction threshold and missing-feature encoding; its “single-class” fallback must identify whether class means the target label or vote features.

   5. **MAJOR — Holm and intersection-union decisions are underspecified.** Section 5 specifies critical levels but not the component p-values or how adjusted bounds are constructed. For test (i), define its intersection-union p-value as the maximum of the two valid one-sided component p-values; apply Holm to that and the P6 versus A\* p-value. Specify corresponding adjusted decisions and intervals, including futility bounds and any desired error control for futility. The fixed 97.5% bounds alone are not a complete Holm procedure.

   6. **MAJOR — Prediction and missingness rules are not executable as written.** Section 2 defines a “cell vote = 1 if it picks the correct response,” while Section 3 aggregates “returned votes.” Correctness votes require the label and cannot be used to predict an unknown answer. Aggregate orientation-mapped **A/B predictions**, then score against the label. Define P4 consistency when one or both orders are missing, P3/P5 training and prediction with missing features, P6 stopping and call costs, and missingness reports by backend and intervention. The all-missing 0.5 score is defined, but its effect on training remains unspecified.

   7. **MAJOR — The data and label review is only partly resolved by the inline evidence.** The protocol asserts “exactly one response is objectively correct” from an A>B/B>A field, but the supplied material does not establish the dataset’s adjudication procedure, label reliability, or treatment of both-correct and both-wrong cases. I cannot independently verify those assertions from the inline bundle. Freeze the evidence and eligibility rule. Also define the target as question-weighted, the normalization used for question-text grouping, source assignment for multi-source groups if any, and the `pair_id` construction and ordering.

   8. **MAJOR — Gates and amendments still permit outcome-dependent changes.** Stage B’s “technical only” gate requires 12-cell majority accuracy above 50% on 30 labelled units. That is an outcome-based, unstable gate, even though weak accuracy is supposedly never grounds for replacement. Remove it as a gate or specify its consequence consistently. “Ask Nige” and amendments allowed “before any Stage C analysis” do not prohibit changes informed by A/B results or by visible C outputs. Prespecify permitted technical changes, blinding and restart rules. A named replacement and its call allowance are still absent.

   9. **MAJOR — The repeat and diagnostic analyses need operational definitions.** “Second independent draw” is not guaranteed by a nonce or independent request, especially with uncontrolled provider sampling. Define timing, randomization across original and repeat calls, available seeds, version/drift reporting, and describe independence as conditional on what the backend permits. Specify P6r’s available two draws and eligible budgets, plus exact fixed axes and available cells for single-intervention references. D1 now has a minimum panel and is descriptive about cause, but must report the **fraction** eligible as well as the count; its author-chosen 5% gate needs a rationale and feasibility assessment. Its DIAL comparison uses different labels and panel conditions.

   10. **MINOR — P2 balance is overstated.** The cyclic design balances order within each selected combination and balances combinations approximately across a complete rotation. With 527 units, exact balance across six starting positions is impossible, and balance within source or fold is not guaranteed. Define deterministic unit indexing, report the maximum imbalance at each budget, and test the actual split and source distributions. The proposed tie-breaking order also needs an explicit indexing of all 12 cells.

   **First-review disposition:** The three-way outcome framework, fixed P2/P4 comparisons, full P3 ranking, held-back duplicate pairs, retry definition, repeat subset, D1 minimum panel and explicit DIAL limitations are material improvements. The items above remain open; the first review’s requested full-procedure power simulation is also still outstanding. The DIAL recheck is promised, not yet completed.

2. **Arithmetic or logic errors**

   1. The requested ledger arithmetic is correct: \(435+92=527\) questions, \(435+2(92)=619\) pairs; planned calls are \(60+300+5{,}964+1{,}440=7{,}764\); caps sum to \(8{,}240\). These calculations do **not** independently verify the underlying dataset counts. Per-backend caps, replacement reruns and the 20-call smoke allocation still need explicit accounting.

   2. The table’s SEs follow \(\mathrm{SD}/\sqrt N\), and its displayed probabilities and 80% thresholds are consistent with the script’s fixed-pair normal approximation, allowing for rounding and the script’s 0.05 pp grid. The script’s equivalence calculation is unused in JB-v2 and its title says JB-v1; remove or clearly label it to avoid implying an equivalence decision.

   3. The claim that “roughly 1,800 to 2,500 units” give 80% power **at a true 2 pp effect** ignores the observed 2 pp point floor: under the continuous normal model, superiority probability at a true 2 pp cannot exceed 50%, regardless of sample size. Those sample sizes approximate the conventional calculation *without that floor*. The table also does not establish power for the joint intersection-union test, Holm, A\* selection, P6’s cost constraint or the O1–O4 outcomes.

   4. The assertion that a true null is declared futile with probability “about 0.5 to 0.9” applies to a single fixed comparison under the approximation, not necessarily to both tests required for O3. The approximate table cannot by itself justify the broader statement that the protocol “can rule out large effects.”

   5. The lean design’s “6,000 planned” is arithmetically consistent with \(400\times12+100\times12\). Its cap “about 6,400,” staging, selection of 400 questions and repeat allocation are not frozen.

3. **Verdict: REWORK**

   Before freeze, make these minimum edits:

   1. Define non-overlapping superiority, futility and inconclusive decisions, including adjusted intersection-union and Holm procedures.
   2. Specify nested A\* training and a defensible full-procedure inference and simulation plan, including training dependence and cost constraints.
   3. Make predictions, missing data, P6 routing and fallback, and matched-cost comparators executable.
   4. Verify and document labels and grouping; freeze the technical gate, replacement, amendment and repeat rules.
   5. Correct the power narrative and complete the per-backend and replacement ledger. Resolve the diagnostic and lean-design choices before hashing.

   A reproducible simulation can be performed without LLM calls. If adequate coverage or power cannot be demonstrated, retain the design as exploratory and avoid decision claims that depend on those guarantees.