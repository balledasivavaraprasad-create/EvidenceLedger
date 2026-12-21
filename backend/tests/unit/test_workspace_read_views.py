import json
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.workspace import ResearchRunDocument
from app.repositories.workspaces import WorkspaceRepository


@pytest.mark.asyncio
async def test_summary_projection_is_owner_scoped_and_omits_execution_payloads():
    run = ResearchRunDocument(owner_user_id="owner-a", question="A real stored question")
    raw = run.to_mongo()
    raw["execution_state"] = {"internal_checkpoint": "x" * 250_000}
    raw["stages"] = [{"internal_event": "not needed by list views"}]
    collection = MagicMock()
    cursor = MagicMock()
    cursor.sort.return_value = cursor

    def find(query, projection):
        assert query == {"owner_user_id": "owner-a"}
        assert "execution_state" not in projection
        assert "stages" not in projection
        assert "synthesis" not in projection
        selected = {key: value for key, value in raw.items() if projection.get(key)}
        cursor.to_list = AsyncMock(return_value=[selected])
        return cursor

    collection.find.side_effect = find
    db = MagicMock()
    db.__getitem__.return_value = collection
    repo = WorkspaceRepository(db)
    summaries = await repo.list_run_summaries_for_owner("owner-a")
    payload = summaries[0].model_dump(by_alias=True, mode="json")
    assert payload["_id"] == run.id
    assert payload["status"] == run.status
    assert payload["question"] == run.question
    assert "execution_state" not in payload
    assert "stages" not in payload
    assert "synthesis" not in payload
    assert len(json.dumps(payload)) < 1500
    cursor.sort.assert_called_once_with("created_at", -1)


@pytest.mark.asyncio
async def test_workspace_detail_projection_preserves_sources_and_does_not_touch_checkpoint():
    run = ResearchRunDocument(owner_user_id="owner-a", question="A stored research question")
    raw = run.to_mongo()
    raw["execution_state"] = {"checkpoint": "private worker context"}
    collection = MagicMock()

    async def find_one(query, projection):
        assert query == {"_id": run.id, "owner_user_id": "owner-a"}
        assert projection["execution_state"] == 0
        return {key: value for key, value in raw.items() if projection.get(key) != 0}

    collection.find_one = AsyncMock(side_effect=find_one)
    db = MagicMock()
    db.__getitem__.return_value = collection
    view = await WorkspaceRepository(db).get_run_view_for_owner(run.id, "owner-a")
    assert view is not None
    assert view.execution_state is None
    assert view.question == run.question
    assert view.pico == run.pico
    assert view.paper_ids == run.paper_ids
    assert raw["execution_state"] == {"checkpoint": "private worker context"}
