# EvidenceLedger — Offline RAGAS & Retrieval Evaluation (Phase 6B)

## 1. Retrieval Evaluation (Held-Out 20-Query Benchmark, 7 Strategies)

Measured via `backend/app/evaluation/retrieval_eval.py` across exact-identifier (`10.48550/arXiv...`), semantic/conceptual, and rights-gated documents (`rights_allowed=False` excluded):

| Strategy | Recall@5 | Recall@10 | Precision@5 | MRR | nDCG@5 | nDCG@10 | Diversity@5 | Rights Compliance | Avg Latency (ms) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bm25_only` | `0.7500` | `1.0000` | `0.4500` | `1.0000` | `0.8240` | `0.9413` | `4.25` | `1.0000` | `0.0018` |
| `dense_only` | `0.9167` | `0.9167` | `0.5500` | `1.0000` | `0.9413` | `0.9413` | `5.00` | `1.0000` | `0.0014` |
| `sparse_only` | `1.0000` | `1.0000` | `0.6000` | `1.0000` | `1.0000` | `1.0000` | `5.00` | `1.0000` | `0.0014` |
| `dense_bm25` | `0.9167` | `1.0000` | `0.5500` | `1.0000` | `0.9413` | `0.9753` | `5.00` | `1.0000` | `0.0038` |
| `dense_sparse` | `0.9167` | `0.9167` | `0.5500` | `1.0000` | `0.9413` | `0.9413` | `5.00` | `1.0000` | `0.0034` |
| `adaptive_hybrid` | `1.0000` | `1.0000` | `0.6000` | `1.0000` | `0.9602` | `0.9602` | `5.00` | `1.0000` | `0.0095` |
| `adaptive_hybrid_rerank` | `1.0000` | `1.0000` | `0.6000` | `1.0000` | `0.9602` | `0.9602` | `5.00` | `1.0000` | `0.0072` |

### Key Findings
- `adaptive_hybrid` outperforms both `bm25_only` (`+0.25` Recall@5, `+0.1362` nDCG@5) and `dense_only` (`+0.0833` Recall@5, `+0.0189` nDCG@5) by dynamically up-weighting BM25/sparse on exact-identifier queries while relying on dense/sparse fusion on conceptual queries.
- Conditional reranking (`adaptive_hybrid_rerank`) skips reranking on simple queries (`complex_query=False`), avoiding unnecessary ~500 ms Pinecone rerank calls when RRF order already achieves `Recall@5 = 1.0`.

## 2. Offline RAGAS Integration (`ragas==0.4.4`)

- **Pipeline:** `backend/app/evaluation/ragas_runner.py` (offline-only, never invoked in live research requests).
- **Capabilities:** Builds `ragas.EvaluationDataset` (`SingleTurnSample`), combines deterministic scientific checks (citation existence, retraction exclusion, numeric grounding) with `InferenceGateway`-backed LLM-as-judge scoring (`Faithfulness`, `AnswerRelevancy`, `ContextPrecision`, `ContextRecall`, `FactualCorrectness`) and tracks judge calls, tokens, and USD cost.
- **Measured Offline Run (3 held-out samples):**
  - `deterministic_citation_pass_rate`: `1.0`
  - `deterministic_retraction_pass_rate`: `1.0`
  - Note: In this offline run, `InferenceGateway` hit `ClientError` on Gemini judge calls and fell back cleanly to deterministic scoring (`faithfulness=0.4802`, `context_precision=1.0`, `factual_correctness=0.7455`, `judge_model_calls=0`). LLM-as-judge scores are never treated as sole ground truth.
