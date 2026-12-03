# Independent adversarial review of NOVELTY_DOSSIER.md (2026-12-02)

**Reviewer:** fresh zero-context Claude subagent, effort "high", with file and web access. It is independent of my reasoning but **not a different model family**. Its findings are *reviewer-reported*: I have not yet re-checked each quote or each cited paper. Papers it fetched (abstract only) are not in `papers/` yet.

## Verdict: PIVOT TO DIAGNOSTIC. C5 as a method claim does not proceed unless the check below passes.

## Corrections to my dossier (reviewer-reported)
- Messing's MMLU run has **no judge** (Sec 4.2), so it does not test judge allocation. Its Arena +5.5 pp compares a ~15-cell TEE average with a single judge-prompt cell, so it is not budget-matched allocation. C3 "Directly contradicted" is too strong; it is "Established in principle, evidence gap uncertain".
- Prop. S10 in 2608.16253 is uniform items-vs-repeats splitting, not variance-adaptive. Only Saha is adaptive. My C2 attribution was wrong.
- 2608.16253 Sec. 6 / M.7 already selects designs against **gold labels from development data** (Table 3, +5.89 pp). I omitted that.
- 2608.16253 Sec. 7 says only "allocate calls based on the observed variation": it does not name external labels or a human-label budget. My "future work" claim was overstated.
- Norman et al. 2026 ("Reliability without Validity", arXiv 2606.19544) directly supports C6's empirical point; I had left it unfetched.
- CyclicJudge's own limitations name human-reference calibration as complementary work.

## Missed prior work (reviewer-reported; FETCHED = abstract read by reviewer)
1. Brawand et al., Active Multiple-Prediction-Powered Inference, arXiv 2605.08429 (FETCHED): per-instance routing, gold-label sampling, bias correction under one budget. Closest to C5.
2. Lee et al., Instance-Optimal Estimation with Multiple LLM Judges on a Budget, NeurIPS 2026 (FETCHED): adaptive judge/pair allocation on HelpSteer2; assumes unbiased judges.
3. Zhu, Xie, Rao, Stopping and Routing LLM Judge Panels, arXiv 2608.19802 (FETCHED): anchor-estimated judge roles, routing and stopping.
4. Angelopoulos et al., Cost-Optimal Active AI Model Evaluation, arXiv 2506.07949 (FETCHED).
5. arXiv 2601.21471 (FETCHED; title ambiguity noted by reviewer: later version titled "Designing Service Systems from Textual Evidence"); duplicate 2603.10400 withdrawn.
6. Ye, Lyu, Tao, Allocating Human Oversight in AI-Enabled Analytics, arXiv 2604.12497 (FETCHED).
7. Cai et al., DIAL, arXiv 2609.31215 (FETCHED): position-debiased judges with adaptive human calibration.
8. Lail & Markham, arXiv 2604.13717 (FETCHED): variance-based escalation on RewardBench 2, dominated by ensembling.
9-14 (SNIPPET only): 2601.05420, 2511.21140, 2403.03208, 2408.15204, 2601.20251, 2608.29560, 2407.18370, 2512.21326, 2507.17788.
15. arXiv 2609.38860, "Optimal Design for Active Preference Learning with Biased LLM Judges": **UNVERIFIED**.

## Design attacks (reviewer-reported)
- Anchors of 30-150 cannot estimate item-conditional bias; what is learnable is intervention-level accuracy, i.e. static selection. Strongest baseline: an anchor-trained stacker over all cells.
- Split by prompt/question, not pair (HelpSteer2 and JudgeBench have several pairs per prompt). Small local models may have seen the benchmarks.
- Equal queries is not equal cost; sweep the human-to-LLM cost ratio.
- Go/no-go has no thresholds or equivalence margin; a 30-pair panel gives about +/-9 pp SE.
- Synthetic smoke cannot test C5: shared bias is mean-zero item noise independent of the reference; no intervention has bias vs the reference; position bias cancels by construction under reversal; B1/B3/B4 use order 0 only; B1 re-reads the same two draws; `run_aware` bundles item adaptivity with intervention choice without ablation; `dev_stats` is label-invariant and noise-biased.

## Minimum experiment that would change the verdict
Real dense panel (~300 pairs x order x rubric x judge x replicates), split by prompt, equal calls and equal anchor count, paired CIs:
(i) the best anchor-selected intervention set beats the best variance-only (Messing/Cyclic) design by >= 2 pp; and
(ii) a per-item policy beats both that static design and an anchor-trained stacker by >= 2 pp.
(i) holds, (ii) fails: publish the diagnostic. Both fail: stop.

## Claim ratings (reviewer)
C1 Established. C2 Established (misattributed). C3 Established in principle. C4 Established. C5 Incremental at best; novel only as an unverified combination. C6 Established as principle, incremental as empirical result. C7 Incremental.


---
# ARIS auto-review-loop: JudgeDesign JB-v3 protocol (2026-12-02)

## Round 1
- Reviewer: Codex `gpt-6.1-terra`, medium effort, read-only, inline bundle (protocol, jb.py, synthetic sim JSONs, v2 review tail). Tone instruction: constructive, benefit of the doubt on negative results.
- Score: 6/10. Verdict: almost. Stop condition met (score >= 6 and verdict almost); round 2 not needed.
- Full raw response: `review-stage/JB_V3_REVIEW_terra_medium.md`.
- Key points: power of 60 to 64% is a limitation not a defect; conditional sample-split estimand is defensible. Defects: P6 comparator integer/matching rule; S0/S1 never run at the actual 100/427 split; bootstrap p-value and target population unspecified; requested cells vs actual calls; edge cases (P0/P4 wording, 2b > 12, infeasible m); outcome wording (DIAL agreement, family-wise futility); runner not built.
- Actions taken (text/code only, no runs): protocol wording fixes, per-backend caps sum to 8,240, DIAL agreement removed, P4 no-data score -1, ranking capped at 12. Unit tests 6 pass. New section 14 lists items still open before freeze.
- Not done: 100/427 S0/S1 simulation, bootstrap specification, N=427 power table, runner dry-run.
- Reviewer backend: codex (CLI), not independent-family attested beyond model name.

## Round 2
- Reviewer: Codex gpt-6.1-terra, medium. Score 7.5/10, verdict almost (file: JB_V3_REVIEW_R2_terra_medium.md). Max rounds reached (2); stop condition also met.
- Fixes applied: conditional cross-tab recomputed (S1 105/121, S2 204/231; reviewer's ~88% estimate confirmed), power wording corrected, test (ii) made descriptive, P6 cap, blinding/replacement/population statements (protocol 14.4).
- Remaining before freeze: runner and synthetic dry-run, D1/D3/D4/D6, edge-case tests, section 12 consistency.
