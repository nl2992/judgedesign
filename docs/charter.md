# Charter
Under a fixed evaluation budget, which measurement intervention (repeat, reverse order, switch rubric, switch judge, acquire a reference label) most improves *external* reference accuracy?

## Estimands
External reference prediction accuracy (or proper score) per response pair, kept separate for human-preference labels (HelpSteer2-Preference) and objective correctness (JudgeBench). Human-label budget is held fixed across methods.

## Theory / formal statements
Not a theorem paper. Variance components (item, prompt, order, judge, interactions) via a crossed model are established and must not be claimed. The candidate allocator is a plug-in rule: choose the intervention minimising predicted variance of the item mean under dev-estimated components (cost-equal here), with item-adaptive extras. Shared judge bias cannot be removed by any such allocation (tested): agreement is not correctness.
