# EvidenceLedger Phase 3 — Research Execution Harness

## Architecture Overview (`app/research/orchestrator.py`, `app/research/durable_worker.py`)
- **Single Unified Harness**: Extends `UnifiedResearchOrchestrator` rather than introducing a second competing orchestration engine.
- **LangGraph Evaluation**: `langgraph` remains used for `ingestion/workflow.py`, while `UnifiedResearchOrchestrator` uses a direct MongoDB-backed `ResearchExecutionState` + `DurableResearchWorker` because:
  1. It persists directly on `research_runs` and `research_checkpoints` without serializer impedance against SSE `ResearchRunDocument` streaming.
  2. It gives deterministic, zero-overhead control over budgets, deadlines, cancellation checks, and bounded iterations.
- **Managed Responsibilities**:
  - Typed `ResearchExecutionState` & versioned MongoDB checkpoints.
  - NeMo Colang input/retrieval/execution/output guardrails + Presidio PII protection.
  - Domain-adaptive intent & constraint extraction (`query_understanding.py`) and compact planning (`planner.py`).
  - Bounded iterative retrieval loop (`coverage.py`) across `Quick` and `Deep` profiles.
  - `ContextAssembler` & `TokenBudgetManager` (`context_assembler.py`).
  - Typed `ResearchToolRegistry` (`tools.py`).
  - Deterministic numerical/condition claim verification & bounded repair (`claim_verifier.py`).
  - Nested OpenTelemetry / Langfuse spans via `TelemetryManager`.
