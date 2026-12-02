# Results

Only smoke results exist.

Synthetic dense panel (SMOKE ONLY), 20 seeds x 600 test pairs, no shared judge bias: budget 6 accuracy B0 0.696 (1 call), B1 repeat 0.667, B2 reversal 0.770, B4 judge-ens 0.715, B5 factorial 0.781, **M-aware 0.798 (note: label-free variance-only greedy, see NOVELTY_DOSSIER.md)**; budget 12: B5 0.835 vs M-aware 0.867. With shared bias 1.0 gains shrink (B5 0.746 vs M 0.759 at 12). Repeat baselines only have 2 real draws per cell, so budget-12 repeat numbers are optimistic. The synthetic generator encodes the very effects the allocator exploits, so this is a plumbing check, not evidence.

## Real-data result: DIAL MT-Bench panel, protocol DIAL-v1 (amendment A1), 100 question-level splits, 150 anchors
Exploratory, single dataset. Artifacts: artifacts/tables/dial_v1_primary.json (and dial_v1_smoke.json = 3-split plumbing check run before the full run, results not used to change anything). Accuracy = 3-way agreement with the human-majority label; cluster bootstrap over 80 questions.

| b (calls) | P0 best judge, 1 order | P1 best judge x2 orders | P2 label-free cyclic | P3 anchor greedy | P4 label-free consistency | P5 anchor stacker | P6 sequential (mean calls) |
|---|---|---|---|---|---|---|---|
| 2 | 0.639 | 0.654 | 0.555 | 0.650 | 0.659 | 0.645 | 0.650 (2.00) |
| 4 | 0.639 | 0.654 | 0.596 | 0.649 | 0.654 | 0.646 | 0.651 (2.89) |
| 8 | 0.639 | 0.654 | 0.627 | 0.651 | 0.646 | 0.640 | 0.649 (6.82) |

Pre-declared tests at b = 4 (Holm over two):
- (i) best anchor-based static (P3) minus best label-free (P4): **-0.55 pp [-2.02, +0.94]**, rule not met. Anchor labels did not beat a label-free consistency rule.
- (ii) P6 minus P3: **+0.24 pp [-0.36, +0.84]**, superiority not met; equivalent within +/-1 pp, and P6 used 2.89 calls vs 4. But P1 (2 calls) already reaches 0.654, so a cheaper static design matches it.
- Mapping from the protocol: both tests false -> C5 is **not supported on this dataset**; this is a first, limited test and not a refutation.

Exploratory descriptive check (not pre-declared; whole dataset, labels used descriptively): the 22-judge x 2-order majority gets 63.2% 3-way and 85.0% on non-tie human labels. Human-tie rate 29.8%. Where >= 90% of cells agree (9.2% of records), the consensus matches the human label 95.5% and contradicts a non-tie human label in 0.9% of records; at >= 70% agreement (61.3% of records), 6.1%. Per-cell accuracy ranges 0.358 to 0.658 (median 0.561). The MT-Bench paper reports GPT-4-vs-human agreement of 66% with ties and 85% without, and human-human 81% without ties (Sec. 4.2, Table 5), so ~0.65 3-way looks like the reference/label ceiling, not a judge-bias ceiling.

Consequences: (1) no confident-but-wrong shared-error regime was found in this panel, so the shared-bias diagnostic (C6) has no support here either; (2) extra judges and orders beyond the best judge in both orders buy no accuracy; (3) the data cannot test repeats or rubric changes (temperature 0, one prompt).
