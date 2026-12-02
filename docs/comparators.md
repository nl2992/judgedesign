# Comparator registry

B0 single call, B1 repeat, B2 reversal, B3 prompt ensemble, B4 judge ensemble, B5 factorial, B6 Neyman/variance allocation, B7 budgeted allocator (PMLR v300), B8 second-order-diagnostic allocation, B9 regularised anchor calibration, B10 literature debiasing. Implemented (synthetic panel): B0-B6-style, M-aware. TODO: B7-B10 from the papers.

Parity rule: every comparator gets equivalent inference, token, supervision and calibration budget. Distinguish exact reproduction from adapted implementation. No comparator has been reproduced yet.

Updated 2026-12-02: add B-Messing (D-study design chooser, REML crossed components, projections over N,V,R,M) and B-Cyclic (round-robin judge assignment) as mandatory. B7 = Saha ROBIN/ROBIN-HOOD (official code: UNVERIFIED, not located). B8 = second-order response-law diagnostics incl. Prop. S10 allocation (code: 'will release', UNVERIFIED).
