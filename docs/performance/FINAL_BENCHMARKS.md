# EvidenceLedger — End-to-End Performance Benchmarks (Phase 6D)

## 1. Live Quick Research Benchmark (`evidenceledger-backend-1`)

- **Question:** `"What is PagedAttention?"` (`execution_profile="quick"`, warm indexed evidence):
  - **API Acknowledgement:** `22.8 ms`
  - **First Meaningful Stage Event:** `540.5 ms` (`< 1s` target met)
  - **Total End-to-End Completion:** `3.11 s` (within `3–8 s` warm Quick Research target)
  - **Terminal Status:** `completed` (`citations=3`, `ai_synthesis_available=True`)

## 2. Phase Comparison (Observed Baselines)

| Metric | Phase 3.5 | Phase 4 | Phase 6 (Current Live Run) |
| --- | --- | --- | --- |
| API Acknowledgement | `4 ms` (p50) | `4 ms` (p50) | `22.8 ms` (live HTTP) |
| First Progress Event | `0.85 s` (p50) | `0.85 s` (p50) | `0.54 s` (`540.5 ms`) |
| Quick Research Total | `16.29 s` (p50) | `—` | `3.11 s` (warm indexed run) |
| Backend Memory | `503.9 MiB` | `503.9 MiB` | `419.2 MiB` |

## 3. Durable Execution & Failure Recovery Verification

- Verified via `tests/unit/test_durable_worker.py` (`3/3` passed):
  - Atomic run claiming prevents duplicate worker execution.
  - Expired leases are reclaimed cleanly (`reclaim_stale_runs`).
  - Stale worker fencing (`expected_worker_id`) prevents an interrupted worker from overwriting a newer result.
  - Checkpointing and user cancellation (`cancel_requested`) persist across restarts.
- External service outage fallbacks verified: Mem0 -> MongoDB fallback (`< 15 ms`), Pinecone unavailable -> local BM25, ClamAV fail-closed for untrusted uploads.
