import secrets
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from pymongo.errors import DuplicateKeyError

from app.api.deps import (
    get_artifact_repository,
    get_auth_repository,
    get_evidence_repository,
)
from app.core.auth import hash_password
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
from app.models.user import UserDocument
from app.repositories.artifacts import ArtifactRepository
from app.repositories.auth import AuthRepository
from app.repositories.evidence import EvidenceRepository


@pytest.mark.asyncio
async def test_auth_lifecycle_and_curator_rbac_review() -> None:
    users_store: dict[str, dict[str, Any]] = {}
    sessions_store: dict[str, dict[str, Any]] = {}
    action_tokens_store: dict[str, dict[str, Any]] = {}
    evidence_store: dict[str, dict[str, Any]] = {}

    curator = UserDocument(
        _id="usr-curator-1",
        email="curator@evidenceledger.org",
        username="lead_curator",
        first_name="Lead",
        last_name="Curator",
        full_name="Lead Curator",
        role="curator",
        email_verified=True,
        password_hash=hash_password("CuratorPass#2026!"),
    )
    users_store[curator.id] = curator.to_mongo()

    record = EvidenceRecordDocument(
        _id="rec-auth-1",
        paper_id="paper-auth-1",
        extraction_run_id="run-auth-1",
        claim=ClaimAnchor(
            verbatim_quote="TPOT p50 reached 18.4 ms/tok.",
            chunk_id="chunk-1",
            char_span=[0, 29],
            claim_category="latency",
        ),
        measurement=ReportedMeasurement(
            metric_name="TPOT_p50",
            numeric_value=18.4,
            unit="ms/tok",
            aggregation="p50",
        ),
        conditions=ExecutionConditionEnvelope(
            model_name="LLaMA-3-70B",
            precision="BF16",
            hardware_sku="H100",
            batch_policy="continuous",
            isl=1024,
            osl=256,
        ),
        source_evidence=SourceCoordinate(
            artifact_id="art-1",
            chunk_id="chunk-1",
            page_number=4,
            location_label="Table B",
        ),
        review_history=ReviewHistory(
            status="flagged",
            extraction_run_id="run-auth-1",
            missing_fields=["warmup_iters"],
            completeness_flags=["warmup_iters_undisclosed"],
            grounding_checks=GroundingChecks(
                value_found_in_source=True, quote_found_in_source=True
            ),
        ),
    )
    evidence_store[record.id] = record.to_mongo()

    async def u_insert_one(doc: dict[str, Any]) -> None:
        for existing in users_store.values():
            if existing["email"] == doc["email"] or (
                doc.get("username") and existing.get("username") == doc["username"]
            ):
                raise DuplicateKeyError("duplicate user")
        users_store[doc["_id"]] = doc

    async def u_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        if "_id" in q:
            return users_store.get(q["_id"])
        for existing in users_store.values():
            if "email" in q and existing["email"] == q["email"]:
                return existing
            if "username" in q and existing.get("username") == q["username"]:
                return existing
        return None

    async def u_update_one(filt: dict[str, Any], upd: dict[str, Any]) -> MagicMock:
        row = users_store.get(filt.get("_id", ""))
        if row is not None:
            row.update(upd.get("$set", {}))
            return MagicMock(matched_count=1)
        return MagicMock(matched_count=0)

    async def s_insert_one(doc: dict[str, Any]) -> None:
        sessions_store[doc["_id"]] = doc

    async def s_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        for existing in sessions_store.values():
            if existing.get("token_hash") == q.get("token_hash"):
                return existing
        return None

    async def s_update_one(filt: dict[str, Any], upd: dict[str, Any]) -> None:
        if "_id" in filt and filt["_id"] in sessions_store:
            sessions_store[filt["_id"]].update(upd.get("$set", {}))

    async def t_insert_one(doc: dict[str, Any]) -> None:
        action_tokens_store[doc["_id"]] = doc

    async def t_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        for row in action_tokens_store.values():
            if row.get("token_hash") == q.get("token_hash") and row.get("purpose") == q.get(
                "purpose"
            ):
                return row
        return None

    async def t_update_one(filt: dict[str, Any], upd: dict[str, Any]) -> None:
        row = action_tokens_store.get(filt.get("_id", ""))
        if row is not None:
            row.update(upd.get("$set", {}))

    async def e_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        return evidence_store.get(q.get("_id", ""))

    async def e_find_one_and_update(
        filt: dict[str, Any], upd: dict[str, Any], **_kw: Any
    ) -> dict[str, Any] | None:
        rec = evidence_store.get(filt.get("_id", ""))
        if rec is None:
            return None
        for key, value in upd.get("$set", {}).items():
            parts = key.split(".")
            target: Any = rec
            for part in parts[:-1]:
                target = target[part]
            target[parts[-1]] = value
        return rec

    db = MagicMock()
    cols = {
        "users": MagicMock(
            insert_one=AsyncMock(side_effect=u_insert_one),
            find_one=AsyncMock(side_effect=u_find_one),
            update_one=AsyncMock(side_effect=u_update_one),
        ),
        "auth_sessions": MagicMock(
            insert_one=AsyncMock(side_effect=s_insert_one),
            find_one=AsyncMock(side_effect=s_find_one),
            update_one=AsyncMock(side_effect=s_update_one),
        ),
        "auth_action_tokens": MagicMock(
            insert_one=AsyncMock(side_effect=t_insert_one),
            find_one=AsyncMock(side_effect=t_find_one),
            update_one=AsyncMock(side_effect=t_update_one),
        ),
        "evidence_records": MagicMock(
            find_one=AsyncMock(side_effect=e_find_one),
            find_one_and_update=AsyncMock(side_effect=e_find_one_and_update),
        ),
        "source_artifacts": MagicMock(),
        "document_chunks": MagicMock(find_one=AsyncMock(return_value=None)),
    }
    db.__getitem__.side_effect = cols.__getitem__

    settings = Settings(
        _env_file=None,
        app_env="test",
        jwt_secret_key=secrets.token_hex(24),
    )
    auth_repo = AuthRepository(db)
    ev_repo = EvidenceRepository(db)
    art_repo = ArtifactRepository(db)

    app = create_app(init_db=False, settings=settings)
    app.dependency_overrides[get_auth_repository] = lambda: auth_repo
    app.dependency_overrides[get_evidence_repository] = lambda: ev_repo
    app.dependency_overrides[get_artifact_repository] = lambda: art_repo

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as api:
        # 1. Register researcher + verify email
        reg = await api.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Ada",
                "last_name": "Lovelace",
                "username": "ada_lovelace",
                "email": "Researcher@Example.org",
                "password": "StrongPassword#2026!",
            },
        )
        assert reg.status_code == 201
        reg_user = reg.json()
        assert reg_user["email"] == "researcher@example.org"
        verify_res = await api.post(
            "/api/v1/auth/verify-email",
            json={"token": reg_user["debug_verification_token"]},
        )
        assert verify_res.status_code == 200

        # Duplicate registration rejected
        dup = await api.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Ada",
                "last_name": "Copy",
                "username": "ada_lovelace",
                "email": "researcher@example.org",
                "password": "StrongPassword#2026!",
            },
        )
        assert dup.status_code == 409

        # Wrong password returns uniform 401
        bad_login = await api.post(
            "/api/v1/auth/login",
            json={"identifier": "researcher@example.org", "password": "WrongPassword!"},
        )
        assert bad_login.status_code == 401

        # 2. Login researcher & inspect /me + refresh rotation
        login = await api.post(
            "/api/v1/auth/login",
            json={"identifier": "ada_lovelace", "password": "StrongPassword#2026!"},
        )
        assert login.status_code == 200
        tokens = login.json()
        r_headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        me = await api.get("/api/v1/auth/me", headers=r_headers)
        assert me.status_code == 200
        assert me.json()["email"] == "researcher@example.org"

        refreshed = await api.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert refreshed.status_code == 200
        new_tokens = refreshed.json()
        assert new_tokens["refresh_token"] != tokens["refresh_token"]

        # Replaying old refresh token is rejected
        replay = await api.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": tokens["refresh_token"]},
        )
        assert replay.status_code == 401

        # 3. Researcher forbidden from curator review
        forbidden = await api.post(
            f"/api/v1/evidence/{record.id}/review",
            headers=r_headers,
            json={"status": "curator_reviewed", "reviewer_notes": "Attempted escalation"},
        )
        assert forbidden.status_code == 403

        # 4. Curator reviews evidence record
        c_login = await api.post(
            "/api/v1/auth/login",
            json={"identifier": "curator@evidenceledger.org", "password": "CuratorPass#2026!"},
        )
        assert c_login.status_code == 200
        c_headers = {"Authorization": f"Bearer {c_login.json()['access_token']}"}

        reviewed = await api.post(
            f"/api/v1/evidence/{record.id}/review",
            headers=c_headers,
            json={
                "status": "curator_reviewed",
                "reviewer_notes": "Confirmed Table B warmup remains undisclosed.",
            },
        )
        assert reviewed.status_code == 200
        rev_body = reviewed.json()
        assert rev_body["review_history"]["status"] == "curator_reviewed"
        assert "warmup remains undisclosed" in rev_body["review_history"]["reviewer_notes"]

        # 5. Logout revokes session
        logout = await api.post(
            "/api/v1/auth/logout",
            json={"refresh_token": new_tokens["refresh_token"]},
        )
        assert logout.status_code == 204
        after_logout = await api.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": new_tokens["refresh_token"]},
        )
        assert after_logout.status_code == 401
