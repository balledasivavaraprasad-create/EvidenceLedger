# EvidenceLedger — Phase 5 Memory Benchmarks

## 1. Deterministic Routing & Orchestrator Micro-Benchmarks

Measured in-process (`backend/.venv`, Python 3.13) with `MemoryRouter` (100 routed queries) and `MemoryOrchestrator` (30 iterations each):

| Operation | p50 (ms) | p95 (ms) | p99 (ms) | Notes |
| --- | --- | --- | --- | --- |
| `MemoryRouter.route()` | `0.0013` | `0.0023` | `0.0084` | Deterministic regex; `0` LLM calls |
| `MemoryOrchestrator.retrieve_for_query()` (`skipped_by_router`) | `0.0041` | `0.0065` | `0.0105` | Standalone factual queries bypass DB & Mem0 |
| `MemoryOrchestrator.retrieve_for_query()` (stubbed Mem0 + security sanitization) | `1.215` | `1.4079` | `1.4343` | Includes Presidio/SecretRedactor sanitization |

## 2. Live Docker Endpoint Latency (`http://127.0.0.1:8100`)

Measured inside `evidenceledger-backend-1` against live `evidenceledger-mongodb-1`:

- `GET /api/v1/memories/search` (hit 1, MongoDB fallback after Mem0 `ValueError` safeguard): `reported_ms = 8.64 ms`, `endpoint_ms = 14.2 ms`.
- `GET /api/v1/memories/search` (hit 2, warm): `reported_ms = 4.97 ms`, `endpoint_ms = 8.8 ms`.
- `DELETE /api/v1/memories` (clear 3 records): `200 OK`.

## 3. Target Compliance

- **No-memory path overhead:** `< 0.02 ms` p99 (`0.0105 ms` measured), zero LLM calls.
- **Retrieved memory overhead:** `< 15 ms` endpoint latency on MongoDB fallback (`< 300 ms` target met).
- **Cold Mem0 note:** On the initial `POST /api/v1/memories` call against live Pinecone + Gemini, `Mem0MemoryProvider.add_memory` hit the `2.5s` `memory_provider_timeout_sec` (`TimeoutError`) and degraded cleanly without failing the MongoDB write.
