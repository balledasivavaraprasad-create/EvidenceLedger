# EvidenceLedger — Phase 3 Performance Benchmarks

## Live Container End-to-End Runs (`evidenceledger-backend-1`, Pinecone + ClamAV + NeMo + Presidio Active)

| Scenario | Profile | Status | Elapsed | Iterations | Measured Tokens | Citations | Claims Repaired / Removed |
|---|---|---|---:|---:|---:|---:|---:|
| `"What is PagedAttention?"` | `quick` | `completed` | **26.44 s** | 1 (`coverage_sufficient`) | **5,381** (`measured=True`) | 3 | 1 repaired / 0 removed |
| `"How does speculative decoding affect LLM inference latency and throughput?"` | `deep` | `partially_completed` | **12.90 s** | 1 (`coverage_sufficient`) | **6,677** (`measured=True`) | 6 | 0 repaired / 0 removed |
| `"Compare quantization methods INT4 vs FP8 on Llama-3."` | `deep` -> Cancel | `cancelled` (`user_cancelled`) | < 1 s | 0 | — | — | — |

## Deterministic Component Latencies (Held-Out Benchmark)
- `EvidenceCoverageEvaluator.evaluate()`: **0.112 ms**
- `verify_claims_and_repair()` (5 claims, 1 repair, 1 removal): **0.154 ms**
- `POST /api/v1/research/runs` enqueue latency: deterministic `_deterministic_understand` eliminates the `~6.19 s` duplicate Gemini query-understanding call on simple/lookup queries.

## Tracked Upstream Dependency Advisories (`orjson 3.13.0`)
- `pip-audit` reports 4 upstream advisories (`PYSEC-2026-4403..4406`) on transitive `orjson 3.13.0` (pulled by `pinecone 11.0.0`). `uv lock --upgrade-package orjson --dry-run` confirms `3.13.0` is currently the latest PyPI release; EvidenceLedger does not expose raw untrusted JSON parsing directly to `orjson` outside `pinecone` SDK responses.
