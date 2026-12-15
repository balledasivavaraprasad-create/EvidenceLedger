# EvidenceLedger V2 — Hybrid Retrieval & Pinecone Architecture

## 1. Provisioned Infrastructure & Configuration

- **Pinecone Dense Index**: `evidenceledger-dense-v1` (`aws` / `us-east-1` Serverless, `768` dimensions, `cosine` metric, `gemini-embedding-001` with `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY`)
- **Pinecone Sparse Index**: `evidenceledger-sparse-v1` (`aws` / `us-east-1` Serverless, `dotproduct` metric, `vector_type="sparse"`, `pinecone-sparse-english-v0`)
- **Canonical MongoDB Store**: `papers` (`256`), `paper_access_rights` (`256`), `vector_index_state`, `document_chunks`
- **Current Indexed Corpus**: `141` permitted scientific papers (`115` restricted/abstract-absent skipped, `0` failed, `141` dense & sparse vectors verified visible in `public-corpus`).
- **Environment Activation**: `ENABLE_PINECONE=true` in local `backend/.env`; `ENABLE_PINECONE=false` remains the safe default in `Settings` and `backend/.env.example` so production activation is independently configurable.

---

## 2. Adaptive Retrieval Router & Conditional Reranking

Instead of blindly invoking dense + sparse + BM25 + cross-encoder reranking on every query, `HybridRetriever` routes deterministically (`app/retrieval/router.py`, zero LLM calls):

| Query Type / Profile | Route Strategy | Backends Executed | Reranking (`bge-reranker-v2-m3`) |
|---|---|---|---|
| Exact DOI / PMID / PMCID / arXiv ID | `identifier_lookup` | Local BM25 / MongoDB | Skipped |
| Short / acronym / quoted (`<=4` tokens or `>=2` acronyms, `quick`) | `lexical` | BM25 + Pinecone Sparse | Conditional (high ambiguity only) |
| Conceptual / general (`quick`) | `dense` | Pinecone Dense + BM25 (`1.5 : 0.6` RRF) | Skipped unless high ambiguity + complex |
| Multi-concept / comparative / `deep` profile | `hybrid` | Pinecone Dense + Sparse + BM25 (`1.5 : 0.4 : 0.6` RRF) | Executed on bounded shortlist (`<=20`) |

---

## 3. Resumable, Idempotent Indexing & Security

- **Resumable Backfill (`VectorIndexingService`)**: Tracks `status` (`pending | indexed | skipped_restricted | revoked | failed`), `chunk_hashes`, and `embedding_model_version` in MongoDB `vector_index_state`. Unchanged papers are skipped (`skipped_unchanged`), rate-limited items (`429`) are isolated and cleanly resumed on retry, and visibility is verified via `fetch_ids` polling.
- **Automatic Indexing**: `FulltextRetrievalService` automatically triggers `VectorIndexingService.index_paper` when permitted full-text chunks are persisted, and `UnifiedResearchOrchestrator` schedules background indexing for newly discovered permitted papers without blocking the query critical path.
- **Security Controls**:
  - Server-controlled namespaces (`public-corpus`, `user-{owner_user_id}`); frontend namespace parameters are never trusted.
  - Rights-gated indexing (`is_indexing_permitted`): never indexes retracted papers or `restricted` / `denied` content; full-text chunks require explicit `tdm_permitted == "allowed"` and `storage_permitted == "allowed"`.
  - Retraction & deletion propagation (`delete_by_paper` handles Pinecone 404 `Namespace not found` cleanly).
  - Every Pinecone hit is revalidated against MongoDB `papers` (`_hits_to_passages`) before entering synthesis context so stale or retracted vectors are rejected.
