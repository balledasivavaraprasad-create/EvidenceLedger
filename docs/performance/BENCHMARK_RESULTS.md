# EvidenceLedger V2 — Phase 0 & Phase 1 Benchmark Results

## 1. Environment & Models Evaluated

- **Dense Embedding Model**: `gemini-embedding-001` (`output_dimensionality=768`, `task_type=RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY`)
- **Sparse Lexical Model**: `pinecone-sparse-english-v0` (`input_type=passage` / `query`)
- **Cross-Encoder Reranker**: `bge-reranker-v2-m3`
- **Baseline Lexical Retriever**: `LocalPassageRetriever` (BM25 over MongoDB `document_chunks` & abstracts)
- **Evaluation Dataset**: 10 multi-domain scientific queries (`backend/scripts/benchmark_retrieval.py`) spanning LLM inference efficiency (speculative decoding, PagedAttention, FP8, FlashAttention-2, H2O KV compression), biomedical RCT/meta-analysis (exercise & hypertension, including contradictory null findings), engineering (LiFePO4 thermal cooling), and exact arXiv/DOI identifier lookup.

---

## 2. Retrieval Ablation Results (Observed Live)

| Retrieval Strategy | Recall@3 | MRR | nDCG@3 | p50 Latency | p95 Latency |
|---|---:|---:|---:|---:|---:|
| **1. BM25 Baseline** | 1.000 | 1.000 | 0.992 | 0.3 ms | 0.6 ms |
| **2. Dense (`gemini-embedding-001`, 768d)** | 1.000 | 1.000 | 1.000 | 617.6 ms | 925.5 ms |
| **3. Sparse (`pinecone-sparse-english-v0`)** | 1.000 | 1.000 | 0.992 | 538.8 ms | 779.0 ms |
| **4. Hybrid RRF (Dense + Sparse + BM25)** | 1.000 | 1.000 | 1.000 | 780.9 ms | 925.6 ms |
| **5. Hybrid RRF + `bge-reranker-v2-m3`** | 1.000 | 1.000 | 0.992 | 1311.7 ms | 1447.7 ms |

---

## 3. Baseline End-to-End Pipeline Metrics (Pre-Phase 1 Live Runs)

Measured on live Docker backend (`127.0.0.1:8100`) with `gemini-3.5-flash-lite`:

- **CS / Speculative Decoding**: `status=completed`, `10` papers discovered, `9` passages retrieved, `3` claims verified, `4` schema-checked citations, `3823` prompt tokens, `1099` output tokens.
- **Biomedical / Aerobic Exercise & Hypertension**: `status=partially_completed` (partial provider failures surfaced), `23` papers discovered (`2` duplicates suppressed), `12` passages retrieved, `5` claims verified, `6` schema-checked citations, `5976` prompt tokens, `1389` output tokens.

---

## 4. Key Takeaways

1. **Dense & Hybrid RRF** improved ranking quality (`nDCG@3 = 1.000` vs `0.992` for BM25 alone) while keeping median query latency under `800 ms` via concurrent execution.
2. **BM25** (`0.3 ms` p50) provides an effectively zero-latency local baseline and resilient fallback when external vector services are disabled or degraded.
3. **Cross-encoder reranking** adds `~530 ms` p50 latency and should remain bounded (`top_k <= 20`) and configurable (`ENABLE_RERANKING`) so larger noisy shortlists benefit without penalizing small corpora.
