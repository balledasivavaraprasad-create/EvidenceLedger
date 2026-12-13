from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from pymongo import AsyncMongoClient

from app.core.config import Settings
from app.core.db import build_mongo_client, close_mongo_client
from app.repositories.auth import AuthRepository


@pytest.mark.asyncio
async def test_build_and_close_async_mongo_client() -> None:
    settings = Settings(
        _env_file=None,
        mongodb_uri="mongodb://127.0.0.1:27017",
        mongodb_db_name="evidenceledger_test",
        mongodb_max_pool_size=12,
        mongodb_min_pool_size=2,
    )
    client = build_mongo_client(settings)
    assert isinstance(client, AsyncMongoClient)
    assert client.codec_options.tz_aware is True
    await close_mongo_client(client)


@pytest.mark.asyncio
async def test_auth_session_expiry_handles_naive_bson_datetimes() -> None:
    future_naive = (datetime.now(UTC) + timedelta(days=1)).replace(tzinfo=None)
    raw = {
        "_id": "sess-1",
        "user_id": "usr-1",
        "token_hash": "a" * 64,
        "expires_at": future_naive,
        "revoked_at": None,
        "created_at": future_naive,
    }
    col = MagicMock(find_one=AsyncMock(return_value=raw))
    db = MagicMock()
    db.__getitem__.return_value = col

    repo = AuthRepository(db)
    session = await repo.get_active_session_by_hash("a" * 64)
    assert session is not None
    assert session.id == "sess-1"
