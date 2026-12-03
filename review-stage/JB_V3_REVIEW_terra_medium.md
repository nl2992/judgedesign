**Score: 6/10**  
**Verdict: almost**

The 60–64% synthetic power is not fatal for a preregistered screening study. The conditional sample-split estimand is defensible, and v3 makes meaningful progress on the earlier leakage and selection problems. I would not freeze it yet: the matched-cost comparison, inference specification, call accounting, and the operating-characteristic evidence for the actual primary split need concrete repairs.

### Strengths

- The policies predict A/B picks without using test labels. A\* selection is nested within the anchor set, and freezing the fitted policies before test calls is a sound way to separate training from evaluation.
- The protocol distinguishes superiority, futility, and an inconclusive result. Its intersection-union comparison against both label-free policies matches the stated claim.
- Failed inference simulations and limited power are disclosed rather than hidden. The synthetic results are appropriately identified as synthetic.
- Technical gates do not use accuracy to choose judges, and the unit-level sampling decision avoids treating duplicate questions as independent observations.

### Real defects, ranked

1. **High — The P6 comparator is not yet a fully specified, reliably matched policy.** The mixture weights are both zero when realized mean cost \(c\) is an integer. Also, \(c\) is calculated on the test set, so the comparator itself depends on test routing; ordinary bootstrapping of already computed fixed per-unit differences does not automatically account for that dependence. Finally, the code fits extra-budget stackers using the type selected at \(b=4\), whereas the text can be read as requiring a separately selected A\* at each budget.

   **Minimum fix:** Define the integer case as the single static policy at \(c\); specify whether A\* type is selected separately at each budget and implement that rule. For test (ii), bootstrap test units jointly and recompute \(c\), the mixture weights, and the contrast in each resample, while keeping trained policies fixed. Define the population target as the contrast at the population mean P6 cost and check this exact procedure in simulation. State that matching is by *average requested cells*, if that is the intended cost measure.

2. **High — The actual 100/427 primary design has not passed its stated null checks.** S0 and S1 were run at 160/367, while only S2 was run at 100/427. The evidence therefore does not establish the stated false-superiority criterion for the selected design. The S2 result is an unconditional 64% selection rate across varying trained policies, not power at a fixed 5 pp conditional effect; conditional effects vary substantially across training sets.

   **Minimum fix:** Run the exact 100/427 analysis, including the final comparator and bootstrap, under S0 and S1 and report false-superiority counts and Monte Carlo uncertainty. Report S2 as the fraction of training-and-test replicates declared superior under that generator, alongside the distribution of conditional effects. Do not describe the design as demonstrated valid solely from the 160-unit runs. At 300 replicates, a zero count still has an approximate 95% upper bound of 1%, and coverage estimates have meaningful Monte Carlo uncertainty.

3. **High — The inferential procedure and population target need operational definitions.** “One-sided p-values from the bootstrap” leaves the null-centering, tail calculation, interval construction, and behavior for degenerate differences unspecified. A plain unit bootstrap also needs an explicit sampling interpretation: the seeded, source-stratified test set is not automatically an IID sample of all future questions. The fixed-pair table uses \(N=527\), although the primary test has 427 held-out units, and it is not the full joint decision procedure.

   **Minimum fix:** Specify the exact null-centered bootstrap p-value and one-sided interval algorithms, including zero-variance cases and resampling within source strata if inference conditions on their allocation. Define the target population and source weights; if the intended target is only these 427 fixed questions, avoid presenting a superpopulation confidence interval as though it were automatic. Relabel or recompute the approximation for \(N=427\), and clearly separate it from full-procedure power.

4. **Medium — Equal-cell budgets do not necessarily mean equal actual call budgets.** Retries count toward the cap, but policy costs and P6 matching count requested cells, apparently ignoring retries. Backends and cells can have different invalid rates, so policies with the same number of cells can consume different expected numbers of API calls. The 2,747 per-backend caps sum to 8,241, one above the global 8,240 cap; replacement also needs an unambiguous stage/backend allocation.

   **Minimum fix:** Define the primary comparison as equal *requested-cell budget* and report actual calls including retries by policy, or incorporate expected retries into the cost comparison. Set integer per-backend caps that sum to 8,240 and specify how replacement reruns and retry slack fit both stage and backend caps.

5. **Medium — Several executable edge cases conflict with the prose.**
   - P0 is described as selected by order-0 credit, but the code selects using both orders.
   - P4 assigns zero consistency to combinations with no complete units; these can tie and outrank combinations with observed zero consistency, contrary to “rank last.”
   - Extra static budgets and P6 need a defined maximum: at \(b=8\), requesting a ranking of \(2b=16\) distinct cells exceeds the 12-cell panel; `greedy_rank` cannot supply it.
   - If P6’s \(m=1\) fallback exceeds mean anchor budget, the stated budget constraint is not met.

   **Minimum fix:** Align P0 and P4 code with the chosen definitions; cap rankings and sequential routing at 12 and explicitly define every secondary budget; record an infeasible P6 training budget as such rather than claiming it was satisfied. Add targeted tests for these cases and the integer-cost mixture.

6. **Medium — The outcome language overstates what the comparisons establish.** O3 says DIAL-v1 and JB-v3 agree even though the fixed-comparator DIAL re-run is pending. A 97.5% upper bound for each futility decision is not a family-wise 97.5% guarantee across all decisions. The two one-sided futility bounds also do not establish absence of harm.

   **Minimum fix:** Remove the asserted DIAL agreement until the re-run exists. State the error interpretation of each futility bound and, if a simultaneous family-wise futility claim is intended, adjust the bounds accordingly. Retain the inconclusive category and report lower bounds as proposed.

7. **Medium — The protocol is not executable yet, independent of statistical design.** The runner and analysis script are explicitly unfinished; the lean design, diagnostic gate, backend details, and replacement choices remain open. Training labels are necessary to fit A\* and P6, so the statement that accuracy is first computed after C and D needs to distinguish permitted training calculations from blinded test evaluation.

   **Minimum fix:** Resolve the open choices, implement and dry-run the runner and analysis on synthetic inputs, and state that anchor-based fitting and inner-CV scores are permitted before C2 while held-out accuracy and decisions remain blinded until the designated analysis. Freeze the full or lean design with its exact split, staging, and caps.

### Ameliorating the power shortfall

I would keep the full 527-unit design and frame the primary result as a **screen of the particular trained static policy against the two prespecified label-free policies**, conditional on its training set. Treat P6 as a separate, secondary question unless sequential routing is essential to the central claim. This both matches the evidence and avoids making an O1 result—which is nearly absent in these synthetic scenarios—the sole route to a useful contribution. If test (i) alone becomes the sole primary hypothesis, remove the Holm penalty for test (ii) only after preregistering that hierarchy and rerunning the operating-characteristic simulation; retain the intersection-union requirement against P2 and P4.

The current superiority tests are **already one-sided**; merely calling them one-sided offers no gain. More independent test units would improve precision, but require new data and budget. A smaller \(\delta\) lowers the point-estimate floor, yet also changes the smallest gain the study considers worthwhile and does not by itself improve the underlying precision or the null-test threshold. Choose it for substantive value, not to rescue power. Increasing the training share may improve or stabilize the learned policy but reduces test precision; the 100-versus-160 simulations show a tradeoff, not a general optimum.

A reasonable result could therefore be a positive static-policy finding, a bounded gain under a futility decision, or an honest inconclusive interval. A negative or inconclusive result should motivate a narrower claim or a new, larger evaluation rather than be treated as a failure of the research idea.

**Memory update:** Round 1/2: v3 is close but not ready to freeze. Preserve the conditional sample-split screening interpretation; fix and simulate the exact P6 cost comparison and 100/427 inference, reconcile call costs and code edge cases, then finish the executable preregistration. The roughly 60% synthetic selection rate is a limitation to report, not a fatal defect.