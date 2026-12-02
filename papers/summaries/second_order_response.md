# Second-Order Response Laws for LLM Judges (arXiv 2608.16253v3, ICLR 2027 submission; stat.AP)
Authors: Feng, Meng, Qu, Zhang, Liu, Wu. Status: under review. Full text read: Sections 1-7 (main text); supplement (Sections A-M, Tables S1-S63, Propositions S6-S10) only grepped, NOT read. Locations are paper sections/tables; page numbers not recorded.

## Problem and estimand
Per-item distribution over verdicts Z in {CAND1, CAND2, TIE, invalid}. Second-order response law = distribution of P_X(c)=P(Z=c|prompt X) across prompts. Estimands: U_prompt, U_order, U_int, U_call (Eq. 2); U_total = sum (Prop. 1, Eq. 3). Objective is measurement of judge variability and its link to decision quality, not allocation.

## Method
Crossed prompt x order, R>=2 independent calls per cell. Distinct-call (U-statistic) correction removes plug-in bias (K-1)U_call/(2KR) (Eq. 5-6, classical trace-mean-square correction). Theorem 1 (Sec. 2): unbiasedness, Var bound, distribution-free test, matching lower bound. Power example: (N,K,R)=(40,48,4) detects prompt dispersion >= .0226 with 95% power.

## Experiments
>1M judgments, six judges, three benchmarks (LLMBar, JudgeBench, RewardBench 2). Zero-effect control (Sec. 3): Qwen R=2 estimate .0406 -> -.0053. Matched panel N=50,K=6,R=4 reverses Qwen3.6-vs-Gemma-3 ranking (.02512/.01931 -> .00521/.01774). Cooling (Sec. 4): Qwen prompt estimate x4.79 (call-level interval 3.3 to 8.5). Tie-rule interaction 9.84 pp [1.68, 18.01] (Table 2). Examples shift dependence to position; thinking raises call variation (.01302 -> .09277, Sec. 6).

## Overlap with JudgeDesign (HIGH)
- Crossed prompt-by-order decomposition: established here (do not claim).
- Design comparison: Eq. 12, R_E - R_D = K/(4(K-1)) (U_int - U_prompt); Props. S6-S7: equal-budget designs comparable from one call per cell.
- **Allocation:** Prop. S10 gives an oracle continuous allocation of budget between items and repeats for a fixed target (Sec. 6, Conclusion). Table 3 (E9): strategy (one call vs voting) chosen from measurement calls beats the alternative by +5.89 pp [4.48, 7.30] on 120 unseen items (five pre-specified settings); +.88 pp vs always one call over all eight (post hoc).
- Decision/gold alignment is analysed (Eq. 9 Brier = vector risk + gold alignment error): agreement with gold is distinguished from consistency.

## Limitations stated (Sec. 7)
Independent categorical calls, fixed prompts; future work: generated prompts, dependent calls, continuous scores, human review of prompt meaning, **"allocate calls based on the observed variation"** and more precise intervention/design differences. Concurrent-work risk: the authors flag the same direction.

## What would demonstrate complementary novelty
Different objective (accuracy against an external label with a fixed human-label budget), interventions beyond prompt/order/repeat (judge family, rubric semantics), and a regime where their variance-based criteria cannot see error (shared judge bias).
