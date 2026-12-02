# Agent rules for JudgeDesign (Paper 10)
- Never claim SOTA or novelty beyond NOVELTY_DOSSIER.md. Mark inaccessible facts UNVERIFIED.
- Synthetic smoke results are plumbing checks only; label them SYNTHETIC wherever quoted.
- Split by the independent statistical unit; never tune on untouched test data.
- Reviewer effort max "high"; LLM stages need a hard --max-calls and a ledger entry (see workspace memory rules).
- Keep model inference separate from statistics; cache outputs once, restart-safe.
- Disk is ~8 GB free: no full-precision large model downloads.
