# EvidenceLedger — Phase 3.5 Verification & 20-Question Evaluation

## 1:1 Before-and-After Comparison (Live Docker)

| Query | Baseline Latency / Tokens / Status | Optimised Latency / Tokens / Status |
|---|---|---|
| `QUICK_PAGEDATTENTION` | 16.64 s / 5,603 tok / `completed` | **14.20 s** / **2,744 tok (-51.0%)** / `completed` |
| `QUICK_SPEC_WARM` | 70.94 s / 5,032 tok / `partially_completed` | **20.75 s (-70.7%)** / **4,228 tok (-16.0%)** / `completed` |
| `DEEP_SPEC` | 15.90 s / 6,791 tok / `partially_completed` | **22.23 s** / **7,191 tok** / **`completed`** |

## 20-Question Controlled Live Evaluation (`n = 20`)
Tested across simple explanations (`3`), exact paper lookups (`2`), CS (`5`), biomedical (`3`), comparative (`3`), interdisciplinary (`2`), and insufficient-evidence (`2`):
- **API Ack p50**: **4.0 ms**
- **First Progress Event p50**: **0.85 s** (`< 1 s` target met)
- **All Runs Latency**: `p50 = 16.05 s`, `p95 = 51.81 s` (fastest lookup: `5.66 s`)
- **Quick Research Latency**: `p50 = 16.29 s`, `p95 = 51.81 s`
- **Average Tokens (successful Gemini runs)**: **3,824.4 tokens**
- **Completion Breakdown**: **11 `completed`**, **9 `partially_completed`** (of which `6` were caused by upstream Gemini `503 ServerError` triggering graceful citation-preserving fallback with `0` crashes), **0 `failed`**.
- **Container Resource Footprint**: `backend` `1.18% CPU / 503.9 MiB`, `clamav` `0.01% CPU / 1012 MiB`, `mongodb` `1.02% CPU / 183.6 MiB`.

## Gap vs Initial Latency Target (Honest Attribution)
- Warm Quick Research `p50` is **16.29 s** (vs 3–8 s target). Profiling proves this is dominated by external Gemini synthesis (`~4–12 s`) and external literature discovery on cold topics (`10–35 s` when `< 5` local papers exist), while application-controlled overhead (API ack `4.0 ms`, security rails `< 9 ms`, coverage/verification `< 1 ms`) is negligible.

## `orjson 3.13.0` Advisory Assessment
- `PYSEC-2026-4403..4406` affect transitive `orjson 3.13.0` pulled by `pinecone 11.0.0`. `3.13.0` is the latest PyPI release (`uv lock --upgrade-package orjson --dry-run` shows no newer version). Exposure is limited to `pinecone` SDK responses (no untrusted user JSON is parsed with `orjson`). Remains tracked openly without suppression.
