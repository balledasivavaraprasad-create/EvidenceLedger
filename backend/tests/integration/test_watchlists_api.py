import secrets
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.api.deps import (
    get_auth_repository,
    get_paper_repository,
    get_search_repository,
    get_watchlist_repository,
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
from app.models.paper import PaperDocument, PaperIdentifiers, RetractionStatus
from app.models.user import UserDocument
from app.repositories.auth import AuthRepository
from app.repositories.papers import PaperRepository
from app.repositories.search import SearchRepository
from app.repositories.watchlists import WatchlistRepository


@pytest.mark.asyncio
async def test_watchlists_crud_idor_guard_and_change_evaluation() -> None:
    signing_key = secrets.token_hex(24)
    stub_hash = f"argon2-stub-{secrets.token_hex(12)}"
    alice = UserDocument(
        _id="usr-alice",
        email="alice@example.org",
        full_name="Alice",
        role="researcher",
        password_hash=stub_hash,
    )
    bob = UserDocument(
        _id="usr-bob",
        email="bob@example.org",
        full_name="Bob",
        role="researcher",
        password_hash=stub_hash,
    )
    users_store = {alice.id: alice.to_mongo(), bob.id: bob.to_mongo()}

    watched_paper = PaperDocument(
        _id="paper-retracted-watch",
        canonical_key="doi:10.1000/watched-paper",
        identifiers=PaperIdentifiers(doi="10.1000/watched-paper"),
        title="Retracted KV-Cache Claim",
        year=2025,
        retraction=RetractionStatus(is_retracted=True, notice_source="crossref"),
    )
    new_ev = EvidenceRecordDocument(
        _id="ev-watch-1",
        paper_id="paper-active-watch",
        extraction_run_id="run-w1",
        claim=ClaimAnchor(
            verbatim_quote="TPOT p50 reached 12.1 ms/tok.",
            chunk_id="c1",
            char_span=[0, 29],
            claim_category="latency",
        ),
        measurement=ReportedMeasurement(
            metric_name="TPOT_p50", numeric_value=12.1, unit="ms/tok", aggregation="p50"
        ),
        conditions=ExecutionConditionEnvelope(
            model_name="LLaMA-3-70B",
            precision="FP8",
            hardware_sku="H100",
            batch_policy="continuous",
            isl=1024,
            osl=256,
        ),
        source_evidence=SourceCoordinate(
            artifact_id="art-w", chunk_id="c1", page_number=2, location_label="Table 1"
        ),
        review_history=ReviewHistory(
            status="schema_checked",
            extraction_run_id="run-w1",
            grounding_checks=GroundingChecks(
                value_found_in_source=True, quote_found_in_source=True
            ),
        ),
    )

    watchlists_store: dict[str, dict[str, Any]] = {}
    events_store: dict[str, dict[str, Any]] = {}
    papers_store = {watched_paper.id: watched_paper.to_mongo()}
    evidence_rows = [new_ev.to_mongo()]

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

    async def w_insert_one(doc: dict[str, Any]) -> None:
        watchlists_store[doc["_id"]] = doc

    def w_find(q: dict[str, Any]) -> _FakeCursor:
        return _FakeCursor(
            [w for w in watchlists_store.values() if w["owner_user_id"] == q.get("owner_user_id")]
        )

    async def w_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        row = watchlists_store.get(q.get("_id", ""))
        if row is not None and row["owner_user_id"] == q.get("owner_user_id"):
            return row
        return None

    async def w_update_one(filt: dict[str, Any], upd: dict[str, Any]) -> None:
        row = watchlists_store.get(filt.get("_id", ""))
        if row is not None and row["owner_user_id"] == filt.get("owner_user_id"):
            row.update(upd.get("$set", {}))

    async def w_delete_one(q: dict[str, Any]) -> MagicMock:
        row = watchlists_store.get(q.get("_id", ""))
        deleted = 0
        if row is not None and row["owner_user_id"] == q.get("owner_user_id"):
            del watchlists_store[row["_id"]]
            deleted = 1
        return MagicMock(deleted_count=deleted)

    async def ev_insert_one(doc: dict[str, Any]) -> None:
        events_store[doc["_id"]] = doc

    async def ev_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        for row in events_store.values():
            if row["watchlist_id"] == q.get("watchlist_id") and row["dedupe_key"] == q.get(
                "dedupe_key"
            ):
                return row
        return None

    def ev_find(q: dict[str, Any]) -> _FakeCursor:
        return _FakeCursor(
            [
                row
                for row in events_store.values()
                if row["watchlist_id"] == q.get("watchlist_id")
                and row["owner_user_id"] == q.get("owner_user_id")
            ]
        )

    async def ev_update_one(filt: dict[str, Any], upd: dict[str, Any]) -> MagicMock:
        row = events_store.get(filt.get("_id", ""))
        if row is not None and row["owner_user_id"] == filt.get("owner_user_id"):
            row.update(upd.get("$set", {}))
            return MagicMock(matched_count=1)
        return MagicMock(matched_count=0)

    async def p_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        return papers_store.get(q.get("_id", ""))

    def match_e(doc: dict[str, Any], q: dict[str, Any]) -> bool:
        if "conditions.precision" in q and (
            doc["conditions"]["precision"] != q["conditions.precision"]
        ):
            return False
        return True

    db = MagicMock()
    cols = {
        "users": MagicMock(find_one=AsyncMock(side_effect=u_find_one)),
        "auth_sessions": MagicMock(),
        "auth_action_tokens": MagicMock(),
        "watchlists": MagicMock(
            insert_one=AsyncMock(side_effect=w_insert_one),
            find=MagicMock(side_effect=w_find),
            find_one=AsyncMock(side_effect=w_find_one),
            update_one=AsyncMock(side_effect=w_update_one),
            delete_one=AsyncMock(side_effect=w_delete_one),
        ),
        "watchlist_events": MagicMock(
            insert_one=AsyncMock(side_effect=ev_insert_one),
            find_one=AsyncMock(side_effect=ev_find_one),
            find=MagicMock(side_effect=ev_find),
            update_one=AsyncMock(side_effect=ev_update_one),
        ),
        "papers": MagicMock(
            find_one=AsyncMock(side_effect=p_find_one),
            count_documents=AsyncMock(return_value=1),
            find=MagicMock(return_value=_FakeCursor(list(papers_store.values()))),
        ),
        "evidence_records": MagicMock(
            count_documents=AsyncMock(
                side_effect=lambda q: sum(1 for d in evidence_rows if match_e(d, q))
            ),
            find=MagicMock(
                side_effect=lambda q: _FakeCursor([d for d in evidence_rows if match_e(d, q)])
            ),
        ),
    }
    db.__getitem__.side_effect = cols.__getitem__

    settings = Settings(_env_file=None, jwt_secret_key=signing_key)
    app = create_app(init_db=False, settings=settings)
    app.dependency_overrides[get_auth_repository] = lambda: AuthRepository(db)
    app.dependency_overrides[get_paper_repository] = lambda: PaperRepository(db)
    app.dependency_overrides[get_search_repository] = lambda: SearchRepository(db)
    app.dependency_overrides[get_watchlist_repository] = lambda: WatchlistRepository(db)

    alice_token = create_access_token(
        user_id=alice.id, role="researcher", secret=signing_key, ttl_minutes=15
    )
    bob_token = create_access_token(
        user_id=bob.id, role="researcher", secret=signing_key, ttl_minutes=15
    )
    a_headers = {"Authorization": f"Bearer {alice_token}"}
    b_headers = {"Authorization": f"Bearer {bob_token}"}

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as api:
        unauth = await api.get("/api/v1/watchlists")
        assert unauth.status_code == 401

        created = await api.post(
            "/api/v1/watchlists",
            headers=a_headers,
            json={
                "name": "H100 FP8 Latency & Retraction Watch",
                "paper_ids": [watched_paper.id],
                "model_names": ["LLaMA-3-70B"],
                "precision_filter": "FP8",
            },
        )
        assert created.status_code == 201
        wl_id = created.json()["_id"]

        # Bob cannot view, evaluate, or delete Alice's watchlist (IDOR blocked)
        bob_events = await api.get(f"/api/v1/watchlists/{wl_id}/events", headers=b_headers)
        assert bob_events.status_code == 404
        bob_del = await api.delete(f"/api/v1/watchlists/{wl_id}", headers=b_headers)
        assert bob_del.status_code == 404

        # Evaluate Alice's watchlist (emits retraction_detected + new_evidence)
        eval_1 = await api.post(f"/api/v1/watchlists/{wl_id}/evaluate", headers=a_headers)
        assert eval_1.status_code == 200
        e1_body = eval_1.json()
        assert e1_body["new_events_count"] == 2
        types = {ev["event_type"] for ev in e1_body["events"]}
        assert types == {"retraction_detected", "new_evidence"}

        # Re-evaluating idempotently emits 0 duplicate events
        eval_2 = await api.post(f"/api/v1/watchlists/{wl_id}/evaluate", headers=a_headers)
        assert eval_2.status_code == 200
        assert eval_2.json()["new_events_count"] == 0
        assert len(eval_2.json()["events"]) == 2

        # Acknowledge first event
        first_event_id = eval_2.json()["events"][0]["_id"]
        ack = await api.post(
            f"/api/v1/watchlists/events/{first_event_id}/ack", headers=a_headers
        )
        assert ack.status_code == 204

        deleted = await api.delete(f"/api/v1/watchlists/{wl_id}", headers=a_headers)
        assert deleted.status_code == 204
