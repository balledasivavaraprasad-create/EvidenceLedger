import asyncio
import logging
import time
from collections import defaultdict
from typing import Any, Literal

from pydantic import Field

from app.core.config import Settings
from app.core.db import MongoDatabaseType
from app.inference.cache import get_retrieval_cache
from app.models.common import StrictModel
from app.models.paper import PaperDocument
from app.research.chunk_retriever import LocalPassageRetriever, RetrievedPassage
from app.retrieval.embeddings import EmbeddingService
from app.retrieval.pinecone_adapter import (
    PineconeAdapter,
    VectorSearchHit,
    resolve_server_namespace,
)
from app.retrieval.router import RetrievalStrategy, route_retrieval_strategy, should_rerank

_LOGGER = logging.getLogger(__name__)


def reciprocal_rank_fusion(
    ranked_lists: list[tuple[str, float, list[RetrievedPassage]]],
    *,
    rrf_k: int = 60,
    top_n: int = 30,
) -> list[RetrievedPassage]:
    """Fuse multiple ranked passage lists via Reciprocal Rank Fusion (RRF).

    Each entry in `ranked_lists` is `(source_name, weight, ordered_passages)`.
    Avoids adding uncalibrated raw similarity scores across dense/sparse/BM25.
    """
    scores: dict[str, float] = defaultdict(float)
    best_passage: dict[str, RetrievedPassage] = {}

    for _name, weight, passages in ranked_lists:
        if weight <= 0.0:
            continue
        for rank, passage in enumerate(passages, start=1):
            pid = passage.passage_id
            scores[pid] += weight / (rrf_k + rank)
            if pid not in best_passage:
                best_passage[pid] = passage

    fused: list[RetrievedPassage] = []
    for pid, rrf_score in sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_n]:
        p = best_passage[pid].model_copy(update={"score": round(rrf_score, 6)})
        fused.append(p)
    return fused


def apply_diversity_cap(
    passages: list[RetrievedPassage],
    *,
    max_per_paper: int = 3,
    final_top_k: int = 10,
) -> list[RetrievedPassage]:
    """Prevent a single paper from dominating the context while preserving top diversity."""
    if not passages:
        return []
    distinct_papers = {p.paper_id for p in passages}
    if len(distinct_papers) <= 1:
        return passages[:final_top_k]

    counts: dict[str, int] = defaultdict(int)
    selected: list[RetrievedPassage] = []
    overflow: list[RetrievedPassage] = []
    for p in passages:
        if counts[p.paper_id] < max_per_paper:
            counts[p.paper_id] += 1
            selected.append(p)
            if len(selected) >= final_top_k:
                return selected
        else:
            overflow.append(p)

    for p in overflow:
        if len(selected) >= final_top_k:
            break
        selected.append(p)
    return selected


class HybridRetrievalResult(StrictModel):
    """Structured output of HybridRetriever including passages and per-stage telemetry."""

    passages: list[RetrievedPassage] = Field(default_factory=list)
    strategy: RetrievalStrategy = "hybrid"
    route_reason: str = ""
    rerank_reason: str = ""
    used_backends: list[str] = Field(default_factory=list)
    degraded_backends: list[str] = Field(default_factory=list)
    reranked: bool = False
    dense_candidates: int = 0
    sparse_candidates: int = 0
    bm25_candidates: int = 0
    fused_candidates: int = 0
    latency_ms: dict[str, float] = Field(default_factory=dict)


class HybridRetriever:
    """Concurrent hybrid retriever combining Pinecone dense, Pinecone sparse, BM25, RRF & rerank."""

    def __init__(
        self,
        *,
        db: MongoDatabaseType,
        settings: Settings,
        embeddings: EmbeddingService | None = None,
        pinecone: PineconeAdapter | None = None,
        bm25: LocalPassageRetriever | None = None,
    ) -> None:
        self._db = db
        self._settings = settings
        self._embeddings = embeddings or EmbeddingService(settings)
        self._pinecone = pinecone or PineconeAdapter(settings)
        self._bm25 = bm25 or LocalPassageRetriever(db)
        self._papers_col = db["papers"]
        self._chunks_col = db["document_chunks"]

    async def _hits_to_passages(
        self,
        hits: list[VectorSearchHit],
        paper_map: dict[str, PaperDocument],
    ) -> list[RetrievedPassage]:
        """Convert Pinecone vector hits to RetrievedPassage after MongoDB authority revalidation."""
        if not hits:
            return []

        chunk_ids = [h.chunk_id for h in hits]
        chunk_docs_list = await self._chunks_col.find({"_id": {"$in": chunk_ids}}).to_list(
            length=len(chunk_ids)
        )
        chunk_doc_map = {str(d["_id"]): d for d in chunk_docs_list}

        # Revalidate any paper_ids not in caller's paper_map directly against MongoDB
        missing_paper_ids = [
            str(h.metadata.get("paper_id") or "")
            for h in hits
            if h.metadata.get("paper_id") and str(h.metadata.get("paper_id")) not in paper_map
        ]
        extra_papers: dict[str, PaperDocument] = {}
        if missing_paper_ids:
            docs = await self._papers_col.find({"_id": {"$in": missing_paper_ids}}).to_list(
                length=len(missing_paper_ids)
            )
            for d in docs:
                p = PaperDocument.model_validate(d)
                if not p.retraction.is_retracted:
                    extra_papers[p.id] = p

        passages: list[RetrievedPassage] = []
        for hit in hits:
            meta = hit.metadata
            pid = str(meta.get("paper_id") or "")
            paper = paper_map.get(pid) or extra_papers.get(pid)
            if paper is None or paper.retraction.is_retracted:
                continue
            chunk_doc = chunk_doc_map.get(hit.chunk_id)
            text = (
                str(chunk_doc.get("text"))
                if chunk_doc and chunk_doc.get("text")
                else str(meta.get("text_preview") or paper.abstract or "")
            ).strip()
            if not text:
                continue
            evidence_type = (
                "abstract"
                if meta.get("evidence_type") == "abstract"
                else "full_text"
            )
            passages.append(
                RetrievedPassage(
                    passage_id=hit.chunk_id,
                    paper_id=pid,
                    paper_title=paper.title,
                    doi=paper.identifiers.doi,
                    pmid=paper.identifiers.pmid,
                    pmcid=paper.identifiers.pmcid,
                    source_url=paper.canonical_url,
                    chunk_id=hit.chunk_id if evidence_type == "full_text" else None,
                    section=str(meta.get("section") or ""),
                    page_number=meta.get("page_number"),
                    evidence_type=evidence_type,
                    text=text,
                    score=hit.score,
                )
            )
        return passages

    async def _rerank(
        self,
        *,
        query: str,
        candidates: list[RetrievedPassage],
        top_n: int,
    ) -> tuple[list[RetrievedPassage], bool]:
        """Rerank bounded shortlist via Pinecone `bge-reranker-v2-m3` with safe fallback."""
        if (
            not self._settings.enable_reranking
            or not self._embeddings._pc  # noqa: SLF001
            or len(candidates) <= 1
        ):
            return candidates[:top_n], False

        pc: Any = self._embeddings._pc  # noqa: SLF001
        docs = [f"{p.paper_title} | {p.section}\n{p.text[:1200]}" for p in candidates]
        try:
            resp = await asyncio.wait_for(
                asyncio.to_thread(
                    pc.inference.rerank,
                    model=self._settings.rerank_model,
                    query=query,
                    documents=docs,
                    top_n=min(top_n, len(candidates)),
                    return_documents=False,
                ),
                timeout=self._settings.http_timeout_sec,
            )
            reranked: list[RetrievedPassage] = []
            for item in getattr(resp, "data", None) or []:
                idx = int(item.index)
                if 0 <= idx < len(candidates):
                    reranked.append(
                        candidates[idx].model_copy(
                            update={"score": round(float(item.score or 0.0), 6)}
                        )
                    )
            return (reranked or candidates[:top_n]), bool(reranked)
        except Exception as exc:
            _LOGGER.warning("Cross-encoder reranking failed, keeping RRF order: %s", exc)
            return candidates[:top_n], False

    async def retrieve(
        self,
        *,
        query: str,
        papers: list[PaperDocument],
        owner_user_id: str | None = None,
        is_public: bool = True,
        final_top_k: int | None = None,
        profile: Literal["quick", "deep"] = "quick",
    ) -> HybridRetrievalResult:
        """Execute adaptive dense/sparse/BM25 retrieval, RRF & conditional rerank."""
        t_start = time.perf_counter()
        target_k = final_top_k or self._settings.retrieval_final_top_k
        paper_map = {p.id: p for p in papers if not p.retraction.is_retracted}
        paper_ids = list(paper_map.keys())
        namespace = resolve_server_namespace(
            is_public=is_public,
            owner_user_id=owner_user_id,
            public_namespace=self._settings.pinecone_public_namespace,
        )
        cache = get_retrieval_cache()
        cache_key = cache.make_key(
            layer="hybrid_retrieval",
            owner_scope=namespace,
            parts=[query.strip().lower(), profile, str(target_k), ",".join(sorted(paper_ids))],
            model_version=self._settings.embedding_model_version,
        )

        async def _compute() -> HybridRetrievalResult:
            return await self._retrieve_uncached(
                query=query,
                paper_map=paper_map,
                paper_ids=paper_ids,
                namespace=namespace,
                target_k=target_k,
                profile=profile,
                t_start=t_start,
            )

        res, _hit = await cache.get_or_compute(
            key=cache_key,
            owner_scope=namespace,
            paper_ids=set(paper_ids),
            compute=_compute,
        )
        return res

    async def _retrieve_uncached(
        self,
        *,
        query: str,
        paper_map: dict[str, PaperDocument],
        paper_ids: list[str],
        namespace: str,
        target_k: int,
        profile: Literal["quick", "deep"],
        t_start: float,
    ) -> HybridRetrievalResult:
        route = route_retrieval_strategy(
            query,
            profile=profile,
            pinecone_enabled=self._pinecone.enabled,
        )

        used_backends: list[str] = []
        degraded_backends: list[str] = []
        latency_ms: dict[str, float] = {}

        async def _run_bm25() -> list[RetrievedPassage]:
            if not route.use_bm25:
                return []
            t0 = time.perf_counter()
            res = await self._bm25.retrieve(
                query=query,
                papers=list(paper_map.values()),
                max_passages=self._settings.retrieval_fusion_top_k,
            )
            latency_ms["bm25"] = round((time.perf_counter() - t0) * 1000, 2)
            return res

        async def _run_dense() -> list[RetrievedPassage]:
            if not (
                route.use_dense and self._pinecone.enabled and self._embeddings.dense_available
            ):
                return []
            t0 = time.perf_counter()
            q_vecs = await self._embeddings.embed_dense([query], task_type="RETRIEVAL_QUERY")
            flt: dict[str, Any] = {"retracted": {"$ne": True}}
            if paper_ids:
                flt["paper_id"] = {"$in": paper_ids}
            top_k = max(5, int(self._settings.retrieval_dense_top_k * route.candidate_multiplier))
            hits = await self._pinecone.query_dense(
                vector=q_vecs[0],
                namespace=namespace,
                top_k=top_k,
                metadata_filter=flt,
            )
            passages = await self._hits_to_passages(hits, paper_map)
            latency_ms["dense"] = round((time.perf_counter() - t0) * 1000, 2)
            return passages

        async def _run_sparse() -> list[RetrievedPassage]:
            if not (
                route.use_sparse and self._pinecone.enabled and self._embeddings.sparse_available
            ):
                return []
            t0 = time.perf_counter()
            s_vecs = await self._embeddings.embed_sparse([query], input_type="query")
            flt: dict[str, Any] = {"retracted": {"$ne": True}}
            if paper_ids:
                flt["paper_id"] = {"$in": paper_ids}
            top_k = max(5, int(self._settings.retrieval_sparse_top_k * route.candidate_multiplier))
            hits = await self._pinecone.query_sparse(
                sparse_vector=s_vecs[0],
                namespace=namespace,
                top_k=top_k,
                metadata_filter=flt,
            )
            passages = await self._hits_to_passages(hits, paper_map)
            latency_ms["sparse"] = round((time.perf_counter() - t0) * 1000, 2)
            return passages

        bm25_res, dense_res, sparse_res = await asyncio.gather(
            _run_bm25(),
            _run_dense(),
            _run_sparse(),
            return_exceptions=True,
        )

        ranked_lists: list[tuple[str, float, list[RetrievedPassage]]] = []
        bm25_passages: list[RetrievedPassage] = []
        dense_passages: list[RetrievedPassage] = []
        sparse_passages: list[RetrievedPassage] = []

        if isinstance(bm25_res, BaseException):
            _LOGGER.warning("BM25 retrieval failed: %s", bm25_res)
            degraded_backends.append("bm25")
        else:
            bm25_passages = bm25_res
            if bm25_passages:
                used_backends.append("bm25")
                ranked_lists.append(("bm25", self._settings.retrieval_bm25_weight, bm25_passages))

        if isinstance(dense_res, BaseException):
            _LOGGER.warning("Pinecone dense retrieval failed: %s", dense_res)
            degraded_backends.append("pinecone_dense")
        elif self._pinecone.enabled:
            dense_passages = dense_res
            if dense_passages:
                used_backends.append("pinecone_dense")
                ranked_lists.append(
                    ("pinecone_dense", self._settings.retrieval_dense_weight, dense_passages)
                )

        if isinstance(sparse_res, BaseException):
            _LOGGER.warning("Pinecone sparse retrieval failed: %s", sparse_res)
            degraded_backends.append("pinecone_sparse")
        elif self._pinecone.enabled:
            sparse_passages = sparse_res
            if sparse_passages:
                used_backends.append("pinecone_sparse")
                ranked_lists.append(
                    ("pinecone_sparse", self._settings.retrieval_sparse_weight, sparse_passages)
                )

        t_fuse = time.perf_counter()
        fused = reciprocal_rank_fusion(
            ranked_lists,
            rrf_k=self._settings.retrieval_rrf_k,
            top_n=self._settings.retrieval_fusion_top_k,
        )
        latency_ms["fusion"] = round((time.perf_counter() - t_fuse) * 1000, 2)

        t_rr = time.perf_counter()
        rerank_shortlist = fused[: self._settings.retrieval_rerank_top_k]
        elapsed_so_far_ms = (time.perf_counter() - t_start) * 1000
        do_rerank, rerank_reason = should_rerank(
            route=route,
            fused_candidates=rerank_shortlist,
            profile=profile,
            enable_reranking=self._settings.enable_reranking,
            elapsed_ms=elapsed_so_far_ms,
        )
        if do_rerank:
            reranked_list, did_rerank = await self._rerank(
                query=query,
                candidates=rerank_shortlist,
                top_n=max(target_k * 2, target_k),
            )
        else:
            reranked_list, did_rerank = rerank_shortlist[: max(target_k * 2, target_k)], False
        latency_ms["rerank"] = round((time.perf_counter() - t_rr) * 1000, 2)
        if did_rerank:
            used_backends.append("rerank")

        final_passages = apply_diversity_cap(
            reranked_list,
            max_per_paper=3,
            final_top_k=target_k,
        )
        latency_ms["total"] = round((time.perf_counter() - t_start) * 1000, 2)

        return HybridRetrievalResult(
            passages=final_passages,
            strategy=route.strategy,
            route_reason=route.reason,
            rerank_reason=rerank_reason,
            used_backends=used_backends,
            degraded_backends=degraded_backends,
            reranked=did_rerank,
            dense_candidates=len(dense_passages),
            sparse_candidates=len(sparse_passages),
            bm25_candidates=len(bm25_passages),
            fused_candidates=len(fused),
            latency_ms=latency_ms,
        )
