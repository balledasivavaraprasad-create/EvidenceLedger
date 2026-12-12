from pymongo import ReturnDocument

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.paper import PaperDocument


class PaperRepository:
    """Idempotent persistence operations for canonical `papers` documents."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._col = db["papers"]

    async def upsert_paper(self, paper: PaperDocument) -> PaperDocument:
        """Insert or update a canonical paper record keyed by `canonical_key`."""
        payload = paper.to_mongo()
        doc_id = payload.pop("_id")
        created_at = payload.pop("created_at")
        payload["updated_at"] = utc_now()

        raw = await self._col.find_one_and_update(
            {"canonical_key": paper.canonical_key},
            {
                "$set": payload,
                "$setOnInsert": {"_id": doc_id, "created_at": created_at},
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        if raw is None:
            raise RuntimeError("MongoDB paper upsert returned None unexpectedly")
        return PaperDocument.from_mongo(raw)

    async def get_by_id(self, paper_id: str) -> PaperDocument | None:
        """Fetch a canonical paper by its `_id`."""
        raw = await self._col.find_one({"_id": paper_id})
        return PaperDocument.from_mongo(raw) if raw is not None else None

    async def find_by_canonical_key(self, canonical_key: str) -> PaperDocument | None:
        """Fetch a canonical paper by canonical identifier key."""
        raw = await self._col.find_one({"canonical_key": canonical_key})
        return PaperDocument.from_mongo(raw) if raw is not None else None

    async def find_by_identifier(
        self,
        *,
        doi: str | None = None,
        arxiv_id: str | None = None,
        openalex_id: str | None = None,
    ) -> PaperDocument | None:
        """Lookup a paper by any normalized scholarly identifier."""
        clauses: list[dict[str, str]] = []
        if doi:
            clauses.append({"identifiers.doi": doi})
        if arxiv_id:
            clauses.append({"identifiers.arxiv_id": arxiv_id})
        if openalex_id:
            clauses.append({"identifiers.openalex_id": openalex_id})
        if not clauses:
            return None

        raw = await self._col.find_one({"$or": clauses})
        return PaperDocument.from_mongo(raw) if raw is not None else None
