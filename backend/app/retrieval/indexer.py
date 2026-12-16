import asyncio
import logging
from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.core.config import Settings
from app.core.db import MongoDatabaseType
from app.inference.cache import get_retrieval_cache
from app.literature.models.records import PaperAccessRightsDocument
from app.models.artifact import DocumentChunkDocument
from app.models.common import StrictModel, utc_now
from app.models.paper import PaperDocument
from app.retrieval.chunking import ScientificChunk, chunk_scientific_document
from app.retrieval.embeddings import EmbeddingService
from app.retrieval.pinecone_adapter import PineconeAdapter, resolve_server_namespace

_LOGGER = logging.getLogger(__name__)


class VectorIndexState(StrictModel):
    """MongoDB persistence record tracking per-paper Pinecone indexing & reconciliation state."""

    id: str = Field(alias="_id")
    paper_id: str
    namespace: str
    document_version: str = "v1"
    embedding_model_version: str
    chunk_ids: list[str] = Field(default_factory=list)
    chunk_hashes: list[str] = Field(default_factory=list)
    dense_count: int = 0
    sparse_count: int = 0
    status: Literal["pending", "indexed", "skipped_restricted", "revoked", "failed"] = "pending"
    error_message: str | None = None
    last_indexed_at: datetime = Field(default_factory=utc_now)


class IndexBackfillReport(StrictModel):
    """Summary returned by resumable backfill & reconciliation."""

    scanned: int = 0
    indexed: int = 0
    skipped_unchanged: int = 0
    skipped_restricted: int = 0
    revoked: int = 0
    failed: int = 0
    chunks_upserted: int = 0
    visible_verified: int = 0


def is_indexing_permitted(
    *,
    paper: PaperDocument,
    access_rights: PaperAccessRightsDocument | None,
    has_fulltext_chunks: bool,
) -> tuple[bool, bool]:
    """Return `(embedding_allowed, external_llm_allowed)` enforcing tri-state rights.

    - Retracted papers are never permitted.
    - Full-text chunks require explicit `tdm_permitted == "allowed"` and
      `storage_permitted == "allowed"`.
    - Public paper abstracts are permitted unless explicitly `restricted` or `denied`.
    """
    if paper.retraction.is_retracted:
        return False, False
    if access_rights is None:
        return (not has_fulltext_chunks and bool(paper.abstract)), True
    if access_rights.access_status == "restricted":
        return False, False
    ai_ok = getattr(access_rights, "ai_processing_permitted", "unknown") == "allowed"
    if has_fulltext_chunks:
        allowed = (
            access_rights.tdm_permitted == "allowed"
            and access_rights.storage_permitted == "allowed"
        )
        return allowed, (allowed and ai_ok)
    if access_rights.tdm_permitted == "denied" or access_rights.storage_permitted == "denied":
        return False, False
    return bool(paper.abstract), ai_ok or getattr(
        access_rights, "ai_processing_permitted", "unknown"
    ) != "denied"


class VectorIndexingService:
    """Resumable, idempotent, rights-gated MongoDB-to-Pinecone indexing & backfill service."""

    def __init__(
        self,
        *,
        db: MongoDatabaseType,
        settings: Settings,
        embeddings: EmbeddingService | None = None,
        pinecone: PineconeAdapter | None = None,
    ) -> None:
        self._db = db
        self._settings = settings
        self._embeddings = embeddings or EmbeddingService(settings)
        self._pinecone = pinecone or PineconeAdapter(settings)
        self._state_col = db["vector_index_state"]
        self._papers_col = db["papers"]
        self._chunks_col = db["document_chunks"]
        self._rights_col = db["paper_access_rights"]

    async def revoke_or_delete_paper(self, *, paper_id: str, namespace: str) -> None:
        """Delete Pinecone vectors for a retracted/revoked paper and mark state revoked."""
        if self._pinecone.enabled:
            await self._pinecone.delete_by_paper(paper_id=paper_id, namespace=namespace)
        get_retrieval_cache().invalidate_paper(paper_id)
        state_id = f"{namespace}:{paper_id}"
        await self._state_col.update_one(
            {"_id": state_id},
            {
                "$set": {
                    "paper_id": paper_id,
                    "namespace": namespace,
                    "status": "revoked",
                    "dense_count": 0,
                    "sparse_count": 0,
                    "chunk_ids": [],
                    "chunk_hashes": [],
                    "last_indexed_at": utc_now(),
                }
            },
            upsert=True,
        )

    async def index_paper(
        self,
        *,
        paper: PaperDocument,
        access_rights: PaperAccessRightsDocument | None = None,
        raw_chunks: list[DocumentChunkDocument] | None = None,
        owner_user_id: str | None = None,
        is_public: bool = True,
        document_version: str = "v1",
        force: bool = False,
    ) -> VectorIndexState:
        """Idempotently chunk, embed, and upsert permitted content for a single paper."""
        namespace = resolve_server_namespace(
            is_public=is_public,
            owner_user_id=owner_user_id,
            public_namespace=self._settings.pinecone_public_namespace,
        )
        state_id = f"{namespace}:{paper.id}"

        if paper.retraction.is_retracted:
            await self.revoke_or_delete_paper(paper_id=paper.id, namespace=namespace)
            return VectorIndexState(
                _id=state_id,
                paper_id=paper.id,
                namespace=namespace,
                embedding_model_version=self._settings.embedding_model_version,
                status="revoked",
            )

        if raw_chunks is None:
            raw_docs = await self._chunks_col.find({"paper_id": paper.id}).to_list(length=500)
            raw_chunks = [DocumentChunkDocument.model_validate(d) for d in raw_docs]

        if access_rights is None:
            rights_doc = await self._rights_col.find_one({"paper_id": paper.id})
            if rights_doc:
                access_rights = PaperAccessRightsDocument.model_validate(rights_doc)

        emb_allowed, llm_allowed = is_indexing_permitted(
            paper=paper,
            access_rights=access_rights,
            has_fulltext_chunks=bool(raw_chunks),
        )
        if not emb_allowed:
            await self._pinecone.delete_by_paper(paper_id=paper.id, namespace=namespace)
            get_retrieval_cache().invalidate_paper(paper.id)
            state = VectorIndexState(
                _id=state_id,
                paper_id=paper.id,
                namespace=namespace,
                document_version=document_version,
                embedding_model_version=self._settings.embedding_model_version,
                status="skipped_restricted",
            )
            await self._state_col.update_one(
                {"_id": state_id}, {"$set": state.model_dump(by_alias=True)}, upsert=True
            )
            return state

        chunks: list[ScientificChunk] = chunk_scientific_document(
            paper_id=paper.id,
            paper_title=paper.title,
            raw_chunks=raw_chunks,
            abstract=paper.abstract,
            document_version=document_version,
            target_tokens=self._settings.chunk_target_tokens,
            overlap_tokens=self._settings.chunk_overlap_tokens,
        )
        if not chunks:
            return VectorIndexState(
                _id=state_id,
                paper_id=paper.id,
                namespace=namespace,
                document_version=document_version,
                embedding_model_version=self._settings.embedding_model_version,
                status="skipped_restricted",
            )

        chunk_hashes = [c.content_hash for c in chunks]
        chunk_ids = [c.chunk_id for c in chunks]

        if not force:
            existing = await self._state_col.find_one({"_id": state_id})
            if (
                existing
                and existing.get("status") == "indexed"
                and existing.get("embedding_model_version")
                == self._settings.embedding_model_version
                and existing.get("chunk_hashes") == chunk_hashes
            ):
                return VectorIndexState.model_validate(existing)

        if not self._pinecone.enabled:
            return VectorIndexState(
                _id=state_id,
                paper_id=paper.id,
                namespace=namespace,
                document_version=document_version,
                embedding_model_version=self._settings.embedding_model_version,
                status="pending",
            )

        texts = [c.contextual_text for c in chunks]
        try:
            dense_vecs, sparse_vecs = await asyncio.gather(
                self._embeddings.embed_dense(texts, task_type="RETRIEVAL_DOCUMENT"),
                self._embeddings.embed_sparse(texts, input_type="passage"),
            )
            upserted = await self._pinecone.upsert_chunks(
                chunks=chunks,
                dense_vectors=dense_vecs,
                sparse_vectors=sparse_vecs,
                namespace=namespace,
                doi=paper.identifiers.doi,
                pmid=paper.identifiers.pmid,
                pmcid=paper.identifiers.pmcid,
                licence=getattr(access_rights, "license_name", None) if access_rights else None,
                embedding_allowed=True,
                external_llm_allowed=llm_allowed,
                retracted=False,
                owner_scope="public" if is_public else f"user:{owner_user_id}",
            )
            state = VectorIndexState(
                _id=state_id,
                paper_id=paper.id,
                namespace=namespace,
                document_version=document_version,
                embedding_model_version=self._settings.embedding_model_version,
                chunk_ids=chunk_ids,
                chunk_hashes=chunk_hashes,
                dense_count=upserted,
                sparse_count=sum(1 for sv in sparse_vecs if sv.indices),
                status="indexed",
                last_indexed_at=utc_now(),
            )
        except Exception as exc:
            _LOGGER.warning("Vector indexing failed for paper %s: %s", paper.id, exc)
            state = VectorIndexState(
                _id=state_id,
                paper_id=paper.id,
                namespace=namespace,
                document_version=document_version,
                embedding_model_version=self._settings.embedding_model_version,
                status="failed",
                error_message=str(exc)[:250],
                last_indexed_at=utc_now(),
            )

        await self._state_col.update_one(
            {"_id": state_id}, {"$set": state.model_dump(by_alias=True)}, upsert=True
        )
        return state

    async def verify_visibility(
        self,
        *,
        ids: list[str],
        namespace: str = "public-corpus",
        attempts: int = 5,
        delay_sec: float = 1.5,
    ) -> set[str]:
        """Poll Pinecone `fetch_ids` to verify eventual consistency visibility after upsert."""
        if not self._pinecone.enabled or not ids:
            return set()
        target = set(ids[:100])
        found: set[str] = set()
        for idx in range(attempts):
            found = await self._pinecone.fetch_ids(ids=list(target), namespace=namespace)
            if target.issubset(found):
                return found
            if idx + 1 < attempts:
                await asyncio.sleep(delay_sec)
        return found

    async def backfill_from_mongodb(
        self,
        *,
        limit: int = 100,
        verify_visibility: bool = True,
        concurrency: int = 4,
    ) -> IndexBackfillReport:
        """Resumable, idempotent backfill from MongoDB `papers` + `document_chunks`."""
        report = IndexBackfillReport()
        paper_docs = await self._papers_col.find({}).limit(limit).to_list(length=limit)
        report.scanned = len(paper_docs)
        sem = asyncio.Semaphore(concurrency)
        sample_ids: list[str] = []

        async def _process(doc: dict[str, Any]) -> None:
            paper = PaperDocument.model_validate(doc)
            namespace = self._settings.pinecone_public_namespace
            state_id = f"{namespace}:{paper.id}"
            existing = await self._state_col.find_one({"_id": state_id})
            if (
                existing
                and existing.get("status") == "indexed"
                and existing.get("embedding_model_version")
                == self._settings.embedding_model_version
                and not paper.retraction.is_retracted
            ):
                report.skipped_unchanged += 1
                return

            async with sem:
                st = await self.index_paper(paper=paper, is_public=True)
            if st.status == "indexed":
                report.indexed += 1
                report.chunks_upserted += st.dense_count
                sample_ids.extend(st.chunk_ids[:2])
            elif st.status == "skipped_restricted":
                report.skipped_restricted += 1
            elif st.status == "revoked":
                report.revoked += 1
            elif st.status == "failed":
                report.failed += 1

        await asyncio.gather(*(_process(d) for d in paper_docs))

        if verify_visibility and sample_ids and self._pinecone.enabled:
            visible = await self.verify_visibility(
                ids=sample_ids[:50], namespace=self._settings.pinecone_public_namespace
            )
            report.visible_verified = len(visible)
        return report
