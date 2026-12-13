from typing import Any

from pymongo import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.core.config import Settings

MongoClientType = AsyncMongoClient[dict[str, Any]]
MongoDatabaseType = AsyncDatabase[dict[str, Any]]


def build_mongo_client(settings: Settings) -> MongoClientType:
    """Create a pooled PyMongo `AsyncMongoClient` configured cleanly for FastAPI lifespan."""
    return AsyncMongoClient(
        settings.mongodb_uri,
        serverSelectionTimeoutMS=settings.mongodb_server_selection_timeout_ms,
        connectTimeoutMS=settings.mongodb_connect_timeout_ms,
        maxPoolSize=settings.mongodb_max_pool_size,
        minPoolSize=settings.mongodb_min_pool_size,
        tz_aware=True,
        appname="evidenceledger-api",
    )


async def ping_database(client: MongoClientType) -> bool:
    """Run a non-destructive MongoDB `ping` without exposing raw connection exceptions."""
    try:
        result = await client.admin.command("ping")
    except PyMongoError:
        return False
    return bool(result.get("ok") == 1 or result.get("ok") == 1.0)


async def close_mongo_client(client: MongoClientType) -> None:
    """Close open MongoDB socket pools cleanly during FastAPI shutdown."""
    await client.aclose()
