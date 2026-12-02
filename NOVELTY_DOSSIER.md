# Novelty dossier: JudgeDesign (Paper 10)
Date 2026-12-02. **Self-assessed. No independent reviewer (ARIS, Codex, HKUSTDial) has been run.** A search failing to find prior work is not evidence that none exists; the searches so far are the mandatory list plus references of the closest paper only (no systematic database sweep yet).

## Verdict
The headline claim as written in the spec ("decision-aware allocation across measurement interventions, external reference accuracy as the objective") is **substantially covered by Messing (arXiv 2604.11581, NeurIPS 2026)** at the design level, with variance-adaptive allocation (Saha, AISTATS 2026), judge round-robin (CyclicJudge) and the second-order paper's oracle budget allocation (Prop. S10, Table 3) covering the rest. A defensible contribution survives **only in a narrower form (C5 below), and only if a real pilot shows a bias-dominated regime**. Do not start the 5,400-call pilot to support the broad claim.

## Claim classification
| # | Claim | Class | Closest prior work |
|---|---|---|---|
| C1 | Crossed prompt-by-order variance decomposition | Established | 2608.16253 Sec. 2 (Eq. 2-3); Brennan G-theory; Messing Eq. 3 |
| C2 | Variance-adaptive query allocation | Established | Saha et al. (ROBIN); 2608.16253 Prop. S10 |
| C3 | Allocating a call budget across items, prompts, replications, judges using pilot variance components, scored against an answer key / human votes | **Directly contradicted at design level** | Messing Sec. 3.3, 4.2 (~halves RMSE vs key; +5.5 pp Arena agreement) |
| C4 | Judge round-robin to cancel judge offsets | Established | CyclicJudge Sec. 3.3 |
| C5 | Per-item *sequential* choice among interventions by estimated reduction in **external-reference loss**, using an anchor set to estimate systematic (shared) error per intervention, with the human-label budget held fixed | Potentially novel, **unverified, high risk** | none found; 2608.16253 lists it as future work (Sec. 7) |
| C6 | Showing that variance-only allocators (C2/C3) cannot reduce shared judge error, so agreement is not correctness | Potentially novel as an empirical/diagnostic result; the principle is known (CyclicJudge: bias does not average away) | CyclicJudge, Norman et al. 2026 (cited in 2608.16253, not fetched) |
| C7 | Greedy vs exhaustive acquisition on small synthetic problems | Incremental (standard) | - |

## Precise differences from each closest competitor
- **Messing**: design-level plan from one pilot, targets variance of a benchmark mean, judge/temperature enter as design sensitivity. JudgeDesign (C5) differs in estimand (per-pair accuracy against the reference), sequential per-item adaptivity, and a bias term estimated from anchors. If Messing's D-study with judge averaging matches C5 on real data, C5 fails.
- **Second-order paper**: same data families (JudgeBench, RewardBench 2), decision-level analysis, Prop. S10 oracle allocation between items and repeats. JudgeDesign adds rubric/judge interventions and an external-label budget. Concurrent-work risk: authors explicitly plan allocation from observed variation.
- **Saha**: repeats of one judge, target = judge's own mean score; no external label, no other interventions.
- **CyclicJudge**: fixed-panel judge assignment, panel-mean reference. Optimal in its model, which makes B4/B5-style balanced designs hard to beat when bias is additive.

## Required before any further implementation
1. Run an independent reviewer on this dossier (effort cap "high" per workspace rule).
2. Read the supplement of 2608.16253 (Prop. S10, Tables S32-S34, Sec. K) and Messing SI Sec. J (allocation details), then fill the equations folder.
3. Systematic search: judge calibration, position-bias symmetrisation, adaptive judge ensembles (Dadkhahi 2025, PGED, TrustJudge), generalisability theory, optimal experimental design, Bradley-Terry; fetch Norman et al. 2026 and Gao et al. 2026.
4. Implement B-Messing (D-study design chooser) and B-Cyclic, and a **label-aware bias term**, as comparators.

## Correction to the earlier smoke result
The synthetic "M-aware" policy used variance components that are invariant to the reference sign (verified numerically: identical with and without labels). It is therefore a variance-only per-item D-study greedy, i.e. a Messing-style comparator, not C5. Its small edge over the factorial design (e.g. 0.798 vs 0.781 at budget 6, no shared bias; synthetic) says nothing about C5.

## Independent review outcome (2026-12-02): see review-stage/AUTO_REVIEW.md
Verdict: **pivot to diagnostic**; C5 only proceeds if a real-panel check passes. The reviewer found errors in this dossier: C3 overstated as 'directly contradicted' (Messing's MMLU run has no judge; its Arena +5.5 pp is not budget-matched), Prop. S10 misattributed as variance-adaptive, 2608.16253 M.7 already selects designs against gold-labelled dev data, and six-plus missed neighbours (AM-PPI 2605.08429, Lee et al. NeurIPS 2026, Zhu et al. 2608.19802, 2506.07949, DIAL 2609.31215, Norman 2606.19544). Updated ratings: C1 Established; C2 Established; C3 Established in principle; C4 Established; C5 Incremental at best; C6 Established as principle; C7 Incremental. Reviewer-reported items are unverified until I re-check them against the papers.

## Update after fetching the reviewer's missed papers (abstract-level read only)
- Per-instance adaptive repetition across candidate orderings already exists (Vardasbi et al., 2507.17788: 81% fewer calls at preserved accuracy). The order/repeat half of C5 is therefore not new.
- Biased LLM proxy + selectively acquired human audits + joint allocation of configuration evaluations and audits, with theory, exists (Ao et al., 2601.21471v2). Judge/slice routing from a small labelled set exists (2608.19802). Position-debiased calibration to limited human comparisons exists (DIAL 2609.31215).
- C5 is now **Incremental at best**; C6 is Established (Norman 2606.19544, Khosravi & Huo 2608.29560, CyclicJudge). Only the combination (order, rubric and judge interventions, per-pair accuracy, fixed human-label budget) is unclaimed, and that is unverified.
- Not yet read beyond abstracts: all of papers/summaries/reviewer_flagged_neighbours.md. A full read of Ao et al., 2608.19802, DIAL and 2507.17788 is required before the dossier is final. Lee et al. (NeurIPS 2026) still unlocated.

## Final status after full reads and the DIAL-v1 test (2026-12-02)
Full reads (Ao, Zhu, Vardasbi, DIAL) found that each ingredient of C5 is published (see papers/summaries/full_reads_ao_zhu_vardasbi.md). On the real DIAL panel, the pre-declared tests failed: anchors did not beat label-free selection and per-item sequential allocation matched a static design (docs/results.md). **C5 is not supported by this first test (not refuted).** C6 (label-free allocators fail under shared bias) is established as a principle and was not observed on this panel, whose consensus is rarely confidently wrong. Each ingredient of C5 has prior work, which is normal; a paper can still rest on the combination plus a clean empirical result, if a better-targeted test (objective labels, repeats, rubrics) shows an effect. Next step is that test.
