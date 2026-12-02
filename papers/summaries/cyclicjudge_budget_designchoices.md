# Three further close papers (abstracts and introductions read; methods/experiments only partly)

## CyclicJudge: Mitigating Judge Bias Efficiently (Zhu, Tieleman, Bukhtiyarov, Chen; arXiv 2603.01865v3)
- Variance decomposition into scenario, generation, judge, residual (generalizability theory). Judge main effect is significant (ANOVA, Sec. 4.2): systematic judge bias does not average out with more scenarios or generations.
- Result (Sec. 3.3): for a fixed judge panel and judge-call budget, **round-robin assignment of judges to scenarios is optimal**; it cancels average additive judge offsets at the cost of one judge. Evaluated on MT-Bench and MindEval (Sec. 4.4-4.5). Reference = mean score of a diverse K-judge panel, **not a human or objective label**.
- Overlap: "switch judge" intervention and why repeats cannot fix judge bias. Established. Not read: Sec. 4 numbers.

## LLM-as-Judge on a Budget (Saha, Wagde, Kveton; AISTATS 2026, PMLR v300)
- Fixed budget B across K prompt-response pairs; minimise worst-case score-estimation error max_i |s_i - s_hat_i|; variance-adaptive bandit allocation (ROBIN, ROBIN-HOOD), error O~(sqrt(sum sigma_i^2 / B)) (abstract). Experiments on HelpSteer2 attributes (complexity, correctness, verbosity), two LLM judges (Llama-3.1-8B-Instruct, GPT-4.1 nano), 30 ratings per pair; e.g. Llama complexity error 0.385 (50k uniform) vs 0.314 (ROBIN) (table, Sec. 5).
- Intervention space = repeat of one judge on one prompt. Target = the judge's own mean score, not an external label.
- Overlap: variance-adaptive allocation, established. This is B7.

## How Much Do LLM-as-a-Judge Design Choices Matter? (Vaugrante, Hagendorff; arXiv 2610.05094v1)
- Empirical comparison of prompt designs, rating scales, 10 reasoning models on sentiment/toxicity rating (>500 items/category, human ground truth) and binary accuracy classification (n=600). Model identity is the dominant variance source; scale changes shift bias up to 0.93 points; detailed prompts cut leniency 28.9 pp; lower reasoning effort affects neither accuracy nor leniency.
- Relevance: motivates that interventions differ in effect (judge switch >> reasoning effort). No allocation method.

## JudgeSense (Bellibatlu, Raff, Zhang; arXiv 2604.23478v3)
Prompt-sensitivity benchmark, 880 items x 2 instructions, 25 judges (abstract only). Candidate source of paraphrased rubrics (B-rubrics); not yet inspected.
