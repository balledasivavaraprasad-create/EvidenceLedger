from typing import Any

from pymongo import DESCENDING

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.workspace import ResearchProjectDocument, ResearchRunDocument


class WorkspaceRepository:
    """Owner-scoped persistence for `projects` and SSE-tracked `research_runs`."""

    def __init__(self, db: MongoDatabaseType) -> None:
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

    async def get_run_for_owner(
        self, run_id: str, owner_user_id: str
    ) -> ResearchRunDocument | None:
        """Fetch one tracked research run owned by `owner_user_id`."""
        raw = await self._runs.find_one({"_id": run_id, "owner_user_id": owner_user_id})
        return ResearchRunDocument.from_mongo(raw) if raw is not None else None

    async def update_run_for_owner(
        self, run_id: str, owner_user_id: str, fields: dict[str, Any]
    ) -> ResearchRunDocument | None:
        """Persist progress stages, synthesis, or terminal state on a research run."""
        payload = {**fields, "updated_at": utc_now()}
        res = await self._runs.update_one(
            {"_id": run_id, "owner_user_id": owner_user_id},
            {"$set": payload},
        )
        if res.matched_count == 0:
            return None
        return await self.get_run_for_owner(run_id, owner_user_id)
