# EvidenceLedger Phase 3 — Bounded Loop Engineering

## Profiles & Iterative Flow (`app/research/planner.py`, `app/research/coverage.py`, `app/research/orchestrator.py`)
- **Simple vs Multi-Dimension Planning**:
  - `exact_paper_lookup` and `concept_explanation` with `<= 1` metric and no comparator produce `complexity="simple"` (`1` dimension, `requires_multi_iteration=False`).
  - Comparative/quantitative/deep queries produce targeted `ResearchDimension` items without extra LLM calls.
- **Bounded Execution Budgets (`ExecutionBudgets`)**:
  - **Quick Research**: `max_iterations=1`, `max_model_calls=4`, `max_provider_calls=4`, `max_fulltext_downloads=2`, `max_context_tokens=6000`.
  - **Deep Research**: `max_iterations=3`, `max_model_calls=8`, `max_provider_calls=8`, `max_fulltext_downloads=6`, `max_context_tokens=12000`.
- **Explicit Stop Conditions (`loop_termination_reason`)**:
  - `coverage_sufficient` (all required dimensions covered with diversity & directness).
  - `quick_profile_single_pass` / `max_iterations_reached` / `iteration_budget_exhausted`.
  - `no_novel_refinement_queries` (normalized query deduplication prevents repeating equivalent searches).
  - `user_cancelled` / `security_policy_blocked` / `all_providers_failed`.
