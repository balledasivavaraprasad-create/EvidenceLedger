from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.core.db import MongoClientType, MongoDatabaseType

SettingsDep = Annotated[Settings, Depends(get_settings)]


def get_mongo_client(request: Request) -> MongoClientType:
    """Retrieve the lifespan-managed `AsyncMongoClient` from application state."""
    client: MongoClientType | None = getattr(request.app.state, "mongo_client", None)
    if client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database client is not initialized",
        )
    return client


MongoClientDep = Annotated[MongoClientType, Depends(get_mongo_client)]


def get_database(
    client: MongoClientDep,
    settings: SettingsDep,
) -> MongoDatabaseType:
    """Resolve the configured MongoDB application database handle."""
    return client.get_database(settings.mongodb_db_name)


DatabaseDep = Annotated[MongoDatabaseType, Depends(get_database)]
