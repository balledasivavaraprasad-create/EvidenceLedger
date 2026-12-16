from types import SimpleNamespace
from typing import Any

import pytest

from app.core.config import Settings
from app.literature.models.records import PaperAccessRightsDocument
from app.models.paper import PaperDocument, PaperIdentifiers, RetractionStatus
from app.research.chunk_retriever import LocalPassageRetriever, RetrievedPassage
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.indexer import VectorIndexingService, is_indexing_permitted
from app.retrieval.pinecone_adapter import (
    PineconeAdapter,
    VectorSearchHit,
    resolve_server_namespace,
)
from app.retrieval.router import route_retrieval_strategy, should_rerank


class _FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self._docs = docs

    def limit(self, _n: int) -> "_FakeCursor":
        return self

    async def to_list(self, length: int = 100) -> list[dict[str, Any]]:
        return self._docs[:length]


class _FakeCol:
    def __init__(self, docs: list[dict[str, Any]] | None = None) -> None:
        self.docs = docs or []

    def find(self, query: dict[str, Any] | None = None) -> _FakeCursor:
        if not query:
            return _FakeCursor(self.docs)
        if "_id" in query and isinstance(query["_id"], dict) and "$in" in query["_id"]:
            allowed = set(query["_id"]["$in"])
            return _FakeCursor([d for d in self.docs if str(d.get("_id")) in allowed])
        if (
            "paper_id" in query
            and isinstance(query["paper_id"], dict)
            and "$in" in query["paper_id"]
        ):
            allowed = set(query["paper_id"]["$in"])
            return _FakeCursor([d for d in self.docs if str(d.get("paper_id")) in allowed])
        return _FakeCursor(self.docs)

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                return d
        return None

    async def update_one(
        self, flt: dict[str, Any], update: dict[str, Any], upsert: bool = False
    ) -> None:
        doc = await self.find_one(flt)
        payload = update.get("$set", {})
        if doc is not None:
            doc.update(payload)
        elif upsert:
            self.docs.append({**flt, **payload})


def test_server_controlled_namespaces_isolate_tenants() -> None:
    assert resolve_server_namespace(is_public=True) == "public-corpus"
    ns_a = resolve_server_namespace(is_public=False, owner_user_id="alice")
    ns_b = resolve_server_namespace(is_public=False, owner_user_id="bob")
    assert ns_a == "user-alice"
    assert ns_b == "user-bob"
    assert ns_a != ns_b
    with pytest.raises(ValueError):
        resolve_server_namespace(is_public=False, owner_user_id="")


def test_rights_gated_indexing_never_permits_restricted_or_retracted() -> None:
    paper = PaperDocument(
        _id="p1",
        canonical_key="doi:10.1000/test",
        identifiers=PaperIdentifiers(doi="10.1000/test"),
        title="Test",
        abstract="Abstract text",
    )
    retracted_paper = paper.model_copy(update={"retraction": RetractionStatus(is_retracted=True)})
    assert is_indexing_permitted(
        paper=retracted_paper, access_rights=None, has_fulltext_chunks=False
    ) == (
        False,
        False,
    )

    restricted = PaperAccessRightsDocument(
        paper_id="p1",
        access_status="restricted",
        tdm_permitted="denied",
        storage_permitted="denied",
    )
    assert is_indexing_permitted(
        paper=paper, access_rights=restricted, has_fulltext_chunks=False
    ) == (
        False,
        False,
    )

    unknown_ft = PaperAccessRightsDocument(
        paper_id="p1",
        access_status="open_access",
        tdm_permitted="unknown",
        storage_permitted="allowed",
    )
    assert is_indexing_permitted(
        paper=paper, access_rights=unknown_ft, has_fulltext_chunks=True
    ) == (
        False,
        False,
    )


@pytest.mark.asyncio
async def test_retraction_triggers_pinecone_deletion_and_stale_hit_rejection() -> None:
    deleted_calls: list[tuple[str, str]] = []

    class _MockAdapter(PineconeAdapter):
        @property
        def enabled(self) -> bool:
            return True

        async def delete_by_paper(self, *, paper_id: str, namespace: str) -> None:
            deleted_calls.append((paper_id, namespace))

    retracted = PaperDocument(
        _id="p-ret",
        canonical_key="doi:10.1000/ret",
        identifiers=PaperIdentifiers(doi="10.1000/ret"),
        title="Retracted Study",
        abstract="Retracted abstract",
        retraction=RetractionStatus(is_retracted=True),
    )
    fake_db: Any = {
        "papers": _FakeCol([retracted.model_dump(by_alias=True)]),
        "document_chunks": _FakeCol([]),
        "paper_access_rights": _FakeCol([]),
        "vector_index_state": _FakeCol([]),
    }
    settings = Settings(enable_pinecone=True, pinecone_api_key="pc-test")
    indexer = VectorIndexingService(db=fake_db, settings=settings, pinecone=_MockAdapter(settings))
    state = await indexer.index_paper(paper=retracted, is_public=True)
    assert state.status == "revoked"
    assert deleted_calls == [("p-ret", "public-corpus")]

    # Simulate stale Pinecone hit returning p-ret or deleted p-gone -> MongoDB authority drops both
    retriever = HybridRetriever(
        db=fake_db,
        settings=settings,
        pinecone=_MockAdapter(settings),
        bm25=LocalPassageRetriever(fake_db),
    )
    hits = [
        VectorSearchHit(
            chunk_id="c-ret", score=0.95, metadata={"paper_id": "p-ret", "text_preview": "stale"}
        ),
        VectorSearchHit(
            chunk_id="c-gone",
            score=0.90,
            metadata={"paper_id": "p-gone", "text_preview": "deleted"},
        ),
    ]
    verified = await retriever._hits_to_passages(hits, {})  # noqa: SLF001
    assert verified == []


def test_adaptive_router_and_conditional_reranking() -> None:
    r_doi = route_retrieval_strategy(
        "10.48550/arxiv.2302.01318", profile="quick", pinecone_enabled=True
    )
    assert r_doi.strategy == "identifier_lookup"
    assert r_doi.use_dense is False

    r_lex = route_retrieval_strategy("ZNF292 CLL IGHV", profile="quick", pinecone_enabled=True)
    assert r_lex.strategy == "lexical"
    assert r_lex.use_sparse is True

    r_dense = route_retrieval_strategy(
        "How does speculative decoding lower single-request inference latency?",
        profile="quick",
        pinecone_enabled=True,
    )
    assert r_dense.strategy == "dense"
    assert r_dense.use_dense is True

    r_deep = route_retrieval_strategy(
        "Compare speculative decoding versus KV-cache quantization on H100 latency",
        profile="deep",
        pinecone_enabled=True,
    )
    assert r_deep.strategy == "hybrid"

    cands = [
        RetrievedPassage(
            passage_id=f"c{i}", paper_id=f"p{i}", paper_title="T", text="x", score=1.0 - i * 0.1
        )
        for i in range(5)
    ]
    do_q, _ = should_rerank(
        route=r_dense, fused_candidates=cands, profile="quick", enable_reranking=True
    )
    assert do_q is False
    do_d, _ = should_rerank(
        route=r_deep, fused_candidates=cands, profile="deep", enable_reranking=True
    )
    assert do_d is True
    _ = SimpleNamespace()
