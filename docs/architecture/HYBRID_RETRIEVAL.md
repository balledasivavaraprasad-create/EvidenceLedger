# EvidenceLedger V2 — Hybrid Retrieval & Pinecone Architecture

## 1. Overview

EvidenceLedger separates **canonical scientific truth** (MongoDB) from **derived retrieval indexes** (Pinecone):

- **MongoDB (Canonical Source of Truth)**: Stores papers (`papers`), coordinate-anchored full-text chunks (`document_chunks`), access rights (`paper_access_rights`), research runs (`research_runs`), and citation provenance.
- **Pinecone (Derived Vector Indexes, `ENABLE_PINECONE`)**: Stores dense semantic vectors (`evidenceledger-dense`, cosine, `768` dimensions via `gemini-embedding-001`) and learned sparse lexical vectors (`evidenceledger-sparse`, dot-product via `pinecone-sparse-english-v0`).
- **Local BM25 (`LocalPassageRetriever`)**: Executes deterministic lexical scoring (`~0.3ms` p50) over MongoDB `document_chunks` and abstracts as both a hybrid signal and a zero-dependency fallback.

---

## 2. Architecture & Data Flow

```
Query + Concepts
   │
   ├──► [1] Local BM25 (MongoDB document_chunks + abstracts)
   ├──► [2] Pinecone Dense (gemini-embedding-001, 768d, RETRIEVAL_QUERY)   [when ENABLE_PINECONE=true]
   └──► [3] Pinecone Sparse (pinecone-sparse-english-v0, input_type=query) [when ENABLE_PINECONE=true]
          │
          ▼  (Concurrent asyncio.gather; any single backend failure degrades cleanly)
   Reciprocal Rank Fusion (rrf_k=60, dense=1.0, sparse=1.0, bm25=0.75)
          │
          ▼  (MongoDB authority revalidation: filter retracted / revoked papers)
   Cross-Encoder Reranking (bge-reranker-v2-m3 on bounded shortlist <= 20)
          │
          ▼
   Diversity-Aware Selection (max_per_paper=3, final_top_k=10)
```

---

## 3. Scientific Chunking (`app/retrieval/chunking.py`)

- **Structure Preservation**: Preserves `Abstract`, `Introduction`, `Methods`, `Results`, `Discussion`, `Limitations`, `Conclusion`, `Tables`, `Captions`, and page references.
- **Tables & Captions**: Kept intact (never split mid-row).
- **Long Sections**: Split on sentence boundaries (`target_tokens=450`, `overlap_tokens=64`) with shared deterministic `parent_chunk_id` so retrieval can expand to parent context.
- **Deterministic IDs**: `sha256(f"{paper_id}|{document_version}|{chunk_index}|{content_hash}")[:32]`.

---

## 4. Security Boundaries & Failure Modes

- **Server-Controlled Namespaces**: `resolve_server_namespace` maps public OA corpora to `public-corpus` and private user corpora to `user-{owner_user_id}`. Frontend-supplied namespaces are never accepted.
- **Rights Enforcement**: `PineconeAdapter.upsert_chunks` raises `PermissionError` if `embedding_allowed=False`.
- **MongoDB Revalidation**: Every Pinecone hit is revalidated against MongoDB `papers` before entering synthesis context so retracted or access-revoked papers are excluded even if index deletion lags.
- **Default Safe Mode**: `ENABLE_PINECONE=false` by default in `.env.example` and `Settings` so no paid Pinecone indexes are provisioned without explicit opt-in; when `ENABLE_PINECONE=true`, startup validates all required Pinecone/embedding settings.
