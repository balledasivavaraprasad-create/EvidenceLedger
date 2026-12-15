# EvidenceLedger Phase 3 — Durable Execution & Restart Recovery

## MongoDB-Backed Worker Architecture (`app/research/durable_worker.py`, `app/repositories/workspaces.py`)
- **Decoupled from HTTP/SSE Connections**: `POST /api/v1/research/runs` persists the `ResearchRunDocument` (`status="queued"`) with initial `ResearchExecutionState` and wakes `DurableResearchWorker.notify()`. Browser refreshes or SSE disconnects (`GET /api/v1/research/runs/{run_id}/stream` with `Last-Event-ID`) do not interrupt execution.
- **Atomic Claiming & Leases**:
  - `claim_next_run()` uses MongoDB `find_one_and_update` to atomically claim queued or expired-lease non-terminal runs (`attempt_count < 3`), setting `worker_id`, `lease_expires_at` (`+30s`), `heartbeat_at`, and incrementing `attempt_count`.
  - Active runs renew their lease every `8s` via `renew_lease(run_id, worker_id=...)`.
- **Crash & Container-Restart Recovery**:
  - On FastAPI startup, `DurableResearchWorker.start()` runs `reclaim_stale_runs(max_attempts=3)` to clear expired leases for retryable runs and fail exhausted runs (`attempt_count >= 3`).
  - `UnifiedResearchOrchestrator` restores `ResearchExecutionState` from `run.execution_state` (`checkpoint_version`, `candidate_paper_ids`, `executed_queries`) to avoid duplicating already-completed discovery.
- **Live Verification**: Restarting `evidenceledger-backend-1` (`docker restart`, `0.98 s`) mid-run reclaimed and drove an interrupted run to completion (`attempts=2`, `checkpoints=6`).
