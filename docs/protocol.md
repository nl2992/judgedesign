# Protocol (DRAFT, not frozen)
Phases: 0 literature/novelty/data/hardware; 1 minimal implementation + cheap pilot; 2 strongest-baseline reproduction + dev; 3 refinement only if the pilot shows a problem; 4 frozen confirmatory run; 5 manuscript and adversarial review.
Before confirmatory: declare primary/secondary hypotheses, primary metric, test, effect size, multiplicity correction, dev/calibration/test partitions, handling of invalid outputs, go/no-go. Nothing is frozen yet.
Pilot: 30-pair factorial panel first (latency + evaluator validation), then 150 pairs x 3 rubrics x 2 orders x 3 judges x 2 reps = 5,400 calls, short verdict outputs, local small models (cached: Phi-4-mini, Qwen3-1.7B, Qwen2.5-3B).
