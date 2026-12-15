# EvidenceLedger — Governed Memory Engineering Architecture (Phase 5)

## 1. Baseline Memory Audit

Before introducing Mem0 or any new memory abstraction, we audited the existing EvidenceLedger architecture (at `main` commit `3926066`) and mapped what is already implemented:

| Existing Component | Location | Current Responsibility |
| --- | --- | --- |
| `ResearchExecutionState` | `backend/app/research/state.py` | Per-run working state: `ExecutionBudgets`, `ResearchPlan`, `ToolExecutionRecord`, `EvidenceCoverageReport`, `ModelUsageSummary`, `ClaimVerificationOutcome`. |
| `DurableResearchWorker` & `WorkspaceRepository` | `backend/app/research/durable_worker.py`, `backend/app/repositories/workspaces.py` | Durable execution lifecycle (`claim_next_run`, `renew_lease`, `save_checkpoint`, `request_cancellation`, `reclaim_stale_runs`) with `expected_worker_id` fencing. |
| `research_checkpoints` & `research_runs` | MongoDB collections (`backend/app/repositories/indexes.py`) | Checkpoint persistence (`run_id`, `checkpoint_version`) and research run history (`owner_user_id`, `created_at`). |
| `research_searches` | MongoDB collection (`backend/app/repositories/indexes.py`) | Search history with `owner_user_id`, `cache_key`, and TTL `expires_at`. |
| `papers`, `source_artifacts`, `document_chunks`, `evidence_records`, `paper_access_rights` | MongoDB + Pinecone (`evidenceledger-dense-v1`, `evidenceledger-sparse-v1`) | Authoritative scientific corpus, rights metadata, extracted claims, and hybrid dense/sparse vectors (`public-corpus` and `user-{id}` namespaces). |
| `ContextAssembler` & `TokenBudgetManager` | `backend/app/research/context_assembler.py` | Token-budgeted prompt assembly with `sanitize_untrusted_text_block` isolation for untrusted text. |
| `VersionedResearchCache` | `backend/app/inference/cache.py` | Owner-scoped LRU cache (`max_size=256`) with `singleflight` stampede protection and `invalidate_paper()`. |
| `InferenceGateway` | `backend/app/inference/gateway.py` | Central Gemini gateway (`gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.5-flash`) with per-model circuit breakers and `SecretRedactor`. |
| Security & Privacy Controls | `backend/app/security/` (`guardrails.py`, `privacy.py`, `secrets.py`, `policy.py`) | NeMo Guardrails Colang runtime, Microsoft Presidio PII analyzer/anonymizer, `SecretRedactor`, and ClamAV document scanning. |

## 2. Nine Logical Memory Responsibilities

These nine responsibilities are logical boundaries, **not** nine separate databases:

1. **Working memory** → Existing `ResearchExecutionState` and `research_checkpoints` in MongoDB. No duplicate store.
2. **Conversational memory** → Existing `research_runs` / project session thread and bounded turn context inside `ContextAssembler`.
3. **Episodic memory** → Existing `research_runs` and `research_searches` in MongoDB, plus opt-in Mem0 research continuity summaries (`research_history`) linking back to `source_run_id` / `project_id`.
4. **Semantic memory** → Existing scientific corpus (`papers`, `document_chunks`, `evidence_records` in MongoDB + Pinecone `evidenceledger-dense-v1` / `evidenceledger-sparse-v1`) for scientific facts, plus user-scoped Mem0 `saved_notes` for user-authored research notes (never treated as scientific proof).
5. **Preference memory** → MongoDB `memories` collection (`MemoryRecordDocument`, authoritative) + Mem0 semantic index (`personal_preferences`), written **only** on explicit user request/consent.
6. **Evidence memory** → Existing `evidence_records`, `papers`, and `paper_access_rights` in MongoDB and Pinecone. **Never** migrated into Mem0.
7. **Procedural memory** → Existing deterministic `ResearchPlan`, `ResearchToolRegistry`, `AdaptiveRetrievalRouter`, and `MemoryRouter` rules in code (versioned and testable, not unverified LLM self-modification).
8. **Audit memory** → Existing `research_checkpoints`, `extraction_runs`, `literature_ingestion_jobs`, and memory mutation audit fields (`created_at`, `updated_at`, `source_run_id`, `consent_source`, `deleted_at`) in MongoDB.
9. **Cache memory** → Existing `VersionedResearchCache` (`owner_scope`-isolated) and `research_searches` TTL cache.

## 3. Mem0 Integration & Boundaries

- **Package:** `mem0ai==2.2.1` configured with:
  - `llm`: `gemini` (`gemini-3.5-flash-lite`) via existing `GEMINI_API_KEY` (no OpenAI dependency).
  - `embedder`: `gemini` (`gemini-embedding-001`, `embedding_dims=768`) matching our Pinecone dense index dimension.
  - `vector_store`: `pinecone` (`evidenceledger-dense-v1`) under a dedicated isolated namespace (`mem0-personal-memory`), completely separated from `public-corpus` and `user-{id}` evidence namespaces.
- **Authoritative Source of Truth:** MongoDB `memories` collection (`MemoryRepository`) is authoritative for ownership, consent, retention, soft/hard deletion, and preference supersession. Mem0 provides semantic indexing/retrieval when `ENABLE_MEMORY=true` and degrades gracefully when disabled or unavailable.
- **Zero-Silent-Write Policy:** Persistent personal memory is written **only** when explicitly requested or approved by the user (explicit API/UI action or explicit `"remember ..."` / `"save preference ..."` intent with consent).
- **Untrusted Context Isolation:** Retrieved memories are injected into `ContextAssembler` inside an explicitly delimited `UNTRUSTED_USER_MEMORY` block with lower priority than scientific evidence and system/security policies.
