# EvidenceLedger Phase 4 — Multi-Layer Caching Architecture

## `VersionedResearchCache` (`backend/app/inference/cache.py`)
- **Cache Keys**: SHA-256 over `(layer, owner_scope, schema_version, policy_version, model_version, query/parts)`.
- **Ownership Isolation**: `owner_scope` (`public-corpus` or `user-{id}`) is verified on lookup; mismatched scopes return cache miss without evicting valid entries of other owners.
- **Stampede Protection**: `get_or_compute()` coalesces concurrent identical in-flight requests via `asyncio.Future` + `asyncio.shield()`.
- **Bounded Memory**: `OrderedDict` LRU (`max_size=256` for retrieval, `512` for `EmbeddingService` dense/sparse caches) prevents unbounded RSS growth.
- **Invalidation on Retraction & Rights Changes**: `VectorIndexingService.revoke_or_delete_paper()` and non-permitted rights gates invoke `get_retrieval_cache().invalidate_paper(paper_id)` immediately.
- **Provider Context Caching & Semantic Answer Caching**:
  - `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` support `createCachedContent`, but typical Quick/Deep EvidenceLedger prompts (`1,289–6,968` tokens) are below provider minimum cached-context thresholds (`32k` tokens) and vary per query, so explicit provider context caching is not used.
  - Full-answer semantic caching remains **disabled** (`semantic_answer_cache_enabled=False`) to prevent serving answers across incompatible experimental conditions or populations.
