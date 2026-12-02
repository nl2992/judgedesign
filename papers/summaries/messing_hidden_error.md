# Hidden Measurement Error in LLM Pipelines (Messing; arXiv 2604.11581v8; NeurIPS 2026)
Full main text read for Sections 1, 3.3, 4.2, 6; Sections 4.1, 4.3-4.5 and the SI appendix (online, not fetched) NOT read.

## Problem and estimand
"Total evaluation error" (TEE): variance of an estimated benchmark/grand mean accounting for item, prompt variant, replication, judge model, temperature and interactions (Eq. 3). Random facets shrink by averaging; model/temperature are fixed effects.

## Method
Mixed-effects (REML via lmer) G-study on a small crossed pilot; **D-study projection** of the variance of the grand mean under a proposed design (N', V', R', M); choose the design (items vs prompt variants vs replicates vs judges) minimising projected SE per cost. Cost-efficiency frontier over 360 candidate designs (AILuminate, Sec. 4.1, Fig. 3b). Monte Carlo: correct top-1 intervention identified in 100% of simulations under the default DGP (Sec. 3.3).

## Results
- Naive SEs 53-70% smaller than TEE-corrected on safety/ideology applications (abstract).
- MMLU (Sec. 4.2): allocating calls among items/prompts/replications with a D-study roughly halves RMSE vs the answer key at equal budget; naive (V=1,R=3) is 1.6-2.4x worse than TEE; items explain 72.2% of variance, prompt terms 2.7%.
- Chatbot Arena: +5.5 pp per-match agreement with human voters; naive 95% CI coverage falls as n grows, TEE coverage holds.

## Overlap with JudgeDesign (VERY HIGH)
Same decision problem class: choose among measurement interventions (items, prompts, replications, judges, temperature) under a call budget, evaluated against an external answer key and human votes. Differences to check: (i) design-level, non-sequential plan chosen from a pilot; (ii) target is a benchmark-level mean, not per-pair verdict accuracy; (iii) variance-based, with judge/temperature fixed effects treated as design sensitivity; (iv) no per-item adaptivity, no anchor budget.

## Limitations stated (Sec. 6)
Pilot results depend on which prompts/judges are in the pilot; generalisation limited to the constructs studied (toxicity example). Details of the remaining limitations not read.

## What would demonstrate complementary novelty
Per-pair (not benchmark-mean) accuracy; per-item sequential allocation; bias against a reference (shared judge bias), which variance-only D-studies cannot detect.
