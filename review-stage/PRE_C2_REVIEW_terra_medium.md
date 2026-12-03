PROCEED WITH CHANGES

1. **Resolve the protocol deviations before C2.** The state says training-anchor accuracy was computed, while section 6 says accuracy is first computed after C and D finish. Training labels were permitted for policy selection, but that does not itself authorize inspecting per-cell accuracy. Record who saw it, when, and whether it influenced any decisions. There is no evidence here that test labels or outputs were inspected, so this alone does not establish test contamination.

   Stage B also appears to have failed its technical gate: 9 of 100 DeepSeek cells remained missing after retry, exceeding 3%. The protocol says to stop and ask Nige. Document the decision to continue, or the evidence that the gate was actually met. Confirm the outstanding Qwen throughput gate and that D’s units were fixed before any calls.

   The 16,000-token and transport changes have technical rationales, but their timing falls outside section 6’s stated amendment window. Record the deviations, old and new hashes, effective stages, settings and retry rules; verify that the manifest and frozen policy and analysis-code hashes match the intended versions. Keep A/B records and missing picks as specified. State whether any C1 calls used each code version.

2. **Reallocate the backend caps prospectively**, subject to an explicit protocol revision and the required implementation and manifest checks. This addresses retry overhead without increasing the 8,240-attempt total; document the revised per-backend limits, rationale, and unchanged stage caps before C2. Section 14.14 currently says caps cannot be amended, so this is an exception, not an already permitted change. Allowing D to hit the old cap would risk an incomplete repeat panel and trigger the rule against analyzing partial results. If the revision cannot be authorized and recorded, do not silently exceed the old cap.

3. Pre-specify descriptive estimates and unit-bootstrap intervals for:

   - Accuracy of frozen A*, P2 and P4, and both paired differences, including the lower and upper bounds.
   - Per-judge and per-cell accuracy, two-order agreement and position bias; compare the frozen top-four compositions to explain any aggregate difference.
   - Missing-pick rates by cell and policy, plus sensitivity analyses with explicitly specified missing-pick handling; retain the primary handling unchanged.
   - The existing D1 diagnostic and, if D completes, repeat agreement and flip rates by judge, noting Qwen’s deterministic mode.

Label these exploratory, with no decision weight. P6 remains descriptive unless its comparator is validated as specified. Also preserve the protocol’s distinction: the primary p-value tests differences against zero; the 3-point threshold is an additional superiority and futility criterion.