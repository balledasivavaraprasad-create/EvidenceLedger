from pymongo import ReturnDocument

from app.core.db import MongoDatabaseType
from app.literature.models.records import (
    LiteratureIngestionJobDocument,
    PaperAccessRightsDocument,
    PaperFulltextDocument,
    PaperSourceDocument,
    ProviderHealthDocument,
    ResearchSearchDocument,
)
from app.models.common import utc_now


class LiteratureRepository:
    """Async PyMongo persistence for multi-provider literature provenance, access & jobs."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._db = db
        self._sources = db["paper_sources"]
        self._access = db["paper_access_rights"]
        self._fulltexts = db["paper_fulltexts"]
        self._searches = db["research_searches"]
        self._jobs = db["literature_ingestion_jobs"]
        self._health = db["provider_health"]

    async def upsert_paper_sources(self, sources: list[PaperSourceDocument]) -> None:
        for src in sources:
            payload = src.to_mongo()
            doc_id = payload.pop("_id")
            await self._sources.find_one_and_update(
                {"paper_id": src.paper_id, "provider": src.provider},
                {"$set": payload, "$setOnInsert": {"_id": doc_id}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )

    async def list_paper_sources(self, paper_id: str) -> list[PaperSourceDocument]:
        cursor = self._sources.find({"paper_id": paper_id}).sort("provider", 1)
        return [PaperSourceDocument.from_mongo(doc) async for doc in cursor]

    async def upsert_access_rights(
        self, rights: PaperAccessRightsDocument
    ) -> PaperAccessRightsDocument:
        payload = rights.to_mongo()
        doc_id = payload.pop("_id")
        raw = await self._access.find_one_and_update(
            {"paper_id": rights.paper_id},
            {"$set": payload, "$setOnInsert": {"_id": doc_id}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        if raw is None:
            raise RuntimeError("MongoDB access rights upsert returned None unexpectedly")
        return PaperAccessRightsDocument.from_mongo(raw)

    async def get_access_rights(self, paper_id: str) -> PaperAccessRightsDocument | None:
        raw = await self._access.find_one({"paper_id": paper_id})
        if raw is None:
            raise RuntimeError("MongoDB access rights upsert returned None unexpectedly")
        return PaperAccessRightsDocument.from_mongo(raw) if raw is not None else None

    async def upsert_fulltext_record(self, record: PaperFulltextDocument) -> PaperFulltextDocument:
        payload = record.to_mongo()
        doc_id = payload.pop("_id")
        raw = await self._fulltexts.find_one_and_update(
            {"paper_id": record.paper_id, "sha256": record.sha256},
            {"$set": payload, "$setOnInsert": {"_id": doc_id}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        if raw is None:
            raise RuntimeError("MongoDB fulltext upsert returned None unexpectedly")
        return PaperFulltextDocument.from_mongo(raw)

    async def get_cached_search(self, cache_key: str) -> ResearchSearchDocument | None:
        raw = await self._searches.find_one(
            {"cache_key": cache_key, "expires_at": {"$gt": utc_now()}}
        )
        return ResearchSearchDocument.from_mongo(raw) if raw is not None else None

    async def save_search(self, search_doc: ResearchSearchDocument) -> ResearchSearchDocument:
        payload = search_doc.to_mongo()
        await self._searches.insert_one(payload)
        return search_doc

    async def list_search_history(
        self, *, owner_user_id: str, limit: int = 20
    ) -> list[ResearchSearchDocument]:
        cursor = (
            self._searches.find({"owner_user_id": owner_user_id})
            .sort("created_at", -1)
            .limit(limit)
        )
        return [ResearchSearchDocument.from_mongo(doc) async for doc in cursor]

    async def create_or_get_job(
        self, job: LiteratureIngestionJobDocument
    ) -> tuple[LiteratureIngestionJobDocument, bool]:
        """Idempotently create an ingestion job keyed by `idempotency_key`."""
        existing = await self._jobs.find_one({"idempotency_key": job.idempotency_key})
        if existing is not None:
            return LiteratureIngestionJobDocument.from_mongo(existing), False
        await self._jobs.insert_one(job.to_mongo())
        return job, True

    async def update_job(
        self, job_id: str, **updates: object
    ) -> LiteratureIngestionJobDocument | None:
        updates["updated_at"] = utc_now()
        raw = await self._jobs.find_one_and_update(
            {"_id": job_id},
            {"$set": updates},
            return_document=ReturnDocument.AFTER,
        )
        return LiteratureIngestionJobDocument.from_mongo(raw) if raw is not None else None

    async def get_job(self, job_id: str) -> LiteratureIngestionJobDocument | None:
        raw = await self._jobs.find_one({"_id": job_id})
        return LiteratureIngestionJobDocument.from_mongo(raw) if raw is not None else None

    async def count_chunks_for_paper(self, paper_id: str) -> int:
        return await self._db["document_chunks"].count_documents({"paper_id": paper_id})

    async def upsert_provider_health(self, health: ProviderHealthDocument) -> None:
        payload = health.to_mongo()
        doc_id = payload.pop("_id")
        await self._health.find_one_and_update(
            {"provider": health.provider},
            {"$set": payload, "$setOnInsert": {"_id": doc_id}},
            upsert=True,
        )
