from datetime import timedelta
from typing import Any, cast
from unittest.mock import AsyncMock

import pytest

from app.core.config import Settings
from app.models.common import utc_now
from app.models.workspace import ResearchRunDocument
from app.repositories.workspaces import WorkspaceRepository
from app.research.durable_worker import DurableResearchWorker
from app.research.state import ResearchExecutionState


class _FakeCollection:
    def __init__(self) -> None:
        self.docs: dict[str, dict[str, Any]] = {}

    async def insert_one(self, doc: dict[str, Any]) -> None:
        self.docs[str(doc.get("_id") or len(self.docs) + 1)] = dict(doc)

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        doc_id = query.get("_id")
        if doc_id is not None:
            row = self.docs.get(str(doc_id))
            if row and (
                "owner_user_id" not in query or row.get("owner_user_id") == query["owner_user_id"]
            ):
                return dict(row)
        return None

    async def update_one(self, query: dict[str, Any], update: dict[str, Any]) -> Any:
        doc_id = str(query.get("_id", ""))
        row = self.docs.get(doc_id)
        if not row:
            return type("Res", (), {"matched_count": 0, "modified_count": 0})()
        if "worker_id" in query and row.get("worker_id") != query["worker_id"]:
            return type("Res", (), {"matched_count": 0, "modified_count": 0})()
        for k, v in dict(update.get("$set", {})).items():
            if k == "execution_state.cancellation_requested" and isinstance(
                row.get("execution_state"), dict
            ):
                row["execution_state"]["cancellation_requested"] = v
            else:
                row[k] = v
        return type("Res", (), {"matched_count": 1, "modified_count": 1})()

    async def update_many(self, query: dict[str, Any], update: dict[str, Any]) -> Any:
        now = utc_now()
        modified = 0
        for row in self.docs.values():
            status = row.get("status")
            if status in {
                "completed",
                "insufficient_evidence",
                "partially_completed",
                "failed",
                "cancelled",
            }:
                continue
            lease = row.get("lease_expires_at")
            if lease is None or lease <= now:
                attempts = int(row.get("attempt_count", 0))
                cond = query.get("attempt_count", {})
                if isinstance(cond, dict):
                    if "$gte" in cond and not (attempts >= int(cond["$gte"])):
                        continue
                    if "$lt" in cond and not (attempts < int(cond["$lt"])):
                        continue
                for k, v in dict(update.get("$set", {})).items():
                    row[k] = v
                modified += 1
        return type("Res", (), {"modified_count": modified})()

    async def find_one_and_update(
        self,
        query: dict[str, Any],
        update: dict[str, Any],
        *,
        sort: Any = None,
        return_document: Any = None,
    ) -> dict[str, Any] | None:
        del query, sort, return_document
        now = utc_now()
        for row in self.docs.values():
            if row.get("status") in {"completed", "failed", "cancelled"}:
                continue
            if int(row.get("attempt_count", 0)) >= 3:
                continue
            lease = row.get("lease_expires_at")
            if lease is not None and lease > now:
                continue
            for k, v in dict(update.get("$set", {})).items():
                row[k] = v
            row["attempt_count"] = int(row.get("attempt_count", 0)) + 1
            return dict(row)
        return None


class _FakeDb:
    def __init__(self) -> None:
        self.cols: dict[str, _FakeCollection] = {
            "projects": _FakeCollection(),
            "research_runs": _FakeCollection(),
            "research_checkpoints": _FakeCollection(),
        }

    def __getitem__(self, name: str) -> _FakeCollection:
        return self.cols.setdefault(name, _FakeCollection())


@pytest.mark.asyncio
async def test_atomic_claim_prevents_duplicates_and_reclaim_recovers_expired_leases() -> None:
    db = _FakeDb()
    repo = WorkspaceRepository(cast(Any, db))

    run = ResearchRunDocument(
        id="run-durable-1",
        owner_user_id="user-1",
        question="How does PagedAttention reduce KV-cache fragmentation?",
    )
    await repo.create_run(run)

    claimed = await repo.claim_next_run(worker_id="worker-a", lease_sec=30.0)
    assert claimed is not None
    assert claimed.worker_id == "worker-a"
    assert claimed.attempt_count == 1

    duplicate = await repo.claim_next_run(worker_id="worker-b", lease_sec=30.0)
    assert duplicate is None

    assert await repo.renew_lease("run-durable-1", worker_id="worker-a") is True
    assert await repo.renew_lease("run-durable-1", worker_id="worker-b") is False

    db["research_runs"].docs["run-durable-1"]["lease_expires_at"] = utc_now() - timedelta(seconds=5)
    reclaimed_count = await repo.reclaim_stale_runs(max_attempts=3)
    assert reclaimed_count == 1

    recovered = await repo.claim_next_run(worker_id="worker-b", lease_sec=30.0)
    assert recovered is not None
    assert recovered.worker_id == "worker-b"
    assert recovered.attempt_count == 2


@pytest.mark.asyncio
async def test_checkpoint_and_cancellation_persistence() -> None:
    db = _FakeDb()
    repo = WorkspaceRepository(cast(Any, db))
    run = ResearchRunDocument(
        id="run-cp-1",
        owner_user_id="user-1",
        question="Compare FP8 and INT4 KV-cache quantization.",
    )
    await repo.create_run(run)

    state = ResearchExecutionState(
        run_id="run-cp-1",
        owner_user_id="user-1",
        original_question=run.question,
        sanitized_question=run.question,
        checkpoint_version=2,
        current_iteration=1,
        current_stage="searching_literature",
        candidate_paper_ids=["p1", "p2"],
    )
    await repo.save_checkpoint("run-cp-1", "user-1", state)
    assert len(db["research_checkpoints"].docs) == 1

    cancelled = await repo.request_cancellation("run-cp-1", "user-1")
    assert cancelled is not None
    assert cancelled.status == "cancelled"
    assert cancelled.execution_state is not None
    assert cancelled.execution_state["cancellation_requested"] is True


@pytest.mark.asyncio
async def test_durable_worker_startup_and_shutdown_cleanly() -> None:
    db = _FakeDb()
    worker = DurableResearchWorker(
        db=cast(Any, db),
        settings=Settings(),
        registry=cast(Any, AsyncMock()),
        http_client=AsyncMock(),
        poll_interval_sec=0.1,
    )
    await worker.start()
    worker.notify()
    await worker.stop()
