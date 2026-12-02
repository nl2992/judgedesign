# Decision log
- 2026-12-02: repo scaffolded; papers fetched and title-checked (papers/extract_report.csv).
- 2026-12-02: no independent reviewer (ARIS/HKUSTDial/Codex) has been run on NOVELTY_DOSSIER.md. Statuses below are my own critical read and must not be presented as independent.

## Kill criteria
Discontinue the method claim if: reversal/rubric/judge interventions show no difference in external validity on real pilot data; or the balanced factorial (B5) matches the allocator within noise; or gains vanish on held-out prompts/judges; or the second-order-response-law allocator (B8) is not beaten.

## 2026-12-02 Phase 0 literature review (closest papers)
- Read 2608.16253 (main text), Messing 2604.11581 (key sections), abstracts of Saha, CyclicJudge, Design Choices, JudgeSense. See papers/summaries/ and papers/comparison_matrix.csv.
- Finding: Messing (NeurIPS 2026) already allocates budget across items/prompts/replications/judges via pilot D-study, evaluated against an answer key and human votes. Broad claim C3 is contradicted; narrowed to C5 (per-item sequential, anchor-estimated bias, fixed human-label budget). See NOVELTY_DOSSIER.md.
- Finding: the earlier smoke allocator is label-free (variance-only); relabelled as a Messing-style comparator, not the candidate.
- **Revised go/no-go for the pilot (additions):** (a) a real 30-pair panel must show that between-intervention differences in *bias against the reference* are comparable to or larger than variance differences; (b) B-Messing and B-Cyclic must be implemented before any claim; (c) C5 must beat B-Messing, B-Cyclic and the balanced factorial at equal queries and equal human-label budget on held-out prompts and judges.
- **Revised kill:** if B-Messing/B-Cyclic match C5 on the 30-pair panel, or judge-family bias vs reference is small relative to variance, stop the method claim; reassess a diagnostic paper (shared-bias failure of variance-only allocators, C6) only if substantial.

## 2026-12-02 Independent review result
Verdict pivot-to-diagnostic (review-stage/AUTO_REVIEW.md). Reviewer was a fresh Claude subagent at 'high' effort: independent of my reasoning, not of my model family. Supersedes the earlier go/no-go for C5. New gate before ANY LLM calls: (1) fetch and read the missed neighbours (AM-PPI, Lee et al., Zhu et al., 2506.07949, DIAL, Norman); (2) rewrite the go/no-go with numeric thresholds, an equivalence margin and a power calculation; (3) implement an anchor-trained stacker, B-Messing, B-Cyclic and an item-adaptive-only ablation; (4) rebuild the synthetic generator with reference-correlated intervention bias; (5) split by prompt/question. Then the reviewer's two-part real-panel experiment decides method vs diagnostic vs stop.

## 2026-12-02 Missed papers fetched
19 papers fetched (18 first try, Norman needed v1 URL); identities checked via first-page text, except that titles for 2608.29560 and 2601.21471 differ from the reviewer's description (see summaries). Abstract-level read only. Recommendation strengthened: do not build a method around C5; the live option is a diagnostic/empirical paper on shared-bias failure of variance-based allocators using a real dense panel (DIAL's 410K-judgment resource is a candidate, licence unchecked).

## 2026-12-02 Full reads done; DIAL protocol frozen
Full reads of Ao et al., Zhu et al., Vardasbi et al. and DIAL recorded in papers/summaries/. DIAL data downloaded (small, gitignored) at revision 425d3151: MT-Bench 1,199 records / 80 questions / 22 judges x 2 orders / human majority labels, no repeats or rubrics. Protocol docs/protocol_dial_v1.md frozen BEFORE analysis; sha256 prefix 37e9a44a4d8613d5. Analysis result will be appended below without editing the protocol.

Amendment A1 to protocol_dial_v1 before any analysis: P6 'smallest m' -> 'largest m' (logic error). New sha256 prefix 64d01ba2c85ee6c4. The earlier hash 37e9a44a4d8613d5 is superseded.

## 2026-12-02 DIAL-v1 result and decision
Both pre-declared tests failed (see docs/results.md): anchor-based selection did not beat label-free selection (-0.55 pp [-2.02, +0.94]); per-item sequential was equivalent to the static anchor design (+0.24 pp [-0.36, +0.84]) and a 2-call design already reaches the plateau. Per the frozen mapping this is the 'both false' outcome: **C5 is not supported by this test. That is not a refutation**: the panel covers only judge/order choices at one prompt and temperature 0, so the repeat and rubric interventions, objective-correctness labels, and settings with real shared judge error remain untested. The diagnostic alternative (shared-bias failure of label-free allocators) is not supported on this panel: confident consensus rarely contradicts a non-tie human label (0.9% at >=90% agreement). Remaining caveats that prevent a stronger statement: single prompt, temperature 0, no repeats/rubrics, 80 questions, human-majority labels with 30% ties, one dataset. **Not done and not justified now:** the 5,400-call pilot, a PandaLM/Arena replication (cheap, same data release; optional), and own-call repeats/rubrics.
Status: JudgeDesign is **paused pending a better-targeted test**, not killed. Next test (cheap, preferred): a JudgeBench-style objective-correctness panel with our own calls (repeats and rubric variants included), where the plateau cannot be blamed on tie-heavy human labels. Try it before writing the idea off. Possible cheap follow-up: a JudgeBench check needs new judge calls and a ledger entry.
