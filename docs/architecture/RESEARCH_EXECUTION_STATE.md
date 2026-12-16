# EvidenceLedger Phase 3 — Typed `ResearchExecutionState`

## Schema & Reference-Only Design (`app/research/state.py`)
`ResearchExecutionState` is a Pydantic `StrictModel` (`checkpoint_version: int = 1`) persisted on `research_runs.execution_state` and mirrored into `research_checkpoints`.

### Core Fields
- **Identity & Question**: `run_id`, `owner_user_id`, `original_question`, `sanitized_question` (Presidio-masked).
- **Understanding & Planning**: `domain`, `intent` (9 `ResearchIntent` variants), `constraints` (`ResearchConstraints`), `plan` (`ResearchPlan` with `ResearchDimension` items), `execution_profile` (`quick` | `deep`).
- **References (No Duplicated Full Text)**: `candidate_paper_ids`, `selected_passage_ids`, `evidence_record_ids`.
- **Loop & Coverage**: `search_queries`, `executed_queries`, `current_iteration`, `coverage` (`EvidenceCoverageReport`), `contradictory_findings`, `knowledge_gaps`, `loop_termination_reason`.
- **Governance & Usage**: `tool_records` (`ToolExecutionRecord`), `security_decisions`, `budgets` (`ExecutionBudgets`), `model_usage` (`ModelUsageSummary`), `verification_outcomes` (`ClaimVerificationOutcome`), `repair_attempts`.
- **Durability**: `worker_id`, `lease_expires_at`, `heartbeat_at`, `attempt_count`, `cancellation_requested`, `current_stage`, `final_result_status`.
