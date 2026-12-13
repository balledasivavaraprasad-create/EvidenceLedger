from typing import Literal

from pymongo import ASCENDING, ReturnDocument

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.evidence import EvidenceRecordDocument


class EvidenceRepository:
    """Persistence and traceability queries for 5-stage `evidence_records`."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._col = db["evidence_records"]

    async def insert_records(self, records: list[EvidenceRecordDocument]) -> None:
        """Persist extracted and verified evidence records."""
        if not records:
            return
        await self._col.insert_many([record.to_mongo() for record in records])

    async def list_for_paper(
        self,
        paper_id: str,
        *,
        precision: str | None = None,
        status: str | None = None,
        metric_name: str | None = None,
    ) -> list[EvidenceRecordDocument]:
        """Query evidence records for a paper with optional condition/status filters."""
        query: dict[str, str] = {"paper_id": paper_id}
        if precision:
            query["conditions.precision"] = precision
        if status:
            query["review_history.status"] = status
        if metric_name:
            query["measurement.metric_name"] = metric_name

        cursor = self._col.find(query).sort("source_evidence.page_number", ASCENDING)
        rows = await cursor.to_list(length=500)
        return [EvidenceRecordDocument.from_mongo(row) for row in rows]

    async def get_by_id(self, record_id: str) -> EvidenceRecordDocument | None:
        """Fetch one evidence record by `_id`."""
        raw = await self._col.find_one({"_id": record_id})
        return EvidenceRecordDocument.from_mongo(raw) if raw is not None else None

    async def get_many_by_ids(self, record_ids: list[str]) -> list[EvidenceRecordDocument]:
        """Fetch multiple evidence records by `_id` list."""
        if not record_ids:
            return []
        cursor = self._col.find({"_id": {"$in": list(dict.fromkeys(record_ids))}})
        rows = await cursor.to_list(length=len(record_ids))
        return [EvidenceRecordDocument.from_mongo(row) for row in rows]

    async def update_curator_review(
        self,
        record_id: str,
        *,
        status: Literal["extracted", "schema_checked", "flagged", "curator_reviewed"],
        reviewer_notes: str | None,
    ) -> EvidenceRecordDocument | None:
        """Persist curator review decision and timestamp onto `review_history`."""
        raw = await self._col.find_one_and_update(
            {"_id": record_id},
            {
                "$set": {
                    "review_history.status": status,
                    "review_history.reviewer_notes": reviewer_notes,
                    "review_history.updated_at": utc_now(),
                }
            },
            return_document=ReturnDocument.AFTER,
        )
        return EvidenceRecordDocument.from_mongo(raw) if raw is not None else None
