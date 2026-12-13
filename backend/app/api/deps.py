from typing import Annotated, Any

import httpx
from fastapi import Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.core.db import MongoClientType, MongoDatabaseType
from app.core.telemetry import TelemetryManager
from app.ingestion.acquisition import ArtifactAcquisitionService
from app.ingestion.extractor import ExtractorProtocol, GeminiEvidenceExtractor
from app.ingestion.providers.arxiv import ArxivClient
from app.ingestion.providers.base import AsyncRateLimiter
from app.ingestion.providers.crossref import CrossrefClient
from app.ingestion.providers.openalex import OpenAlexClient
from app.ingestion.providers.unpaywall import UnpaywallClient
from app.ingestion.registry import PaperRegistryService
from app.ingestion.workflow import build_ingestion_workflow
from app.repositories.artifacts import ArtifactRepository
from app.repositories.evidence import EvidenceRepository
from app.repositories.papers import PaperRepository
from app.repositories.runs import ExtractionRunRepository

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


def get_telemetry_manager(request: Request, settings: SettingsDep) -> TelemetryManager:
    """Retrieve lifespan-managed `TelemetryManager` or construct a disabled fallback."""
    manager: TelemetryManager | None = getattr(request.app.state, "telemetry", None)
    if manager is not None:
        return manager
    return TelemetryManager(
        enabled=bool(settings.langfuse_public_key and settings.langfuse_secret_key),
        public_key=settings.langfuse_public_key,
        secret_key=settings.langfuse_secret_key,
        base_url=settings.langfuse_base_url,
    )


TelemetryDep = Annotated[TelemetryManager, Depends(get_telemetry_manager)]


def get_artifact_repository(db: DatabaseDep) -> ArtifactRepository:
    """Construct `ArtifactRepository` bound to the current application database."""
    return ArtifactRepository(db)


ArtifactRepoDep = Annotated[ArtifactRepository, Depends(get_artifact_repository)]


def get_evidence_repository(db: DatabaseDep) -> EvidenceRepository:
    """Construct `EvidenceRepository` bound to the current application database."""
    return EvidenceRepository(db)


EvidenceRepoDep = Annotated[EvidenceRepository, Depends(get_evidence_repository)]


def get_run_repository(db: DatabaseDep) -> ExtractionRunRepository:
    """Construct `ExtractionRunRepository` bound to the current application database."""
    return ExtractionRunRepository(db)


RunRepoDep = Annotated[ExtractionRunRepository, Depends(get_run_repository)]


def get_acquisition_service(
    http_client: HttpClientDep,
    settings: SettingsDep,
    artifact_repo: ArtifactRepoDep,
) -> ArtifactAcquisitionService:
    """Construct SSRF-safe `ArtifactAcquisitionService` for source retrieval."""
    return ArtifactAcquisitionService(
        http=http_client,
        settings=settings,
        repo=artifact_repo,
    )


def get_extractor(settings: SettingsDep) -> ExtractorProtocol:
    """Construct Gemini structured extractor instance."""
    return GeminiEvidenceExtractor(settings)


def get_ingestion_workflow(
    paper_repo: PaperRepoDep,
    artifact_repo: ArtifactRepoDep,
    evidence_repo: EvidenceRepoDep,
    run_repo: RunRepoDep,
    acquisition: Annotated[ArtifactAcquisitionService, Depends(get_acquisition_service)],
    extractor: Annotated[ExtractorProtocol, Depends(get_extractor)],
    telemetry: TelemetryDep,
) -> Any:
    """Assemble compiled LangGraph ingestion workflow from request dependencies."""
    return build_ingestion_workflow(
        paper_repo=paper_repo,
        artifact_repo=artifact_repo,
        evidence_repo=evidence_repo,
        run_repo=run_repo,
        acquisition=acquisition,
        extractor=extractor,
        telemetry=telemetry,
    )


IngestionWorkflowDep = Annotated[Any, Depends(get_ingestion_workflow)]
