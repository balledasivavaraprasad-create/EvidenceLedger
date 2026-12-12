from typing import Annotated

import httpx
from fastapi import Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.core.db import MongoClientType, MongoDatabaseType
from app.ingestion.providers.arxiv import ArxivClient
from app.ingestion.providers.base import AsyncRateLimiter
from app.ingestion.providers.crossref import CrossrefClient
from app.ingestion.providers.openalex import OpenAlexClient
from app.ingestion.providers.unpaywall import UnpaywallClient
from app.ingestion.registry import PaperRegistryService
from app.repositories.papers import PaperRepository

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


def get_http_client(request: Request) -> httpx.AsyncClient:
    """Retrieve shared outbound HTTP client from lifespan state."""
    http_client: httpx.AsyncClient | None = getattr(request.app.state, "http_client", None)
    if http_client is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="HTTP client is not initialized",
        )
    return http_client


HttpClientDep = Annotated[httpx.AsyncClient, Depends(get_http_client)]


def get_paper_repository(db: DatabaseDep) -> PaperRepository:
    """Construct `PaperRepository` bound to the current application database."""
    return PaperRepository(db)


PaperRepoDep = Annotated[PaperRepository, Depends(get_paper_repository)]


def get_paper_registry(
    request: Request,
    repo: PaperRepoDep,
    http_client: HttpClientDep,
    settings: SettingsDep,
) -> PaperRegistryService:
    """Construct `PaperRegistryService` wired to rate-limited scholarly providers."""
    limiter: AsyncRateLimiter | None = getattr(request.app.state, "arxiv_rate_limiter", None)
    resolved_limiter = limiter or AsyncRateLimiter(settings.arxiv_min_interval_sec)
    return PaperRegistryService(
        repo=repo,
        crossref=CrossrefClient(http_client, settings),
        openalex=OpenAlexClient(http_client, settings),
        arxiv=ArxivClient(http_client, settings, resolved_limiter),
        unpaywall=UnpaywallClient(http_client, settings),
    )


PaperRegistryDep = Annotated[PaperRegistryService, Depends(get_paper_registry)]
