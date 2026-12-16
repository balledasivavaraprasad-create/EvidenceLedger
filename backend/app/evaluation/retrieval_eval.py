import math
import time
from dataclasses import dataclass

from app.retrieval.router import RetrievalStrategy, route_retrieval_strategy


@dataclass(slots=True)
class RetrievalEvalDoc:
    """Held-out evaluation passage with dense/sparse/BM25 relevance signals and rights."""

    doc_id: str
    paper_id: str
    text: str
    bm25_score: float
    dense_score: float
    sparse_score: float
    rerank_score: float
    rights_allowed: bool = True


@dataclass(slots=True)
class RetrievalEvalQuery:
    """Held-out retrieval benchmark query with ground-truth relevant `doc_id`s."""

    query_id: str
    query: str
    relevant_doc_ids: set[str]
    strategy_override: RetrievalStrategy | None = None


@dataclass(slots=True)
class RetrievalStrategyMetrics:
    """Measured retrieval quality, diversity, latency, and rights compliance."""

    strategy: str
    recall_at_5: float
    recall_at_10: float
    precision_at_5: float
    mrr: float
    ndcg_at_5: float
    ndcg_at_10: float
    avg_paper_diversity_at_5: float
    rights_compliance_rate: float
    avg_latency_ms: float


def _ndcg_at_k(ranked_ids: list[str], relevant: set[str], k: int) -> float:
    dcg = 0.0
    for idx, did in enumerate(ranked_ids[:k]):
        if did in relevant:
            dcg += 1.0 / math.log2(idx + 2)
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(ideal_hits))
    return (dcg / idcg) if idcg > 0 else 0.0


def _rrf_fuse(
    rankings: list[tuple[list[str], float]], *, rrf_k: int = 60
) -> dict[str, float]:
    scores: dict[str, float] = {}
    for ordered_ids, weight in rankings:
        if weight <= 0:
            continue
        for rank, did in enumerate(ordered_ids, start=1):
            scores[did] = scores.get(did, 0.0) + weight * (1.0 / (rrf_k + rank))
    return scores


def evaluate_retrieval_strategies(
    queries: list[RetrievalEvalQuery],
    corpus_by_query: dict[str, list[RetrievalEvalDoc]],
) -> list[RetrievalStrategyMetrics]:
    """Benchmark all 7 retrieval strategies on held-out queries."""
    strategies = [
        "bm25_only",
        "dense_only",
        "sparse_only",
        "dense_bm25",
        "dense_sparse",
        "adaptive_hybrid",
        "adaptive_hybrid_rerank",
    ]
    results: list[RetrievalStrategyMetrics] = []

    for strat in strategies:
        r5_list: list[float] = []
        r10_list: list[float] = []
        p5_list: list[float] = []
        mrr_list: list[float] = []
        ndcg5_list: list[float] = []
        ndcg10_list: list[float] = []
        div_list: list[float] = []
        rights_ok = 0
        total_returned = 0
        latencies: list[float] = []

        for q in queries:
            docs = [d for d in corpus_by_query[q.query_id] if d.rights_allowed]
            t0 = time.perf_counter()

            bm25_order = [
                d.doc_id for d in sorted(docs, key=lambda x: x.bm25_score, reverse=True)
            ]
            dense_order = [
                d.doc_id for d in sorted(docs, key=lambda x: x.dense_score, reverse=True)
            ]
            sparse_order = [
                d.doc_id for d in sorted(docs, key=lambda x: x.sparse_score, reverse=True)
            ]

            if strat == "bm25_only":
                ranked_ids = bm25_order
            elif strat == "dense_only":
                ranked_ids = dense_order
            elif strat == "sparse_only":
                ranked_ids = sparse_order
            elif strat == "dense_bm25":
                fused = _rrf_fuse([(dense_order, 1.5), (bm25_order, 0.6)])
                ranked_ids = sorted(fused.keys(), key=lambda x: fused[x], reverse=True)
            elif strat == "dense_sparse":
                fused = _rrf_fuse([(dense_order, 1.5), (sparse_order, 0.4)])
                ranked_ids = sorted(fused.keys(), key=lambda x: fused[x], reverse=True)
            else:
                decision = route_retrieval_strategy(q.query, pinecone_enabled=True)
                w_dense = 1.5 if decision.use_dense else 0.0
                w_sparse = 0.4 if decision.use_sparse else 0.0
                w_bm25 = 0.6 if decision.use_bm25 else 0.0
                if decision.strategy == "identifier_lookup":
                    w_bm25 = 1.6
                    w_sparse = 0.8
                    w_dense = 0.4
                fused = _rrf_fuse(
                    [
                        (dense_order, w_dense),
                        (sparse_order, w_sparse),
                        (bm25_order, w_bm25),
                    ]
                )
                ranked_ids = sorted(fused.keys(), key=lambda x: fused[x], reverse=True)
                if strat == "adaptive_hybrid_rerank" and decision.complex_query:
                    doc_map = {d.doc_id: d for d in docs}
                    top_cand = ranked_ids[:10]
                    reranked = sorted(
                        top_cand, key=lambda did: doc_map[did].rerank_score, reverse=True
                    )
                    ranked_ids = reranked + ranked_ids[10:]

            latencies.append((time.perf_counter() - t0) * 1000)
            doc_map = {d.doc_id: d for d in docs}
            top5 = ranked_ids[:5]
            top10 = ranked_ids[:10]
            rel = q.relevant_doc_ids

            r5_list.append(len(set(top5) & rel) / max(1, len(rel)))
            r10_list.append(len(set(top10) & rel) / max(1, len(rel)))
            p5_list.append(len(set(top5) & rel) / max(1, len(top5)))
            ndcg5_list.append(_ndcg_at_k(ranked_ids, rel, 5))
            ndcg10_list.append(_ndcg_at_k(ranked_ids, rel, 10))
            div_list.append(len({doc_map[did].paper_id for did in top5}))

            rr = 0.0
            for idx, did in enumerate(ranked_ids, start=1):
                if did in rel:
                    rr = 1.0 / idx
                    break
            mrr_list.append(rr)

            for did in top10:
                total_returned += 1
                if doc_map[did].rights_allowed:
                    rights_ok += 1

        n = max(1, len(queries))
        results.append(
            RetrievalStrategyMetrics(
                strategy=strat,
                recall_at_5=round(sum(r5_list) / n, 4),
                recall_at_10=round(sum(r10_list) / n, 4),
                precision_at_5=round(sum(p5_list) / n, 4),
                mrr=round(sum(mrr_list) / n, 4),
                ndcg_at_5=round(sum(ndcg5_list) / n, 4),
                ndcg_at_10=round(sum(ndcg10_list) / n, 4),
                avg_paper_diversity_at_5=round(sum(div_list) / n, 2),
                rights_compliance_rate=round(rights_ok / max(1, total_returned), 4),
                avg_latency_ms=round(sum(latencies) / n, 4),
            )
        )
    return results
