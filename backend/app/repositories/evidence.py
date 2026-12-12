from pymongo import ASCENDING

from app.core.db import MongoDatabaseType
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
