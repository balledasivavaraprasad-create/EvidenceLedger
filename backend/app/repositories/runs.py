from typing import Any, Literal

from pymongo import DESCENDING

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.evidence import ExtractionRunDocument, TokenUsage


class ExtractionRunRepository:
    """Append-only run audit log repository for `extraction_runs`."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._col = db["extraction_runs"]

    async def create_run(self, run: ExtractionRunDocument) -> ExtractionRunDocument:
        """Insert a new extraction run record at ingestion start."""
        await self._col.insert_one(run.to_mongo())
        return run

    async def mark_completed(
        self,
        run_id: str,
        *,
        status: Literal["completed", "failed"],
        token_usage: TokenUsage | None = None,
        estimated_cost_usd: float | None = None,
        stage_timings_ms: dict[str, float] | None = None,
        langfuse_trace_id: str | None = None,
        error_code: str | None = None,
    ) -> None:
        """Finalize run audit status, token counts, timings, and errors."""
        updates: dict[str, Any] = {
            "status": status,
            "completed_at": utc_now(),
        }
        if token_usage is not None:
            updates["token_usage"] = token_usage.model_dump(mode="python")
        if estimated_cost_usd is not None:
            updates["estimated_cost_usd"] = estimated_cost_usd
        if stage_timings_ms is not None:
            updates["stage_timings_ms"] = stage_timings_ms
        if langfuse_trace_id is not None:
            updates["langfuse_trace_id"] = langfuse_trace_id
        if error_code is not None:
            updates["error_code"] = error_code

        await self._col.update_one({"_id": run_id}, {"$set": updates})

    async def list_for_paper(self, paper_id: str) -> list[ExtractionRunDocument]:
        """List extraction runs for a paper newest first."""
        cursor = self._col.find({"paper_id": paper_id}).sort("created_at", DESCENDING)
        rows = await cursor.to_list(length=50)
        return [ExtractionRunDocument.from_mongo(row) for row in rows]
