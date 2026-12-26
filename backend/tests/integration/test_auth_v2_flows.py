import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pyotp
import pytest
from pymongo.errors import DuplicateKeyError

from app.api.deps import get_auth_repository, get_http_client
from app.core.config import Settings
from app.main import create_app
from app.repositories.auth import AuthRepository


def _build_in_memory_auth_db() -> tuple[MagicMock, dict[str, Any]]:
    users_store: dict[str, dict[str, Any]] = {}
    sessions_store: dict[str, dict[str, Any]] = {}
    action_tokens_store: dict[str, dict[str, Any]] = {}

    async def u_insert_one(doc: dict[str, Any]) -> None:
        for existing in users_store.values():
            if existing["email"] == doc["email"]:
                raise DuplicateKeyError("duplicate email")
            if doc.get("username") and existing.get("username") == doc["username"]:
                raise DuplicateKeyError("duplicate username")
        users_store[doc["_id"]] = doc

    async def u_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        if "_id" in q:
            return users_store.get(q["_id"])
        for existing in users_store.values():
            if "email" in q and existing.get("email") == q["email"]:
                return existing
            if "username" in q and existing.get("username") == q["username"]:
                return existing
            if "google_sub" in q and existing.get("google_sub") == q["google_sub"]:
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

    async def s_update_many(filt: dict[str, Any], upd: dict[str, Any]) -> None:
        for row in sessions_store.values():
            if row.get("user_id") == filt.get("user_id") and row.get("revoked_at") is None:
                row.update(upd.get("$set", {}))

    async def issue(q: dict[str, Any], update: dict[str, Any], *, upsert: bool) -> None:
        row = action_tokens_store.get(q["_id"])
        if row and row["created_at"] > q["created_at"]["$lte"]:
            raise DuplicateKeyError("cooldown")
        action_tokens_store[q["_id"]] = update["$set"]

    async def reserve(q: dict[str, Any], update: dict[str, Any]) -> dict[str, Any] | None:
        row = action_tokens_store.get(q["_id"])
        if (
            row
            and row["expires_at"] > q["expires_at"]["$gt"]
            and row["attempts_left"] > q["attempts_left"]["$gt"]
        ):
            row["attempts_left"] += update["$inc"]["attempts_left"]
            return row
        return None

    async def discard(q: dict[str, Any]) -> MagicMock:
        row = action_tokens_store.get(q["_id"])
        if row and row["token_hash"] == q["token_hash"]:
            del action_tokens_store[q["_id"]]
            return MagicMock(deleted_count=1)
        return MagicMock(deleted_count=0)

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
            update_many=AsyncMock(side_effect=s_update_many),
        ),
        "auth_action_tokens": MagicMock(
            update_one=AsyncMock(side_effect=issue),
            find_one_and_update=AsyncMock(side_effect=reserve),
            delete_one=AsyncMock(side_effect=discard),
        ),
    }
    db.__getitem__.side_effect = cols.__getitem__
    return db, {
        "users": users_store,
        "sessions": sessions_store,
        "tokens": action_tokens_store,
    }


@pytest.mark.asyncio
async def test_cookie_csrf_signup_mfa_and_recovery_flows() -> None:
    db, stores = _build_in_memory_auth_db()
    settings = Settings(
        _env_file=None,
        app_env="test",
        jwt_secret_key=secrets.token_hex(24),
    )
    app = create_app(init_db=False, settings=settings)
    app.dependency_overrides[get_auth_repository] = lambda: AuthRepository(db)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as api:
        anonymous = await api.get("/api/v1/auth/me")
        assert anonymous.status_code == 401
        assert anonymous.headers["X-Session-Refresh"] == "unavailable"
        api.cookies.set("el_refresh", "test-cookie")
        expired = await api.get("/api/v1/auth/me")
        assert "X-Session-Refresh" not in expired.headers
        api.cookies.clear()

        # 1. Username availability check
        chk1 = await api.get("/api/v1/auth/check-username", params={"username": "Ada_Bench"})
        assert chk1.status_code == 200
        assert chk1.json()["available"] is True
        assert chk1.json()["normalized"] == "ada_bench"

        # 2. Register with first/last/username/email/password
        reg = await api.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Ada",
                "last_name": "Lovelace",
                "username": "Ada_Bench",
                "email": "ada@example.org",
                "password": "StrongPassword#2026!",
            },
        )
        assert reg.status_code == 201
        reg_body = reg.json()
        assert reg_body["email_verified"] is False
        assert reg_body["username"] == "ada_bench"
        assert "debug_verification_token" not in reg_body
        assert (await api.get("/api/v1/auth/me")).status_code == 200

        # Taken username now reports unavailable
        chk2 = await api.get("/api/v1/auth/check-username", params={"username": "ada_bench"})
        assert chk2.json()["available"] is False

        # 4. Login via USERNAME -> sets HttpOnly cookies + CSRF cookie
        login = await api.post(
            "/api/v1/auth/login",
            json={"identifier": "ada_bench", "password": "StrongPassword#2026!"},
        )
        assert login.status_code == 200
        assert "el_access" in api.cookies
        assert "el_refresh" in api.cookies
        csrf = api.cookies.get("el_csrf", "")
        assert csrf

        # Cookie-authenticated GET /me succeeds
        me = await api.get("/api/v1/auth/me")
        assert me.status_code == 200
        assert me.json()["username"] == "ada_bench"

        # Cookie-authenticated POST without X-CSRF-Token rejected 403
        no_csrf = await api.post("/api/v1/auth/mfa/setup")
        assert no_csrf.status_code == 403

        # 5. Enrol TOTP 2FA with CSRF header
        mfa_setup = await api.post("/api/v1/auth/mfa/setup", headers={"X-CSRF-Token": csrf})
        assert mfa_setup.status_code == 200
        secret_b32 = mfa_setup.json()["secret"]
        code = pyotp.TOTP(secret_b32).now()

        mfa_confirm = await api.post(
            "/api/v1/auth/mfa/confirm",
            headers={"X-CSRF-Token": csrf},
            json={"code": code},
        )
        assert mfa_confirm.status_code == 200
        backup_codes = mfa_confirm.json()["backup_codes"]
        assert len(backup_codes) == 8

        # Logout clears cookies
        logout = await api.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf})
        assert logout.status_code == 204
        assert (await api.get("/api/v1/auth/me")).status_code == 401

        # 6. Login with MFA enabled returns challenge without setting session cookies
        login2 = await api.post(
            "/api/v1/auth/login",
            json={"identifier": "ada@example.org", "password": "StrongPassword#2026!"},
        )
        assert login2.status_code == 200
        l2_body = login2.json()
        assert l2_body["mfa_required"] is True
        assert l2_body["challenge_token"]
        assert (await api.get("/api/v1/auth/me")).status_code == 401

        # Complete MFA using single-use backup code
        chal = await api.post(
            "/api/v1/auth/mfa/challenge",
            json={"challenge_token": l2_body["challenge_token"], "code": backup_codes[0]},
        )
        assert chal.status_code == 200
        assert (await api.get("/api/v1/auth/me")).status_code == 200

        # Password recovery & reset revokes sessions
        address = {"email": "ada@example.org"}
        with (
            patch("app.api.v1.auth.recovery_available", return_value=True),
            patch("app.api.v1.auth.send_recovery_email", new_callable=AsyncMock) as send,
        ):
            send.return_value.sent = True
            rec = await api.post("/api/v1/auth/recover-account", json=address)
            other = await api.post(
                "/api/v1/auth/recover-account", json={"email": "unknown@example.org"}
            )
            assert rec.status_code == 200 and rec.json() == other.json()
            await api.post("/api/v1/auth/recover-account", json=address)
            send.assert_awaited_once()
            assert send.await_args is not None
            code = send.await_args.kwargs["code"]
            assert len(code) == 6 and code.isdigit() and code not in rec.text
        payload = {**address, "code": code, "new_password": "NewPassword#2026!"}
        path = "/api/v1/auth/reset-password"
        assert (await api.post(path, json={**payload, "code": "invalid"})).status_code == 422
        assert (
            await api.post(path, json={**payload, "email": "other@example.org"})
        ).status_code == 400
        rst = await api.post(path, json=payload)
        assert (await api.post(path, json=payload)).status_code == 400
        assert rst.status_code == 200
        assert (await api.get("/api/v1/auth/me")).status_code == 401
        assert all(s["revoked_at"] is not None for s in stores["sessions"].values())


@pytest.mark.asyncio
@pytest.mark.parametrize("prepare", [True, False])
async def test_google_oauth_flow_and_new_user_username_onboarding(prepare: bool) -> None:
    db, _stores = _build_in_memory_auth_db()
    settings = Settings(
        _env_file=None,
        app_env="test",
        jwt_secret_key=secrets.token_hex(24),
        google_client_id="test-google-client-id",
        google_client_secret=secrets.token_hex(16),
        google_redirect_uri="http://localhost:5173/auth/oauth/callback",
    )

    def mock_google_handler(request: httpx.Request) -> httpx.Response:
        if "oauth2.googleapis.com/token" in str(request.url):
            return httpx.Response(200, content=json.dumps({"access_token": "goog-at-123"}))
        if "openidconnect.googleapis.com/v1/userinfo" in str(request.url):
            return httpx.Response(
                200,
                content=json.dumps(
                    {
                        "sub": "google-sub-999",
                        "email": "grace@example.org",
                        "email_verified": True,
                        "given_name": "Grace",
                        "family_name": "Hopper",
                    }
                ),
            )
        return httpx.Response(404)

    mock_http = httpx.AsyncClient(transport=httpx.MockTransport(mock_google_handler))
    app = create_app(init_db=False, settings=settings)
    app.dependency_overrides[get_auth_repository] = lambda: AuthRepository(db)
    app.dependency_overrides[get_http_client] = lambda: mock_http

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
            follow_redirects=False,
        ) as api:
            if prepare:
                path = "/api/v1/auth/capabilities?prepare_google=true"
                headers = {"Origin": "http://localhost:5173"}
                assert not (await api.get(path)).json().get("authorization_url")
                start = await api.get(path, headers=headers)
                assert "no-store" in start.headers["cache-control"]
                assert not (await api.get(path, headers=headers)).json().get("authorization_url")
            else:
                start = await api.get("/api/v1/auth/oauth/google/start")
            assert start.status_code == 200
            auth_url = start.json()["authorization_url"]
            state = auth_url.split("state=")[1].split("&")[0]
            assert "el_oauth_state" in api.cookies

            cb = await api.post(
                "/api/v1/auth/oauth/google/callback",
                json={"code": "google-auth-code", "state": state},
            )
            assert cb.status_code == 200
            cb_body = cb.json()
            assert cb_body["status"] == "onboarding_required"
            assert cb_body["onboarding_token"]

            onboard = await api.post(
                "/api/v1/auth/oauth/google/complete-onboarding",
                json={
                    "onboarding_token": cb_body["onboarding_token"],
                    "username": "grace_hopper",
                },
            )
            assert onboard.status_code == 200
            assert onboard.json()["user"]["username"] == "grace_hopper"
            assert (await api.get("/api/v1/auth/me")).status_code == 200
    finally:
        await mock_http.aclose()
        _ = (UTC, datetime, timedelta)


@pytest.mark.asyncio
async def test_reset_attempts_expiry_and_replacement() -> None:
    db, stores = _build_in_memory_auth_db()
    repo = AuthRepository(db)
    assert await repo.issue_reset_code("a", "first")
    for _ in range(5):
        assert not await repo.consume_reset_code("a", "wrong")
    assert not await repo.consume_reset_code("a", "first")
    row = stores["tokens"]["reset:a"]
    row["created_at"] -= timedelta(minutes=2)
    assert await repo.issue_reset_code("a", "second")
    assert not await repo.consume_reset_code("a", "first")
    stores["tokens"]["reset:a"]["expires_at"] -= timedelta(minutes=11)
    assert not await repo.consume_reset_code("a", "second")
