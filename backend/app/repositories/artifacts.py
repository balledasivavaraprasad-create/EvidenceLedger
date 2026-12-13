from typing import Literal

from pymongo import ASCENDING, DESCENDING

from app.core.db import MongoDatabaseType
from app.models.artifact import DocumentChunkDocument, SourceArtifactDocument


class ArtifactRepository:
    """Repository for SHA-256 deduplicated `source_artifacts` and coordinate `document_chunks`."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._artifacts = db["source_artifacts"]
        self._chunks = db["document_chunks"]

    async def insert_if_new(
        self, artifact: SourceArtifactDocument
    ) -> tuple[SourceArtifactDocument, bool]:
        """Deduplicate by `(paper_id, sha256)` and return `(record, created_bool)`."""
        existing = await self._artifacts.find_one(
            {"paper_id": artifact.paper_id, "sha256": artifact.sha256}
        )
        if existing is not None:
            return SourceArtifactDocument.from_mongo(existing), False

        await self._artifacts.insert_one(artifact.to_mongo())
        return artifact, True

    async def list_for_paper(self, paper_id: str) -> list[SourceArtifactDocument]:
        """List acquired source artifacts for a paper ordered newest first."""
        cursor = self._artifacts.find({"paper_id": paper_id}).sort("acquired_at", DESCENDING)
        rows = await cursor.to_list(length=50)
        return [SourceArtifactDocument.from_mongo(row) for row in rows]

    async def update_status(
        self,
        artifact_id: str,
        status: Literal["acquired", "parsed", "failed"],
    ) -> None:
        """Update extraction parse status on an artifact."""
        await self._artifacts.update_one(
            {"_id": artifact_id},
            {"$set": {"extraction_status": status}},
        )

    async def insert_chunks(self, chunks: list[DocumentChunkDocument]) -> None:
        """Persist coordinate-anchored chunks for an ingested artifact."""
        if not chunks:
            return
        await self._chunks.insert_many([chunk.to_mongo() for chunk in chunks])

    async def list_chunks_for_artifact(self, artifact_id: str) -> list[DocumentChunkDocument]:
        """Return ordered chunks for a specific artifact."""
        cursor = self._chunks.find({"artifact_id": artifact_id}).sort(
            [("page_number", ASCENDING), ("chunk_index", ASCENDING)]
        )
        rows = await cursor.to_list(length=5000)
        return [DocumentChunkDocument.from_mongo(row) for row in rows]

    async def get_chunk_by_id(self, chunk_id: str) -> DocumentChunkDocument | None:
        """Lookup a single document chunk by ID."""
        raw = await self._chunks.find_one({"_id": chunk_id})
        return DocumentChunkDocument.from_mongo(raw) if raw is not None else None
