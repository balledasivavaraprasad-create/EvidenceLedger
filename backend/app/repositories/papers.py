from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.paper import PaperDocument


class PaperRepository:
    """Idempotent persistence operations for canonical `papers` documents."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._col = db["papers"]

    @staticmethod
    def _clean_identifiers_dict(paper: PaperDocument) -> dict[str, str]:
        """Serialize only non-empty string identifiers so absent fields are omitted (never null)."""
        raw = paper.identifiers.model_dump(mode="python", exclude_none=True)
        return {k: str(v).strip() for k, v in raw.items() if isinstance(v, str) and v.strip()}

    async def upsert_paper(self, paper: PaperDocument) -> PaperDocument:
        """Insert or update a canonical paper record, omitting null identifiers safely."""
        payload = paper.to_mongo()
        doc_id = payload.pop("_id")
        created_at = payload.pop("created_at")
        payload["updated_at"] = utc_now()
        clean_ids = self._clean_identifiers_dict(paper)
        payload["identifiers"] = clean_ids

        # Match existing record by canonical_key OR any existing non-null unique identifier
        existing = await self.find_by_canonical_key(paper.canonical_key)
        if existing is None:
            existing = await self.find_by_identifier(
                doi=clean_ids.get("doi"),
                arxiv_id=clean_ids.get("arxiv_id"),
                openalex_id=clean_ids.get("openalex_id"),
                pmid=clean_ids.get("pmid"),
                pmcid=clean_ids.get("pmcid"),
            )

        filter_query = (
            {"_id": existing.id}
            if existing is not None
            else {"canonical_key": paper.canonical_key}
        )
        if existing is not None:
            merged_ids = {
                **{
                    k: str(v).strip()
                    for k, v in existing.identifiers.model_dump(
                        mode="python", exclude_none=True
                    ).items()
                    if isinstance(v, str) and v.strip()
                },
                **clean_ids,
            }
            payload["identifiers"] = merged_ids
            # Preserve existing canonical_key when matched via secondary identifier
            payload["canonical_key"] = existing.canonical_key

        try:
            raw = await self._col.find_one_and_update(
                filter_query,
                {
                    "$set": payload,
                    "$setOnInsert": {"_id": doc_id, "created_at": created_at},
                },
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
        except DuplicateKeyError:
            # Concurrent upsert race: retry lookup by canonical_key / identifiers and update
            race_existing = await self.find_by_canonical_key(
                payload["canonical_key"]
            ) or await self.find_by_identifier(
                doi=clean_ids.get("doi"),
                arxiv_id=clean_ids.get("arxiv_id"),
                openalex_id=clean_ids.get("openalex_id"),
                pmid=clean_ids.get("pmid"),
                pmcid=clean_ids.get("pmcid"),
            )
            if race_existing is None:
                raise
            raw = await self._col.find_one_and_update(
                {"_id": race_existing.id},
                {"$set": payload},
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
        pmid: str | None = None,
        pmcid: str | None = None,
    ) -> PaperDocument | None:
        """Lookup a paper by any normalized scholarly identifier."""
        clauses: list[dict[str, str]] = []
        if doi:
            clauses.append({"identifiers.doi": doi})
        if arxiv_id:
            clauses.append({"identifiers.arxiv_id": arxiv_id})
        if openalex_id:
            clauses.append({"identifiers.openalex_id": openalex_id})
        if pmid:
            clauses.append({"identifiers.pmid": pmid})
        if pmcid:
            clauses.append({"identifiers.pmcid": pmcid})
        if not clauses:
            return None

        raw = await self._col.find_one({"$or": clauses})
        return PaperDocument.from_mongo(raw) if raw is not None else None
