import asyncio
import logging
from typing import Any

from pinecone import Pinecone, ServerlessSpec
from pinecone.exceptions import NotFoundException
from pydantic import Field

from app.core.config import Settings
from app.models.common import StrictModel
from app.retrieval.chunking import ScientificChunk
from app.retrieval.embeddings import SparseVector

_LOGGER = logging.getLogger(__name__)


class VectorSearchHit(StrictModel):
    """Normalized hit returned by Pinecone dense or sparse query."""

    chunk_id: str
    score: float
    metadata: dict[str, Any] = Field(default_factory=dict)


def resolve_server_namespace(
    *,
    is_public: bool,
    owner_user_id: str | None = None,
    public_namespace: str = "public-corpus",
) -> str:
    """Compute server-controlled Pinecone namespace (never trust frontend-supplied namespaces)."""
    if is_public:
        return public_namespace.strip() or "public-corpus"
    if not owner_user_id:
        raise ValueError("Private vector namespace requires owner_user_id")
    return f"user-{owner_user_id}"


class PineconeAdapter:
    """Managed Pinecone adapter supporting dense & sparse indexes, batching, filtering & sync."""

    def __init__(self, settings: Settings, *, client: Any | None = None) -> None:
        self._settings = settings
        self._client = client or (
            Pinecone(api_key=settings.pinecone_api_key) if settings.pinecone_api_key else None
        )
        self._dense_index: Any | None = None
        self._sparse_index: Any | None = None

    @property
    def enabled(self) -> bool:
        return bool(self._settings.enable_pinecone and self._client is not None)

    def _get_index(self, name: str) -> Any:
        if self._client is None:
            raise RuntimeError("Pinecone client is not initialized")
        if name == self._settings.pinecone_dense_index:
            if self._dense_index is None:
                self._dense_index = self._client.Index(name)
            return self._dense_index
        if name == self._settings.pinecone_sparse_index:
            if self._sparse_index is None:
                self._sparse_index = self._client.Index(name)
            return self._sparse_index
        return self._client.Index(name)

    async def ensure_indexes(self) -> dict[str, str]:
        """Ensure serverless dense & sparse indexes exist when `ENABLE_PINECONE=true`."""
        if not self.enabled or self._client is None:
            return {"status": "disabled"}

        existing = await asyncio.to_thread(self._client.list_indexes)
        existing_names = {idx.name for idx in existing}
        spec = ServerlessSpec(
            cloud=self._settings.pinecone_cloud,
            region=self._settings.pinecone_region,
        )

        if self._settings.pinecone_dense_index not in existing_names:
            await asyncio.to_thread(
                self._client.create_index,
                name=self._settings.pinecone_dense_index,
                dimension=self._settings.embedding_dimension,
                metric="cosine",
                spec=spec,
            )

        if self._settings.pinecone_sparse_index not in existing_names:
            await asyncio.to_thread(
                self._client.create_index,
                name=self._settings.pinecone_sparse_index,
                metric="dotproduct",
                vector_type="sparse",
                spec=spec,
            )

        return {
            "dense_index": self._settings.pinecone_dense_index,
            "sparse_index": self._settings.pinecone_sparse_index,
        }

    async def health_check(self) -> dict[str, Any]:
        """Verify Pinecone index reachability without raising on transient failure."""
        if not self.enabled or self._client is None:
            return {"enabled": False, "status": "disabled"}
        try:
            indexes = await asyncio.wait_for(
                asyncio.to_thread(self._client.list_indexes),
                timeout=self._settings.http_timeout_sec,
            )
            names = [idx.name for idx in indexes]
            return {
                "enabled": True,
                "status": "ok",
                "dense_ready": self._settings.pinecone_dense_index in names,
                "sparse_ready": self._settings.pinecone_sparse_index in names,
            }
        except Exception as exc:
            _LOGGER.warning("Pinecone health check failed: %s", exc)
            return {"enabled": True, "status": "degraded", "error": type(exc).__name__}

    def _build_metadata(
        self,
        chunk: ScientificChunk,
        *,
        doi: str | None,
        pmid: str | None,
        pmcid: str | None,
        licence: str | None,
        embedding_allowed: bool,
        external_llm_allowed: bool,
        retracted: bool,
        owner_scope: str,
    ) -> dict[str, Any]:
        """Build bounded provenance metadata strictly under Pinecone size limits."""
        meta: dict[str, Any] = {
            "paper_id": chunk.paper_id,
            "document_version": chunk.document_version,
            "chunk_id": chunk.chunk_id,
            "section": chunk.section[:120],
            "page_number": chunk.page_number,
            "content_hash": chunk.content_hash,
            "evidence_type": chunk.evidence_type,
            "embedding_allowed": embedding_allowed,
            "external_llm_allowed": external_llm_allowed,
            "retracted": retracted,
            "embedding_model_version": self._settings.embedding_model_version,
            "owner_scope": owner_scope,
            "text_preview": chunk.text[:1000],
        }
        if chunk.parent_chunk_id:
            meta["parent_chunk_id"] = chunk.parent_chunk_id
        if doi:
            meta["doi"] = doi
        if pmid:
            meta["pmid"] = pmid
        if pmcid:
            meta["pmcid"] = pmcid
        if licence:
            meta["licence"] = licence[:80]
        return meta

    async def upsert_chunks(
        self,
        *,
        chunks: list[ScientificChunk],
        dense_vectors: list[list[float]] | None,
        sparse_vectors: list[SparseVector] | None,
        namespace: str,
        doi: str | None = None,
        pmid: str | None = None,
        pmcid: str | None = None,
        licence: str | None = None,
        embedding_allowed: bool = True,
        external_llm_allowed: bool = True,
        retracted: bool = False,
        owner_scope: str = "public",
        batch_size: int = 100,
    ) -> int:
        """Upsert permitted chunks into dense & sparse Pinecone indexes in batches."""
        if not self.enabled or not chunks:
            return 0
        if not embedding_allowed:
            raise PermissionError("Cannot upsert chunks when embedding_allowed is False")

        upserted = 0
        if dense_vectors:
            dense_idx = self._get_index(self._settings.pinecone_dense_index)
            records = [
                {
                    "id": chunk.chunk_id,
                    "values": vec,
                    "metadata": self._build_metadata(
                        chunk,
                        doi=doi,
                        pmid=pmid,
                        pmcid=pmcid,
                        licence=licence,
                        embedding_allowed=embedding_allowed,
                        external_llm_allowed=external_llm_allowed,
                        retracted=retracted,
                        owner_scope=owner_scope,
                    ),
                }
                for chunk, vec in zip(chunks, dense_vectors, strict=True)
            ]
            for i in range(0, len(records), batch_size):
                batch = records[i : i + batch_size]
                await asyncio.wait_for(
                    asyncio.to_thread(dense_idx.upsert, vectors=batch, namespace=namespace),
                    timeout=self._settings.http_timeout_sec,
                )
            upserted = len(records)

        if sparse_vectors:
            sparse_idx = self._get_index(self._settings.pinecone_sparse_index)
            s_records = [
                {
                    "id": chunk.chunk_id,
                    "sparse_values": {"indices": sv.indices, "values": sv.values},
                    "metadata": self._build_metadata(
                        chunk,
                        doi=doi,
                        pmid=pmid,
                        pmcid=pmcid,
                        licence=licence,
                        embedding_allowed=embedding_allowed,
                        external_llm_allowed=external_llm_allowed,
                        retracted=retracted,
                        owner_scope=owner_scope,
                    ),
                }
                for chunk, sv in zip(chunks, sparse_vectors, strict=True)
                if sv.indices
            ]
            for i in range(0, len(s_records), batch_size):
                batch = s_records[i : i + batch_size]
                await asyncio.wait_for(
                    asyncio.to_thread(sparse_idx.upsert, vectors=batch, namespace=namespace),
                    timeout=self._settings.http_timeout_sec,
                )
            upserted = max(upserted, len(s_records))

        return upserted

    async def query_dense(
        self,
        *,
        vector: list[float],
        namespace: str,
        top_k: int = 50,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[VectorSearchHit]:
        """Query Pinecone dense index with server-enforced metadata filters."""
        if not self.enabled:
            return []
        idx = self._get_index(self._settings.pinecone_dense_index)
        resp = await asyncio.wait_for(
            asyncio.to_thread(
                idx.query,
                vector=vector,
                top_k=top_k,
                namespace=namespace,
                filter=metadata_filter or {"retracted": {"$ne": True}},
                include_metadata=True,
            ),
            timeout=self._settings.http_timeout_sec,
        )
        matches = getattr(resp, "matches", None) or []
        return [
            VectorSearchHit(
                chunk_id=str(m.id),
                score=float(m.score or 0.0),
                metadata=dict(getattr(m, "metadata", None) or {}),
            )
            for m in matches
        ]

    async def query_sparse(
        self,
        *,
        sparse_vector: SparseVector,
        namespace: str,
        top_k: int = 50,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[VectorSearchHit]:
        """Query Pinecone sparse index with server-enforced metadata filters."""
        if not self.enabled or not sparse_vector.indices:
            return []
        idx = self._get_index(self._settings.pinecone_sparse_index)
        resp = await asyncio.wait_for(
            asyncio.to_thread(
                idx.query,
                sparse_vector={
                    "indices": sparse_vector.indices,
                    "values": sparse_vector.values,
                },
                top_k=top_k,
                namespace=namespace,
                filter=metadata_filter or {"retracted": {"$ne": True}},
                include_metadata=True,
            ),
            timeout=self._settings.http_timeout_sec,
        )
        matches = getattr(resp, "matches", None) or []
        return [
            VectorSearchHit(
                chunk_id=str(m.id),
                score=float(m.score or 0.0),
                metadata=dict(getattr(m, "metadata", None) or {}),
            )
            for m in matches
        ]

    async def delete_by_paper(self, *, paper_id: str, namespace: str) -> None:
        """Delete all vectors for a retracted or revoked paper from both indexes."""
        if not self.enabled:
            return
        for idx_name in (
            self._settings.pinecone_dense_index,
            self._settings.pinecone_sparse_index,
        ):
            idx = self._get_index(idx_name)
            try:
                await asyncio.wait_for(
                    asyncio.to_thread(
                        idx.delete,
                        filter={"paper_id": {"$eq": paper_id}},
                        namespace=namespace,
                    ),
                    timeout=self._settings.http_timeout_sec,
                )
            except NotFoundException:
                # Serverless namespaces only exist once at least one vector is upserted.
                continue

    async def describe_stats(self) -> dict[str, Any]:
        """Return dense & sparse index vector counts by namespace."""
        if not self.enabled:
            return {"enabled": False}
        dense_idx = self._get_index(self._settings.pinecone_dense_index)
        sparse_idx = self._get_index(self._settings.pinecone_sparse_index)
        dense_stats, sparse_stats = await asyncio.gather(
            asyncio.to_thread(dense_idx.describe_index_stats),
            asyncio.to_thread(sparse_idx.describe_index_stats),
        )
        return {
            "enabled": True,
            "dense_total": int(getattr(dense_stats, "total_vector_count", 0) or 0),
            "sparse_total": int(getattr(sparse_stats, "total_vector_count", 0) or 0),
            "dense_namespaces": {
                k: int(getattr(v, "vector_count", 0) or 0)
                for k, v in (getattr(dense_stats, "namespaces", None) or {}).items()
            },
            "sparse_namespaces": {
                k: int(getattr(v, "vector_count", 0) or 0)
                for k, v in (getattr(sparse_stats, "namespaces", None) or {}).items()
            },
        }

    async def fetch_ids(self, *, ids: list[str], namespace: str) -> set[str]:
        """Fetch existing vector IDs from dense index to verify eventual consistency visibility."""
        if not self.enabled or not ids:
            return set()
        dense_idx = self._get_index(self._settings.pinecone_dense_index)
        resp = await asyncio.wait_for(
            asyncio.to_thread(dense_idx.fetch, ids=ids[:100], namespace=namespace),
            timeout=self._settings.http_timeout_sec,
        )
        vectors = getattr(resp, "vectors", None) or {}
        return set(vectors.keys())
