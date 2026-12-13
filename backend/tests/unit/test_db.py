import pytest
from pymongo import AsyncMongoClient

from app.core.config import Settings
from app.core.db import build_mongo_client, close_mongo_client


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
    await close_mongo_client(client)
