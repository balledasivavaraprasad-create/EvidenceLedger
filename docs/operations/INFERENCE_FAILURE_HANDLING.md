# EvidenceLedger Phase 4 — Inference Failure Handling & Recovery

## Failure Modes & Mitigations
- **Gemini HTTP `503` / `429`**: `InferenceGateway` trips a per-model `_ModelCircuit` (`cooldown_sec=20.0` after 2 consecutive failures) and immediately routes to the next live-verified fallback model (`gemini-3.5-flash-lite` -> `gemini-3.1-flash-lite` -> `gemini-3.5-flash`), avoiding retry storms.
- **Gemini Free Tier Embedding Quota (`100 req/min`)**: Background Pinecone indexing is skipped for `quick` + `simple` queries and capped to `3` (`quick`) / `6` (`deep`) papers per run.
- **Total Gemini Unavailability**: `synthesize_and_verify()` returns `partially_completed` (`ai_synthesis_available=False`) preserving all retrieved canonical citations.
- **Durable Worker Fencing (`app/repositories/workspaces.py`)**: `update_run_for_owner(..., expected_worker_id=...)` and `save_checkpoint()` enforce `worker_id` ownership so stale workers whose leases expired cannot overwrite newer worker state.
- **Non-Idempotent External Calls**: External literature search and Gemini calls are not globally exactly-once across a hard process kill mid-HTTP-call; checkpoints ensure completed discovery/retrieval stages are not repeated on recovery.
