# EvidenceLedger Phase 4 — Inference Engineering Architecture

## Central `InferenceGateway` (`backend/app/inference/gateway.py`)
All LLM calls across `synthesis_engine.py`, `query_understanding.py`, `ingestion/extractor.py`, `claim_verifier.py`, and `retrieval/embeddings.py` share a single governed `InferenceGateway` (reusing one `genai.Client` per API key instead of instantiating per-request clients).

### Capabilities
- **Typed Requests & Structured Schemas**: `InferenceRequest` validates `task_type`, `preferred_model`, `temperature`, `max_output_tokens`, `deadline_sec`, and `priority` (`interactive` | `background`); `generate_structured()` validates responses against Pydantic `response_schema`.
- **Priority & Concurrency Scheduling**: Separate `asyncio.Semaphore` pools prioritize interactive research requests (`max_concurrent=6`) over background extraction/indexing (`max_concurrent=3`).
- **Security & Privacy Enforcement**: `SecretRedactor.redact()` executes on both `system_instruction` and `prompt` before any external Gemini API call.
- **Usage Accounting**: Records provider-reported `prompt_token_count`, `candidates_token_count`, `cached_content_token_count`, `model_used`, `fallback_used`, `attempts`, `latency_ms`, and `estimated_cost_usd`.

## Hosted Inference Boundaries
EvidenceLedger uses hosted Gemini APIs (`gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.5-flash`, `gemini-embedding-001`). Speculative decoding, PagedAttention, GPU KV-cache management, continuous batching, and tensor parallelism are managed by the hosted provider; EvidenceLedger controls routing, context assembly, token budgets, caching, scheduling, and fallback resilience.
