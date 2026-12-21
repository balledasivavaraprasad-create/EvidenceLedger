from datetime import timedelta
from typing import Any

from pymongo import ASCENDING, DESCENDING, ReturnDocument

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.workspace import (
    ResearchProjectDocument,
    ResearchRunDocument,
    ResearchRunProgress,
    ResearchRunSummary,
)
from app.research.state import ResearchExecutionState

_TERMINAL_RUN_STATUSES = [
    "completed",
    "insufficient_evidence",
    "partially_completed",
    "failed",
    "cancelled",
]


class WorkspaceRepository:
    """Owner-scoped persistence for `projects` and SSE-tracked `research_runs`."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._db = db
        self._projects = db["projects"]
        self._runs = db["research_runs"]

    async def create_project(self, project: ResearchProjectDocument) -> ResearchProjectDocument:
        """Persist a researcher-owned project workspace."""
        await self._projects.insert_one(project.to_mongo())
        return project

    async def list_projects_for_owner(self, owner_user_id: str) -> list[ResearchProjectDocument]:
        """List projects belonging to `owner_user_id` sorted newest first."""
        cursor = self._projects.find({"owner_user_id": owner_user_id}).sort(
            "updated_at", DESCENDING
        )
        rows = await cursor.to_list(length=100)
        return [ResearchProjectDocument.from_mongo(row) for row in rows]

    async def get_project_for_owner(
        self, project_id: str, owner_user_id: str
    ) -> ResearchProjectDocument | None:
        """Retrieve a single project strictly scoped to its owner."""
        raw = await self._projects.find_one({"_id": project_id, "owner_user_id": owner_user_id})
        return ResearchProjectDocument.from_mongo(raw) if raw is not None else None

    async def update_project_for_owner(
        self, project_id: str, owner_user_id: str, fields: dict[str, Any]
    ) -> ResearchProjectDocument | None:
        """Update allowed fields on a researcher's project."""
        payload = {**fields, "updated_at": utc_now()}
        res = await self._projects.update_one(
            {"_id": project_id, "owner_user_id": owner_user_id},
            {"$set": payload},
        )
        if res.matched_count == 0:
            return None
        return await self.get_project_for_owner(project_id, owner_user_id)

    async def create_run(self, run: ResearchRunDocument) -> ResearchRunDocument:
        """Persist a new tracked research workflow run."""
        await self._runs.insert_one(run.to_mongo())
        return run

    async def list_runs_for_owner(self, owner_user_id: str) -> list[ResearchRunDocument]:
        """List caller's research history ordered most recent first."""
        cursor = self._runs.find({"owner_user_id": owner_user_id}).sort("created_at", DESCENDING)
        rows = await cursor.to_list(length=100)
        return [ResearchRunDocument.from_mongo(row) for row in rows]

    async def list_run_summaries_for_owner(self, owner_user_id: str) -> list[ResearchRunSummary]:
        """Read only fields rendered by dashboards, archives and project run lists."""
        projection = {name: 1 for name in ResearchRunSummary.model_fields}
        projection["_id"] = projection.pop("id")
        cursor = self._runs.find({"owner_user_id": owner_user_id}, projection).sort(
            "created_at", DESCENDING
        )
        rows = await cursor.to_list(length=100)
        return [ResearchRunSummary.from_mongo(row) for row in rows]

    async def get_run_progress_for_owner(
        self, run_id: str, owner_user_id: str
    ) -> ResearchRunProgress | None:
        """Avoid repeatedly loading checkpoints and synthesis on each live-stream poll."""
        raw = await self._runs.find_one(
            {"_id": run_id, "owner_user_id": owner_user_id},
            {"_id": 1, "status": 1, "stages": 1},
        )
        return ResearchRunProgress.from_mongo(raw) if raw is not None else None

    async def get_run_view_for_owner(
        self, run_id: str, owner_user_id: str
    ) -> ResearchRunDocument | None:
        """Preserve stages, synthesis and citations while avoiding private worker checkpoints."""
        raw = await self._runs.find_one(
            {"_id": run_id, "owner_user_id": owner_user_id},
            {"execution_state": 0, "worker_id": 0, "lease_expires_at": 0, "heartbeat_at": 0},
        )
        return ResearchRunDocument.from_mongo(raw) if raw is not None else None

    async def get_run_for_owner(
        self, run_id: str, owner_user_id: str
    ) -> ResearchRunDocument | None:
        """Fetch one tracked research run owned by `owner_user_id`."""
        raw = await self._runs.find_one({"_id": run_id, "owner_user_id": owner_user_id})
        return ResearchRunDocument.from_mongo(raw) if raw is not None else None

    async def update_run_for_owner(
        self,
        run_id: str,
        owner_user_id: str,
        fields: dict[str, Any],
        *,
        expected_worker_id: str | None = None,
    ) -> ResearchRunDocument | None:
        """Persist progress stages, synthesis, or terminal state on a research run."""
        payload = {**fields, "updated_at": utc_now()}
        query: dict[str, Any] = {"_id": run_id, "owner_user_id": owner_user_id}
        if expected_worker_id:
            query["worker_id"] = expected_worker_id
        res = await self._runs.update_one(query, {"$set": payload})
        if res.matched_count == 0:
            return None
        return await self.get_run_for_owner(run_id, owner_user_id)

    async def claim_next_run(
        self, *, worker_id: str, lease_sec: float = 30.0, max_attempts: int = 3
    ) -> ResearchRunDocument | None:
        """Atomically claim a queued or stale-lease non-terminal run for execution."""
        now = utc_now()
        lease_until = now + timedelta(seconds=lease_sec)
        raw = await self._runs.find_one_and_update(
            {
                "status": {"$nin": _TERMINAL_RUN_STATUSES},
                "attempt_count": {"$lt": max_attempts},
                "$or": [
                    {"lease_expires_at": None},
                    {"lease_expires_at": {"$exists": False}},
                    {"lease_expires_at": {"$lte": now}},
                ],
            },
            {
                "$set": {
                    "worker_id": worker_id,
                    "lease_expires_at": lease_until,
                    "heartbeat_at": now,
                    "updated_at": now,
                },
                "$inc": {"attempt_count": 1},
            },
            sort=[("created_at", ASCENDING)],
            return_document=ReturnDocument.AFTER,
        )
        return ResearchRunDocument.from_mongo(raw) if raw is not None else None

    async def renew_lease(self, run_id: str, *, worker_id: str, lease_sec: float = 30.0) -> bool:
        """Extend worker lease & heartbeat only while this worker still owns the active run."""
        now = utc_now()
        res = await self._runs.update_one(
            {
                "_id": run_id,
                "worker_id": worker_id,
                "status": {"$nin": _TERMINAL_RUN_STATUSES},
            },
            {
                "$set": {
                    "heartbeat_at": now,
                    "lease_expires_at": now + timedelta(seconds=lease_sec),
                    "updated_at": now,
                }
            },
        )
        return res.modified_count > 0

    async def release_lease(self, run_id: str, *, worker_id: str) -> None:
        """Clear active lease when a worker finishes or yields a run cleanly."""
        await self._runs.update_one(
            {"_id": run_id, "worker_id": worker_id},
            {"$set": {"lease_expires_at": None, "worker_id": None, "updated_at": utc_now()}},
        )

    async def save_checkpoint(
        self,
        run_id: str,
        owner_user_id: str,
        state: ResearchExecutionState,
        extra_fields: dict[str, Any] | None = None,
    ) -> None:
        """Persist versioned execution state on `research_runs` and `research_checkpoints`."""
        now = utc_now()
        state.updated_at = now
        state_dict = state.model_dump(mode="python")
        payload: dict[str, Any] = {
            "execution_state": state_dict,
            "current_iteration": state.current_iteration,
            "knowledge_gaps": state.knowledge_gaps,
            "loop_termination_reason": state.loop_termination_reason,
            "paper_ids": state.candidate_paper_ids,
            "evidence_record_ids": state.evidence_record_ids,
            "updated_at": now,
        }
        if extra_fields:
            payload.update(extra_fields)

        query: dict[str, Any] = {
            "_id": run_id,
            "owner_user_id": owner_user_id,
        }
        if state.worker_id:
            query["worker_id"] = state.worker_id
        res = await self._runs.update_one(query, {"$set": payload})
        if res.matched_count == 0:
            return
        try:
            checkpoints_col = self._db["research_checkpoints"]
        except KeyError:
            checkpoints_col = None
        if checkpoints_col is not None:
            await checkpoints_col.insert_one(
                {
                    "run_id": run_id,
                    "owner_user_id": owner_user_id,
                    "checkpoint_version": state.checkpoint_version,
                    "stage": state.current_stage,
                    "iteration": state.current_iteration,
                    "state": state_dict,
                    "created_at": now,
                }
            )

    async def request_cancellation(
        self, run_id: str, owner_user_id: str
    ) -> ResearchRunDocument | None:
        """Mark a non-terminal research run as cancelled atomically."""
        now = utc_now()
        await self._runs.update_one(
            {
                "_id": run_id,
                "owner_user_id": owner_user_id,
                "status": {"$nin": _TERMINAL_RUN_STATUSES},
            },
            {
                "$set": {
                    "status": "cancelled",
                    "loop_termination_reason": "user_cancelled",
                    "execution_state.cancellation_requested": True,
                    "lease_expires_at": None,
                    "completed_at": now,
                    "updated_at": now,
                }
            },
        )
        return await self.get_run_for_owner(run_id, owner_user_id)

    async def reclaim_stale_runs(self, *, max_attempts: int = 3) -> int:
        """Fail runs exceeding max_attempts and release expired leases so worker can resume."""
        now = utc_now()
        exhausted = await self._runs.update_many(
            {
                "status": {"$nin": _TERMINAL_RUN_STATUSES},
                "attempt_count": {"$gte": max_attempts},
                "lease_expires_at": {"$lte": now},
            },
            {
                "$set": {
                    "status": "failed",
                    "error_message": (
                        "Exceeded maximum recovery attempts after worker interruption."
                    ),
                    "lease_expires_at": None,
                    "completed_at": now,
                    "updated_at": now,
                }
            },
        )
        reclaimed = await self._runs.update_many(
            {
                "status": {"$nin": _TERMINAL_RUN_STATUSES},
                "attempt_count": {"$lt": max_attempts},
                "lease_expires_at": {"$lte": now},
            },
            {
                "$set": {
                    "lease_expires_at": None,
                    "worker_id": None,
                    "updated_at": now,
                }
            },
        )
        return int(exhausted.modified_count + reclaimed.modified_count)
