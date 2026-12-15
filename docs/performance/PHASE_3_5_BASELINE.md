# EvidenceLedger — Phase 3.5 Baseline (`main` @ `0846b93`)

## Live Docker Baseline Profile
Measured inside `evidenceledger-backend-1` against MongoDB, ClamAV, Pinecone, and Gemini prior to Phase 3.5 optimisations:

| Benchmark Query | Profile | Ack | Status | Total Latency | Prompt / Output / Total Tokens | Provider Failures |
|---|---|---:|---|---:|---:|---|
| `"What is PagedAttention?"` | `quick` | 6.1 ms | `completed` | **16.64 s** | 4,126 / 1,477 / **5,603** | `[]` |
| `"How does speculative decoding affect LLM inference latency?"` | `quick` | 9.4 ms | `partially_completed` | **70.94 s** | 3,573 / 1,459 / **5,032** | `['semantic_scholar: rate_limiting']` |
| `"How does speculative decoding affect LLM inference latency and throughput?"` | `deep` | 19.9 ms | `partially_completed` | **15.90 s** | 4,808 / 1,983 / **6,791** | `['semantic_scholar: rate_limiting', 'europe_pmc: network_timeout']` |

## Identified Root Causes
1. **58.84 s Literature Search Hang (`QUICK_SPEC_WARM`)**: `literature/providers/base.py` slept `min(10.0, Retry-After)` up to 3 retries per query variant on HTTP `429` from Semantic Scholar (`+0.12 s -> +58.96 s`), while `local_papers` regex failed on the 6-word query string.
2. **8.69 s Wasted PDF Downloads on Simple Quick Queries (`QUICK_PAGEDATTENTION`)**: `retrieving_documents` attempted slow external PDF downloads (`0` chunks created) for simple `quick` explanations (`+0.41 s -> +9.10 s`).
3. **Excessive Simple Context Tokens (`5,603` tokens)**: `Quick` simple queries retrieved `16` passages and allocated `6,000` context tokens (`4,126` prompt tokens).
4. **Over-Strict `partially_completed` Classification**: Any single non-critical provider rate-limit marked the entire run `partially_completed` even when `15–25` papers, `10` verified citations, and sufficient coverage succeeded.
5. **Bypassed `ResearchToolRegistry`**: `orchestrator.py` logged `ToolExecutionRecord` manually without routing calls through `ResearchToolRegistry.invoke()`.
6. **Weak Deterministic Claim Checks**: `claim_verifier.py` did not reject negation flips, unit mismatches (`2.1 ms` vs `2.1x`), or unsupported universal generalisations.
7. **Broken Remote `security-ci.yml`**: `aquasecurity/trivy-action@0.30.0` failed remotely in `5s–7s` because the upstream tag is `v0.36.0` (SHA-pinned).
