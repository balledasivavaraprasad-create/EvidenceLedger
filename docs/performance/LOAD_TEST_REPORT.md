# EvidenceLedger — Concurrent Workload & Load Test Report (Phase 6D)

## 1. Test Environment & Scope

- **Target:** Live `evidenceledger-backend-1` (`FastAPI` + `evidenceledger-mongodb-1`) on `http://127.0.0.1:8100`.
- **Workload Mix:** Authenticated `GET /api/v1/health/ready`, `GET /api/v1/research/runs`, and `GET /api/v1/memories` across `1`, `5`, `10`, and `25` concurrent users (avoiding external LLM quota exhaustion during high-volume concurrency stress).
- **Separate Live LLM Run:** Executed independently (`POST /api/v1/research/runs` for `"What is PagedAttention?"`).

## 2. Measured Concurrency Results

| Concurrency | Requests | Errors | Throughput (RPS) | p50 (ms) | p95 (ms) | p99 (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| `1` user | `3` | `0` | `114.3` | `4.72` | `18.85` | `18.85` |
| `5` users | `15` | `0` | `835.2` | `5.54` | `7.13` | `7.13` |
| `10` users | `30` | `0` | `777.8` | `10.02` | `22.22` | `22.31` |
| `25` users | `75` | `0` | `1012.9` | `24.04` | `30.64` | `34.45` |

## 3. Resource Utilization (`docker stats --no-stream`)

| Container | CPU % | Memory Usage / Limit |
| --- | --- | --- |
| `evidenceledger-backend-1` | `0.69%` | `419.2 MiB / 7.75 GiB` |
| `evidenceledger-mongodb-1` | `1.27%` | `166.8 MiB / 7.75 GiB` |
| `evidenceledger-clamav-1` | `0.00%` | `1010 MiB / 7.75 GiB` |
