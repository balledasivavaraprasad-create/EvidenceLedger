# EvidenceLedger — Phase 4 Baseline (`main` @ `4e253b4`)

## Phase 3.5 Starting Baseline (20-Question Evaluation)
- **API Ack p50**: `4.0 ms`
- **First Progress Event p50**: `0.85 s`
- **Quick Research p50 / p95**: `16.29 s` / `51.81 s`
- **Overall Research p50 / p95**: `16.05 s` / `51.81 s`
- **Full Completion Rate**: `55%` (`11/20` completed, `9/20` partially_completed; `6/9` due to Gemini HTTP `503`)
- **Average Tokens**: `3,824.4` tokens
- **Backend Memory (`evidenceledger-backend-1`)**: `503.9 MiB`
- **Backend Tests**: `90/90` passed

## Identified Gaps Before Phase 4
1. No central `InferenceGateway`, per-model circuit breakers, or fallback routing (`gemini-3.5-flash-lite` 503s caused 30% of runs to degrade).
2. Unbounded in-memory caches and per-call `genai.Client(...)` instantiation increased backend RSS to `503.9 MiB`.
3. No bounded versioned retrieval cache with stampede coalescing or retraction invalidation.
4. Background Pinecone indexing fired up to `15` concurrent embed requests per run, risking Gemini Free Tier `100 req/min` `429` throttling.
5. Claim verification lacked selective batched semantic entailment (`apply_selective_semantic_verification`).
