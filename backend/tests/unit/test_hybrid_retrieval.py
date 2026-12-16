from types import SimpleNamespace
from typing import Any

import pytest

from app.core.config import Settings
from app.models.artifact import DocumentChunkDocument
from app.models.paper import PaperDocument, PaperIdentifiers, RetractionStatus
from app.research.chunk_retriever import LocalPassageRetriever, RetrievedPassage
from app.retrieval.chunking import chunk_scientific_document
from app.retrieval.embeddings import EmbeddingService, SparseVector
from app.retrieval.hybrid import HybridRetriever, apply_diversity_cap, reciprocal_rank_fusion
from app.retrieval.pinecone_adapter import PineconeAdapter, resolve_server_namespace


class _FakeAsyncModels:
    def __init__(self, dim: int = 768) -> None:
        self.calls = 0
        self.dim = dim

    async def embed_content(self, *, model: str, contents: list[str], config: Any) -> Any:
        self.calls += 1
        return SimpleNamespace(
            embeddings=[SimpleNamespace(values=[0.1] * self.dim) for _ in contents]
        )


class _FakeGenAI:
    def __init__(self, dim: int = 768) -> None:
        self.aio = SimpleNamespace(models=_FakeAsyncModels(dim=dim))


class _FakePineconeIndex:
    def __init__(self) -> None:
        self.upserts: list[dict[str, Any]] = []
        self.deleted: list[dict[str, Any]] = []

    def upsert(self, *, vectors: list[dict[str, Any]], namespace: str) -> None:
        self.upserts.append({"namespace": namespace, "count": len(vectors)})

    def query(self, **kwargs: Any) -> Any:
        return SimpleNamespace(matches=[])

    def delete(self, *, filter: dict[str, Any], namespace: str) -> None:
        self.deleted.append({"filter": filter, "namespace": namespace})


class _FakePineconeClient:
    def __init__(self) -> None:
        self.indexes: dict[str, _FakePineconeIndex] = {}

    def Index(self, name: str) -> _FakePineconeIndex:  # noqa: N802
        return self.indexes.setdefault(name, _FakePineconeIndex())

    def list_indexes(self) -> list[Any]:
        return [SimpleNamespace(name=n) for n in self.indexes]


class _FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self._docs = docs

    def limit(self, _n: int) -> "_FakeCursor":
        return self

    async def to_list(self, length: int = 100) -> list[dict[str, Any]]:
        return self._docs[:length]


class _FakeCollection:
    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self._docs = docs

    def find(self, query: dict[str, Any] | None = None) -> _FakeCursor:
        if not query:
            return _FakeCursor(self._docs)
        if "_id" in query and isinstance(query["_id"], dict) and "$in" in query["_id"]:
            allowed = set(query["_id"]["$in"])
            return _FakeCursor([d for d in self._docs if str(d.get("_id")) in allowed])
        if (
            "paper_id" in query
            and isinstance(query["paper_id"], dict)
            and "$in" in query["paper_id"]
        ):
            allowed = set(query["paper_id"]["$in"])
            return _FakeCursor([d for d in self._docs if str(d.get("paper_id")) in allowed])
        return _FakeCursor(self._docs)


def test_scientific_chunking_preserves_tables_and_parent_child() -> None:
    long_prose = " ".join(
        [f"Sentence {i} reports 2.4x speedup on Llama-3-8B with H100 FP8." for i in range(45)]
    )
    raw = [
        DocumentChunkDocument(
            _id="raw-1",
            paper_id="p1",
            artifact_id="a1",
            chunk_index=0,
            kind="section_text",
            section_path=["Results"],
            page_number=4,
            text=long_prose,
            char_offset_start=0,
            char_offset_end=len(long_prose),
        ),
        DocumentChunkDocument(
            _id="raw-2",
            paper_id="p1",
            artifact_id="a1",
            chunk_index=1,
            kind="table",
            section_path=["Results"],
            page_number=5,
            text="| Model | TPOT p50 | Throughput |\n| Llama-3-8B | 11.2ms | 347 tok/s |",
            char_offset_start=0,
            char_offset_end=70,
        ),
    ]
    chunks = chunk_scientific_document(
        paper_id="p1",
        paper_title="Speculative Decoding Study",
        raw_chunks=raw,
        abstract="Abstract summary of speculative decoding.",
        target_tokens=200,
        overlap_tokens=30,
    )
    section_chunks = [c for c in chunks if c.kind == "section_text"]
    table_chunks = [c for c in chunks if c.kind == "table"]
    abstract_chunks = [c for c in chunks if c.kind == "abstract"]
    assert len(section_chunks) >= 2
    assert len({c.parent_chunk_id for c in section_chunks}) == 1
    assert len(table_chunks) == 1
    assert "347 tok/s" in table_chunks[0].text
    assert len(abstract_chunks) == 1


@pytest.mark.asyncio
async def test_embedding_service_caches_by_content_hash_and_validates_dim() -> None:
    settings = Settings(gemini_api_key="test-key", embedding_dimension=768)
    fake_genai = _FakeGenAI(dim=768)
    svc = EmbeddingService(settings, genai_client=fake_genai)

    q = ["Speculative decoding reduces latency."]
    v1 = await svc.embed_dense(q, task_type="RETRIEVAL_QUERY")
    v2 = await svc.embed_dense(q, task_type="RETRIEVAL_QUERY")
    assert len(v1[0]) == 768
    assert v1 == v2
    assert fake_genai.aio.models.calls == 1

    bad_svc = EmbeddingService(settings, genai_client=_FakeGenAI(dim=256))
    with pytest.raises(ValueError, match="dimension mismatch"):
        await bad_svc.embed_dense(["bad dim"])


@pytest.mark.asyncio
async def test_pinecone_adapter_enforces_rights_and_server_namespaces() -> None:
    assert resolve_server_namespace(is_public=True) == "public-corpus"
    assert resolve_server_namespace(is_public=False, owner_user_id="u123") == "user-u123"
    with pytest.raises(ValueError):
        resolve_server_namespace(is_public=False, owner_user_id=None)

    settings = Settings(enable_pinecone=True, pinecone_api_key="pc-test")
    pc = _FakePineconeClient()
    adapter = PineconeAdapter(settings, client=pc)

    chunk = chunk_scientific_document(
        paper_id="p1",
        paper_title="Test",
        raw_chunks=[],
        abstract="Speculative decoding achieves 2.1x speedup.",
    )[0]

    with pytest.raises(PermissionError):
        await adapter.upsert_chunks(
            chunks=[chunk],
            dense_vectors=[[0.1] * 768],
            sparse_vectors=[SparseVector(indices=[1, 2], values=[0.5, 0.3])],
            namespace="public-corpus",
            embedding_allowed=False,
        )

    count = await adapter.upsert_chunks(
        chunks=[chunk],
        dense_vectors=[[0.1] * 768],
        sparse_vectors=[SparseVector(indices=[1, 2], values=[0.5, 0.3])],
        namespace="public-corpus",
        embedding_allowed=True,
    )
    assert count == 1
    assert pc.indexes[settings.pinecone_dense_index].upserts[0]["namespace"] == "public-corpus"
    await adapter.delete_by_paper(paper_id="p1", namespace="public-corpus")
    assert len(pc.indexes[settings.pinecone_dense_index].deleted) == 1


def test_reciprocal_rank_fusion_and_diversity_cap() -> None:
    p1 = RetrievedPassage(passage_id="c1", paper_id="p1", paper_title="P1", text="one")
    p2 = RetrievedPassage(passage_id="c2", paper_id="p1", paper_title="P1", text="two")
    p3 = RetrievedPassage(passage_id="c3", paper_id="p1", paper_title="P1", text="three")
    p4 = RetrievedPassage(passage_id="c4", paper_id="p1", paper_title="P1", text="four")
    p5 = RetrievedPassage(passage_id="c5", paper_id="p2", paper_title="P2", text="five")

    fused = reciprocal_rank_fusion(
        [
            ("dense", 1.0, [p5, p1, p2, p3, p4]),
            ("sparse", 1.0, [p1, p5, p2]),
        ],
        rrf_k=60,
        top_n=10,
    )
    assert fused[0].passage_id in {"c1", "c5"}
    capped = apply_diversity_cap([p1, p2, p3, p4, p5], max_per_paper=2, final_top_k=3)
    assert [c.paper_id for c in capped].count("p1") == 2
    assert any(c.paper_id == "p2" for c in capped)


@pytest.mark.asyncio
async def test_hybrid_retriever_falls_back_gracefully_and_filters_retracted() -> None:
    p_valid = PaperDocument(
        _id="p-valid",
        canonical_key="doi:10.1000/valid",
        identifiers=PaperIdentifiers(doi="10.1000/valid"),
        title="Valid Speculative Decoding Paper",
        abstract="Speculative decoding accelerates LLM inference latency by 2.2x.",
    )
    p_retracted = PaperDocument(
        _id="p-ret",
        canonical_key="doi:10.1000/ret",
        identifiers=PaperIdentifiers(doi="10.1000/ret"),
        title="Retracted Paper",
        abstract="Speculative decoding accelerates LLM inference latency by 99x.",
        retraction=RetractionStatus(is_retracted=True),
    )

    fake_db: Any = {
        "papers": _FakeCollection(
            [p_valid.model_dump(by_alias=True), p_retracted.model_dump(by_alias=True)]
        ),
        "document_chunks": _FakeCollection([]),
    }

    class _FailingAdapter(PineconeAdapter):
        @property
        def enabled(self) -> bool:
            return True

        async def query_dense(self, **_kwargs: Any) -> list[Any]:
            raise RuntimeError("Pinecone dense timeout")

        async def query_sparse(self, **_kwargs: Any) -> list[Any]:
            raise RuntimeError("Pinecone sparse timeout")

    settings = Settings(
        enable_pinecone=True,
        pinecone_api_key="pc-test",
        gemini_api_key="g-test",
        enable_reranking=False,
    )
    emb = EmbeddingService(
        settings,
        genai_client=_FakeGenAI(),
        pinecone_client=_FakePineconeClient(),
    )
    retriever = HybridRetriever(
        db=fake_db,
        settings=settings,
        embeddings=emb,
        pinecone=_FailingAdapter(settings, client=_FakePineconeClient()),
        bm25=LocalPassageRetriever(fake_db),
    )
    res = await retriever.retrieve(
        query="speculative decoding LLM latency",
        papers=[p_valid, p_retracted],
        is_public=True,
        profile="deep",
    )
    assert "bm25" in res.used_backends
    assert "pinecone_dense" in res.degraded_backends
    assert len(res.passages) == 1
    assert res.passages[0].paper_id == "p-valid"
