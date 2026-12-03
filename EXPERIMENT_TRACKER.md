# Experiment tracker
| id | description | type | status | artifact |
|---|---|---|---|---|
| S0 | JudgeDesign synthetic panel smoke (CPU). | synthetic/CPU smoke | done | artifacts/tables/ |
| P1 | Pilot (real model outputs) | pilot | NOT STARTED | n/a |

Smoke result: Synthetic dense panel (SMOKE ONLY), 20 seeds x 600 test pairs, no shared judge bias: budget 6 accuracy B0 0.696 (1 call), B1 repeat 0.667, B2 reversal 0.770, B4 judge-ens 0.715, B5 factorial 0.781, **M-aware 0.798**; budget 12: B5 0.835 vs M-aware 0.867. With shared bias 1.0 gains shrink (B5 0.746 vs M 0.759 at 12). Repeat baselines only have 2 real draws per cell, so budget-12 repeat numbers are optimistic. The synthetic generator encodes the very effects the allocator exploits, so this is a plumbing check, not evidence.

Note 2026-12-02: S0's 'M_intervention_aware' is label-free (variance-only D-study greedy); treat it as a Messing-style comparator. No claim from S0.

| D1 | DIAL-v1 real-data test of C5 (CPU, 100 splits, b=2/4/8) | real data, exploratory | done: both tests failed | artifacts/tables/dial_v1_primary.json |
| J1 | JB-v2 JudgeBench objective-label panel with own calls (supersedes JB-v1) | real, LLM | DRAFT protocol v2, not frozen, 0 calls | docs/protocol_judgebench_v2.md |
