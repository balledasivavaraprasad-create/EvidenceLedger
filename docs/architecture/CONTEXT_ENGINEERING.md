# EvidenceLedger Phase 3 — Context Engineering & Token Budgets

## `ContextAssembler` & `TokenBudgetManager` (`app/research/context_assembler.py`)
- **Trust Boundary Isolation**: Trusted system instructions and security policies are strictly separated from untrusted retrieved passages wrapped in `<untrusted_source_document>` via `sanitize_untrusted_text_block`.
- **Evidence Selection (`select_passages`)**:
  - Prioritizes `results`/`evaluation`/`experiments`/`table` sections and `full_text` evidence over generic introductory abstracts.
  - Removes near-duplicate passages (`Jaccard >= 0.82`) and caps per-paper concentration (`2` for `quick`, `3` for `deep`) when multiple papers exist.
- **Qualifier-Safe Compression (`_compress_passage_text`)**:
  - Scores sentences by quantitative/qualifier density (numbers, units, confidence intervals, sample sizes, negations) so empirical sentences are retained over generic background text when truncating to `max_per_passage_tokens`.
- **Token Budget Allocation (`TokenBudgetManager`)**:
  - `Quick`: `6,000` max context tokens (`1,200` output reserve).
  - `Deep`: `12,000` max context tokens (`1,800` output reserve).
  - Records exact Gemini `usage_metadata.prompt_token_count` / `candidates_token_count` when available (`tokens_measured=True`), falling back to `estimate_tokens` otherwise.
