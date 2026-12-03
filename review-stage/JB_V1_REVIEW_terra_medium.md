# Independent review of docs/protocol_judgebench_v1.md DRAFT (2026-12-02)

Reviewer: Codex CLI 0.171, model `gpt-6.1-terra`, effort medium, read-only, ephemeral, 1 call, inline bundle (protocol, DIAL-v1 protocol and result excerpt, policies.py, earlier review excerpt). Different model family from the author. Findings are reviewer-reported; items I re-derived are marked in docs/decision_log.md.

1. **FATAL and MAJOR flaws**

   1. **FATAL: The outcome rules turn uncertainty into a negative result.** Section 5 says, “Both false: stop the method claim,” while Section 7 concedes that a 2 pp effect will usually be inconclusive. Failure to satisfy a superiority rule is not evidence of no useful effect. Classify each test as **superiority, equivalence, or inconclusive**, and define the mapping for all combinations, including test (i) false and test (ii) true. Preserve the original DIAL outcome as a historical result, but do not call an underpowered JB result a clean second null.

   2. **FATAL: Policy definitions do not implement the stated comparison.** Section 4 defines P3 as selecting “b cells,” but P6 follows that order for up to “2b cells.” It needs a frozen ranking of at least 2b distinct cells, as the DIAL code actually generates. Specify deterministic tie-breaking, missing-vote behavior, threshold search, and the fallback if the anchor budget cannot be met. P6 must also be compared against the strongest static policy at the **same actual cost**, including P1 and a static design at the corresponding budget. The current `ceil(mean calls)` comparison can favor P6, and average cost on anchors does not guarantee the test cost constraint.

   3. **MAJOR: The “best of” comparisons need selection-aware inference.** Section 5 compares “best of {P3, P5}” with “best of {P2, P4}.” Selecting winners on test outcomes and applying an ordinary paired bootstrap to the selected pair produces optimistic estimates and potentially invalid intervals. Holm correction for two tests does not correct this within-test selection. Preselect policies using dev data within each split, or use simultaneous inference for all relevant comparisons. Apply the same rule to test (ii), and specify one-sided versus two-sided intervals and the Holm-adjusted decision procedure.

   4. **MAJOR: The reference label and independent sample are unverified.** Section 1 assumes “which of the two responses is correct,” but the dataset schema, usable counts, and grouping key are unknown. Verify before freezing that every included item has exactly one objectively adjudicated correct response, how both-correct or both-wrong cases are handled, and whether labels are reliable. Freeze eligibility, sampling strata, group-level splitting, and the number of independent questions. If questions have multiple pairs, 270 pairs do not supply 270 independent observations. State whether the target weights questions or pairs.

   5. **MAJOR: The Stage B gate is both unstable and incomplete.** Section 6 alternates between “25 x 24” and “30 dev pairs,” apparently counting smoke items without specifying whether they enter the gate. The 55% and 52% rules, “all judges are at chance,” and “judges are not all equal” lack operational tests and uncertainty rules. Selecting a replacement after seeing performance changes the panel and consumes unaccounted calls. Freeze a limited replacement rule for technical failure, a named replacement, and its budget; report weak accuracy rather than substituting a judge based on a noisy 25- or 30-item estimate. Verify model identifiers and access before committing.

   6. **MAJOR: Repeat and position effects are confounded with run conditions.** Section 3 calls repeats “independent draws” but specifies neither independent seeds nor randomized execution order, provider versions, or drift handling. Identical verdicts do not prove an inactive repeat channel: a reliable stochastic judge can repeatedly give the same answer. Report verdict agreement and, where possible, backend sampling configuration, without declaring inactivity from the 98% rule alone. Randomize call order, freeze prompts and decoding, and distinguish provider defaults from controlled parameters.

   7. **MAJOR: Missing outputs and ties can change the estimand.** Section 3 says missing cells contribute no vote, while Section 4 assigns 0.5 to exact ties. Define all-missing predictions, retries, whether consistency is calculated on complete pairs only, and how missingness affects sequential decisions and cost. Report missingness by backend and intervention. An empty-only stopping rule misses other unparsable outputs; define it for all invalid responses and specify its denominator.

   8. **MAJOR: The shared-error diagnostic is not yet an interpretable test.** Section 5 uses “>= 90% of returned cells,” potentially with very few returned cells, and treats 24 correlated calls as evidence of independent agreement. Require a prespecified minimum complete panel and report the number and fraction of eligible units. Bootstrap at the question level. A lower bound of 5% is a strong criterion whose feasibility depends on the eligible sample, and failure to reach it is inconclusive. The rule “P2 gaining <= 1.0 pp” needs an **upper confidence bound** below 1 pp to support a small gain. This descriptive association does not establish shared causes of error.

   9. **MAJOR: Leakage and adaptive stopping need tighter boundaries.** Section 6 says “Skip a later stage if an earlier result already answers its question,” without defining a result or stopping boundary. Section 7 lets Stage B variance trigger a fallback, but the design and analysis consequences are unspecified. Freeze the allowable data-dependent choices and their exact rules before calls; do not inspect Stage C outcomes to decide whether to continue. Ensure Stage A/B questions never appear in Stage C, including through another response pair.

2. **Power arithmetic**

   With **270 independent units**, a fixed-policy paired difference, and assumed SD \(\sigma_d=0.30\), the stated SE is \(0.30/\sqrt{270}=1.83\) pp. An unadjusted two-sided 95% lower bound clears zero at approximately **3.59 pp**, not 3 pp. The conventional 80% two-sided minimum detectable effect is \((1.96+0.84)\times1.83\approx\) **5.1 pp**, not 4.5 pp. A one-sided 5% test gives about **4.5 pp**, but that is not the stated two-sided 95% CI and does not account for Holm or policy selection.

   For an effect of 2 pp, the same idealized two-sided calculation needs approximately

   \[
   N=\left(\frac{(1.96+0.84)\,0.30}{0.02}\right)^2\approx 1{,}765
   \]

   independent units, before multiplicity, selection, clustering, and losses. A precise requirement needs simulation of the **actual split-and-selection procedure**, using plausible effect sizes and question-level dependence. If the decision requires an observed gain of at least 2 pp **and** a CI lower bound above zero, power at a true 2 pp is at most roughly 50% even with very large N: the point-estimate threshold itself is binding. Distinguish a minimum meaningful effect from the null being tested, and explicitly define the desired power at, for example, a 3 or 4 pp true effect. Repeated splits do not create additional independent units; the effective SE is not guaranteed to equal the simple formula.

3. **Keeping DIAL policies and thresholds**

   Preserve DIAL as a historical reference, but do not claim an unchanged test. The population, outcome, cell space, training size and panel all change.

   - **P3 degeneracy:** Under binary voting with half credit for ties, the accuracy of a two-cell ensemble equals the mean of the two individual accuracies. Thus greedy selection at step two has no pairwise complementarity to exploit. Anchor-driven overfitting is plausible across 24 candidates and only 60 anchors.
   - **P4:** At \(b=8\), it selects four of six judge/rubric combinations, not four independent judges. It may reward confident, consistent wrong answers. Define repeat handling and deterministic ranking ties.
   - **P2:** “Round-robin” over 12 cells does not by itself guarantee a balanced design or the both-order structure used in DIAL. Freeze the cell ordering and per-item rotation; verify balance at each budget.
   - **P5:** A stacker on only P3’s selected cells is not the review’s proposed stacker over all cells. A truly all-cell stacker costs all those calls at inference, so compare it as a higher-cost reference, or train an equal-budget stacker on a dev-selected set. Specify binary features and behavior for one-class anchors.
   - **P6:** Binary margins after two calls are only 0 or 2, so early stopping is coarse and can become nearly deterministic. Test its realized routing and compare against static designs at matched cost.
   - **P3-class and P6r:** Define exactly which axes remain fixed and how many distinct repeat slots are available. Two repeats cannot support an eight-call repeat-only policy without additional calls. With three judges, “judge only” also cannot yield eight distinct judge cells under a literal definition.

   The 2 pp threshold and ±1 pp equivalence margin may be retained as **practical preferences**, but their evidential consequences must be recalculated. Reusing them does not make the tests statistically equivalent.

4. **What the 7,650-call cap buys**

   The 7,200 planned calls buy one dense 24-cell panel on 300 pairs, including smoke and development, not 300 independent test questions. The 450-call reserve covers invalid-call retries only if replacement and any extra smoke calls are explicitly included. Section 9’s separate “Smoke 20 calls” must be incorporated into Stage A or the ledger. Provider quota and monetary cost are not established by equal call counts.

   A more targeted option is **12 cells per pair**, using three judges, two rubrics and two orders, with one draw each. If 620 eligible pairs exist, that is **7,440 planned calls** before retries; reserve capacity by reducing the sample or raising the cap. A repeat subset of 150 pairs adds **1,800 calls**, for **9,240** before retries, so it does not fit the stated cap at 620 pairs.

   Within 7,650, an illustrative allocation is **500 pairs x 12 = 6,000**, plus a second draw on **100 pairs x 12 = 1,200**, totaling **7,200**, leaving 450 for retries. Include smoke and development in those counts, keep their questions out of test, and preselect the repeat subset by question and strata. This buys broader coverage and a limited repeat analysis, but does **not** support repeat-dependent primary policies on all test items. If repeats are central to the primary claim, retain a dense design and accept its limited power, or secure a larger budget. Counts depend on verified dataset availability and independent-question structure.

5. **Open decisions**

   - **D1:** The three-model panel is acceptable for an explicitly narrow feasibility study only after verifying exact model names, access, versions, decoding and cost. Its small size and one weak local model limit generality. Predeclare technical replacement, rather than performance-based replacement. Key and quota authorization remain operational decisions for Nige.
   - **D2:** Prefer broader question coverage with 12 cells and a preselected repeat subset if repeat interventions are secondary. Otherwise keep dense coverage and label 2 pp effects largely unresolved. Choose using simulation after data and grouping verification, not the claimed 4.5 pp figure.
   - **D3:** Do not reduce to 200 merely to save calls if the goal is a discriminating 2 pp test. Adopt a cap only after the revised design, retries and per-provider costs are calculated.
   - **D4:** Keep 5% and 1 pp only as prespecified, explicitly author-chosen thresholds if they have a substantive rationale. Require adequate eligible units, a lower bound for consensus error and an upper bound for the doubling gain. Otherwise report estimates and intervals descriptively, with no diagnostic-path gate.
   - **D5:** Yes. An independent review is worthwhile after the fixes and before freezing. It cannot replace checking the dataset and running a reproducible power simulation.

6. **Verdict: REWORK.**

   Minimum edits before freeze: verify dataset labels and question groups; define a coherent fixed-cost policy and comparator implementation; repair selection-aware inference and three-way outcome mapping; simulate power for the actual design; operationalize Stage A/B gates and stopping; freeze repeat, missingness and diagnostic rules; and reconcile the complete call ledger. Then obtain an independent review. The idea remains testable, but the present protocol cannot reliably distinguish a modest effect from an inconclusive result.