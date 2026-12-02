# Protocol DIAL-v1 (frozen before any analysis of the DIAL panel; hash in decision_log.md)
Amendment A1 (still before any analysis): P6 threshold rule corrected from 'smallest m' to 'largest m' (logic error: calls increase with m).

**Status: exploratory real-data check of the review's two-part test.** The DIAL panel is public and its judge/human outputs have not been analysed by us. It was chosen *because* it supports judge-and-order choices, so results are labelled "single-dataset exploratory", never confirmatory.

## Data
`data/raw/dial/mt_bench` at Hugging Face revision 425d3151 (data card licence cc-by-nc-4.0; research use only). MT-Bench turn 1, 1,199 records over 80 questions (`question_id`), human label = majority over annotators in {model_a, model_b, tie} (A 432 / B 410 / tie 357). 22 judges x 2 display orders, temperature 0, one prompt, no repeats, no rubric variants: **this dataset cannot test repeat or rubric interventions.** Estimand: agreement with the *human majority preference* (not objective correctness).
Missing or invalid cells (about 2.3% of record x judge x order): contribute no vote but still count as a spent call when requested.

## Unit and splits
Independent unit = **question** (records share a question across many model pairs). 100 random question-level 40/40 splits (dev/test) with fixed seeds 0..99. Anchors = 150 records sampled from dev questions (primary); every anchor-using policy gets exactly these labelled records, label-free policies get none. Test = all records of the 40 test questions. Nothing is tuned on test.

## Interventions (cells)
A cell = (judge, order) = 44 cells. Cost = 1 call per cell (primary). Secondary: measured provider cost and latency weights from `usage`, `cost`, `latency_seconds`.

## Policies at budget b average calls per record (primary b = 4; also b = 2, 8)
Vote aggregation: each returned cell votes one-hot over {A, B, tie} (canonical verdict); argmax; ties in the vote broken toward `tie`.
- **P0** best single judge (by anchor accuracy), original order only (1 call; reference line).
- **P1** best-by-anchor judge in both orders (2 calls; order reversal).
- **P2** label-free cyclic panel: record i uses judges (i+k) mod 22 for k = 0..b/2-1, both orders (CyclicJudge-style; balanced, no labels).
- **P3** anchor-selected static design: greedy forward selection of b cells maximising ensemble accuracy on the anchors.
- **P4** label-free variance/consistency design: top b/2 judges by order-consistency (agreement of their two orders) on unlabelled dev records, both orders (Messing/second-order-style label-free criterion).
- **P5** anchor-trained stacker: multinomial logistic regression (L2, C = 1) on the vote features of P3's b cells, trained on the anchors.
- **P6 (candidate)** per-item sequential: cells in P3's greedy order; query the first two, then keep adding the next cell while the vote margin (top minus second count) is below m, up to 2b cells; m is the **largest** value of m in {0,1,2,...} whose mean calls on the anchors is <= b (calls increase with m). Actual test mean calls are reported and P6 is compared with static designs at ceil(mean calls).

## Endpoints
Primary: 3-way accuracy vs the human majority label over all test records. Secondary: accuracy on non-tie human labels; macro-F1; calibration not assessed.
Aggregation: per question, average the paired per-record correctness difference over the repetitions in which the question was in the test half; **cluster bootstrap over the 80 questions** (10,000 resamples) for 95% CIs.

## Pre-declared decision rules (b = 4; Holm correction over the two tests)
- **Test (i):** best of {P3, P5} minus best of {P2, P4} >= **2.0 pp** with lower 95% CI bound >= 0 -> anchor-based selection has value beyond label-free designs; otherwise anchor information is not worth its cost here.
- **Test (ii):** P6 minus best of {P3, P5} >= **2.0 pp** with lower CI bound >= 0 at no more than +0.25 mean calls -> per-item sequential adds value; if |difference| < 1.0 pp with both CI bounds inside +/-1.0 pp, report equivalence; otherwise inconclusive.
- Outcome mapping (from the independent review): (i) true and (ii) false -> publish diagnostic; both false -> stop the method claim; both true -> a method claim is conditionally alive and needs confirmation on another dataset (PandaLM, Chatbot Arena subset) and with repeats/rubrics from our own calls.
- Sensitivity (secondary, no decision weight): b = 2, 8; anchors n = 30, 75, 300; cost-weighted budget; PandaLM as a second dataset (post hoc if used).

## Limits to state in any write-up
Single prompt, temperature 0, no repeats/rubrics; human majority label of an MT-Bench subset with 30% ties; 80 questions; judges are the DIAL panel (several are small open-weight models); the panel was designed for position-effect research; stacker and P6 hyperparameters are fixed above.
