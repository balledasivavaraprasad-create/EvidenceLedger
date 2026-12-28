import json
import secrets
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.api.deps import (
    get_auth_repository,
    get_search_repository,
    get_workspace_repository,
)
from app.core.auth import create_access_token
from app.core.config import Settings
from app.main import create_app
from app.models.condition import ExecutionConditionEnvelope
from app.models.evidence import (
    ClaimAnchor,
    EvidenceRecordDocument,
    GroundingChecks,
    ReportedMeasurement,
    ReviewHistory,
    SourceCoordinate,
)
from app.models.paper import PaperDocument, PaperIdentifiers
from app.models.user import UserDocument
from app.repositories.auth import AuthRepository
from app.repositories.search import SearchRepository
from app.repositories.workspaces import WorkspaceRepository


@pytest.mark.asyncio
async def test_projects_pico_and_sse_research_run_workflow() -> None:
    signing_key = secrets.token_hex(24)
    alice = UserDocument(
        _id="usr-ws-alice",
        email="alice.ws@example.org",
        username="alice_ws",
        full_name="Alice WS",
        role="researcher",
        password_hash=f"argon2-stub-{secrets.token_hex(8)}",
    )
    bob = UserDocument(
        _id="usr-ws-bob",
        email="bob.ws@example.org",
        username="bob_ws",
        full_name="Bob WS",
        role="researcher",
        password_hash=f"argon2-stub-{secrets.token_hex(8)}",
    )
    users_store = {alice.id: alice.to_mongo(), bob.id: bob.to_mongo()}

    paper = PaperDocument(
        _id="paper-ws-1",
        canonical_key="doi:10.1000/ws-fp8",
        identifiers=PaperIdentifiers(doi="10.1000/ws-fp8"),
        title="FP8 Speculative Decoding for LLaMA-3-70B on H100",
        year=2025,
    )
    ev1 = EvidenceRecordDocument(
        _id="ev-ws-1",
        paper_id=paper.id,
        extraction_run_id="run-1",
        claim=ClaimAnchor(
            verbatim_quote="FP8 lowers TPOT p50 from 28.5 to 17.8 ms/tok.",
            chunk_id="c1",
            char_span=[0, 48],
            claim_category="latency",
        ),
        measurement=ReportedMeasurement(
            metric_name="TPOT_p50", numeric_value=17.8, unit="ms/tok", aggregation="p50"
        ),
        conditions=ExecutionConditionEnvelope(
            model_name="LLaMA-3-70B",
            precision="FP8",
            hardware_sku="H100",
            gpu_count=8,
            batch_policy="continuous",
            batch_size=16,
            isl=1024,
            osl=256,
        ),
        source_evidence=SourceCoordinate(
            artifact_id="art-1", chunk_id="c1", page_number=4, location_label="Table 1"
        ),
        review_history=ReviewHistory(
            status="schema_checked",
            extraction_run_id="run-1",
            missing_fields=["warmup_iters"],
            grounding_checks=GroundingChecks(
                value_found_in_source=True, quote_found_in_source=True
            ),
        ),
    )

    projects_store: dict[str, dict[str, Any]] = {}
    runs_store: dict[str, dict[str, Any]] = {}
    papers_rows = [paper.to_mongo()]
    ev_rows = [ev1.to_mongo()]

    class _FakeCursor:
        def __init__(self, rows: list[dict[str, Any]]) -> None:
            self._rows = rows

        def sort(self, *_args: Any, **_kwargs: Any) -> "_FakeCursor":
            return self

        def skip(self, offset: int) -> "_FakeCursor":
            self._rows = self._rows[offset:]
            return self

        def limit(self, count: int) -> "_FakeCursor":
            self._rows = self._rows[:count]
            return self

        async def to_list(self, length: int = 100) -> list[dict[str, Any]]:
            return self._rows[:length]

    async def u_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        return users_store.get(q.get("_id", ""))

    async def proj_insert_one(doc: dict[str, Any]) -> None:
        projects_store[doc["_id"]] = doc

    def proj_find(q: dict[str, Any]) -> _FakeCursor:
        return _FakeCursor(
            [p for p in projects_store.values() if p["owner_user_id"] == q.get("owner_user_id")]
        )

    async def proj_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        row = projects_store.get(q.get("_id", ""))
        if row is not None and row["owner_user_id"] == q.get("owner_user_id"):
            return row
        return None

    async def proj_update_one(filt: dict[str, Any], upd: dict[str, Any]) -> MagicMock:
        row = projects_store.get(filt.get("_id", ""))
        if row is not None and row["owner_user_id"] == filt.get("owner_user_id"):
            row.update(upd.get("$set", {}))
            return MagicMock(matched_count=1)
        return MagicMock(matched_count=0)

    async def run_insert_one(doc: dict[str, Any]) -> None:
        runs_store[doc["_id"]] = doc

    def projected(row: dict[str, Any], projection: dict[str, int] | None) -> dict[str, Any]:
        if not projection:
            return dict(row)
        if any(projection.values()):
            return {key: value for key, value in row.items() if projection.get(key)}
        return {key: value for key, value in row.items() if projection.get(key) != 0}

    def run_find(q: dict[str, Any], projection: dict[str, int] | None = None) -> _FakeCursor:
        return _FakeCursor(
            [
                projected(r, projection)
                for r in runs_store.values()
                if r["owner_user_id"] == q.get("owner_user_id")
            ]
        )

    async def run_find_one(
        q: dict[str, Any], projection: dict[str, int] | None = None
    ) -> dict[str, Any] | None:
        row = runs_store.get(q.get("_id", ""))
        if row is not None and row["owner_user_id"] == q.get("owner_user_id"):
            return projected(row, projection)
        return None

    async def run_update_one(filt: dict[str, Any], upd: dict[str, Any]) -> MagicMock:
        row = runs_store.get(filt.get("_id", ""))
        if row is not None and row["owner_user_id"] == filt.get("owner_user_id"):
            row.update(upd.get("$set", {}))
            return MagicMock(matched_count=1)
        return MagicMock(matched_count=0)

    db = MagicMock()
    cols = {
        "users": MagicMock(find_one=AsyncMock(side_effect=u_find_one)),
        "auth_sessions": MagicMock(),
        "auth_action_tokens": MagicMock(),
        "projects": MagicMock(
            insert_one=AsyncMock(side_effect=proj_insert_one),
            find=MagicMock(side_effect=proj_find),
            find_one=AsyncMock(side_effect=proj_find_one),
            update_one=AsyncMock(side_effect=proj_update_one),
        ),
        "research_runs": MagicMock(
            insert_one=AsyncMock(side_effect=run_insert_one),
            find=MagicMock(side_effect=run_find),
            find_one=AsyncMock(side_effect=run_find_one),
            update_one=AsyncMock(side_effect=run_update_one),
        ),
        "papers": MagicMock(
            count_documents=AsyncMock(return_value=len(papers_rows)),
            find=MagicMock(side_effect=lambda _q: _FakeCursor(list(papers_rows))),
        ),
        "evidence_records": MagicMock(
            count_documents=AsyncMock(return_value=len(ev_rows)),
            find=MagicMock(side_effect=lambda _q: _FakeCursor(list(ev_rows))),
        ),
    }
    db.__getitem__.side_effect = cols.__getitem__

    settings = Settings(_env_file=None, jwt_secret_key=signing_key)
    app = create_app(init_db=False, settings=settings)
    app.dependency_overrides[get_auth_repository] = lambda: AuthRepository(db)
    app.dependency_overrides[get_search_repository] = lambda: SearchRepository(db)
    app.dependency_overrides[get_workspace_repository] = lambda: WorkspaceRepository(db)

    a_tok = create_access_token(
        user_id=alice.id, role="researcher", secret=signing_key, ttl_minutes=15
    )
    b_tok = create_access_token(
        user_id=bob.id, role="researcher", secret=signing_key, ttl_minutes=15
    )
    a_headers = {"Authorization": f"Bearer {a_tok}"}
    b_headers = {"Authorization": f"Bearer {b_tok}"}

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as api:
        # 1. Decompose question into PICO
        pico_res = await api.post(
            "/api/v1/research/pico/parse",
            headers=a_headers,
            json={
                "question": "How does FP8 speculative decoding affect TPOT latency vs BF16 on H100?"
            },
        )
        assert pico_res.status_code == 200
        pico = pico_res.json()
        assert pico["intervention"]["source"] == "ai_extracted"

        # 2. Create project + IDOR check
        proj = await api.post(
            "/api/v1/projects",
            headers=a_headers,
            json={
                "title": "H100 FP8 Latency Investigation",
                "description": "Compare FP8 vs BF16 decode regimes",
                "research_question": "Does FP8 lower TPOT latency on H100?",
                "pico": pico,
            },
        )
        assert proj.status_code == 201
        project_id = proj.json()["_id"]
        bob_proj = await api.get(f"/api/v1/projects/{project_id}", headers=b_headers)
        assert bob_proj.status_code == 404

        # 3. Launch research run & inspect SSE event stream + synthesis history
        run_res = await api.post(
            "/api/v1/research/runs",
            headers=a_headers,
            json={
                "project_id": project_id,
                "question": "Compare FP8 vs BF16 TPOT latency on LLaMA-3-70B H100",
                "pico": pico,
            },
        )
        assert run_res.status_code == 201
        run_id = run_res.json()["_id"]

        stream_res = await api.get(
            f"/api/v1/research/runs/{run_id}/stream",
            headers=a_headers,
        )
        assert stream_res.status_code == 200
        assert "text/event-stream" in stream_res.headers["content-type"]
        assert "event: stage" in stream_res.text
        assert "event: done" in stream_res.text

        fetched_run = await api.get(f"/api/v1/research/runs/{run_id}", headers=a_headers)
        assert fetched_run.status_code == 200
        body = fetched_run.json()
        assert body["status"] == "completed"
        assert body["synthesis"]["citations"][0]["paper_id"] == paper.id
        assert len(body["stages"]) >= 5

        hist = await api.get("/api/v1/research/runs", headers=a_headers)
        assert hist.status_code == 200
        assert len(hist.json()) == 1

        # The new read surfaces preserve owner isolation and the legacy full API.
        runs_store[run_id]["execution_state"] = {"internal_checkpoint": "x" * 250_000}
        summaries = await api.get("/api/v1/research/run-summaries", headers=a_headers)
        assert summaries.status_code == 200
        assert summaries.json()[0]["_id"] == run_id
        assert summaries.json()[0]["status"] == body["status"]
        assert "execution_state" not in summaries.json()[0]
        assert "synthesis" not in summaries.json()[0]
        assert len(summaries.content) < 1500
        assert (await api.get("/api/v1/research/run-summaries", headers=b_headers)).json() == []
        assert (await api.get("/api/v1/research/run-summaries")).status_code == 401
        reader = await api.get(f"/api/v1/research/runs/{run_id}/view", headers=a_headers)
        assert reader.status_code == 200
        assert reader.json()["synthesis"] == body["synthesis"]
        assert reader.json()["stages"] == body["stages"]
        assert reader.json()["execution_state"] is None
        assert (
            await api.get(f"/api/v1/research/runs/{run_id}/view", headers=b_headers)
        ).status_code == 404
        assert (await api.get(f"/api/v1/research/runs/{run_id}/view")).status_code == 401
        full = await api.get(f"/api/v1/research/runs/{run_id}", headers=a_headers)
        assert full.json()["execution_state"] == runs_store[run_id]["execution_state"]
        _ = json.dumps(body)
