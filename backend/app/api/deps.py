import secrets
from typing import Annotated, Any

import httpx
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.auth import AuthTokenError, decode_access_token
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
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.literature.services.fulltext_retrieval import FulltextRetrievalService
from app.literature.services.literature_search import UnifiedLiteratureSearchService
from app.memory.orchestrator import MemoryOrchestrator
from app.models.user import UserDocument
from app.repositories.artifacts import ArtifactRepository
from app.repositories.auth import AuthRepository
from app.repositories.evidence import EvidenceRepository
from app.repositories.literature import LiteratureRepository
from app.repositories.memory import MemoryRepository
from app.repositories.papers import PaperRepository
from app.repositories.runs import ExtractionRunRepository
from app.repositories.search import SearchRepository
from app.repositories.watchlists import WatchlistRepository
from app.repositories.workspaces import WorkspaceRepository

_BEARER_SCHEME = HTTPBearer(auto_error=False)


def get_request_settings(request: Request) -> Settings:
    """Resolve app-scoped settings from application state, falling back to defaults."""
    app_settings: Settings | None = getattr(request.app.state, "settings", None)
    return app_settings if app_settings is not None else get_settings()


SettingsDep = Annotated[Settings, Depends(get_request_settings)]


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


def get_auth_repository(db: DatabaseDep) -> AuthRepository:
    """Construct `AuthRepository` bound to the current application database."""
    return AuthRepository(db)


AuthRepoDep = Annotated[AuthRepository, Depends(get_auth_repository)]


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_BEARER_SCHEME)],
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> UserDocument:
    """Validate Bearer JWT or HttpOnly `el_access` cookie (with CSRF check on writes)."""
    bearer_token = credentials.credentials if credentials and credentials.credentials else None
    cookie_token = request.cookies.get("el_access")
    raw_token = bearer_token or cookie_token
    if not raw_token:
        headers = {"WWW-Authenticate": "Bearer"}
        if not request.cookies.get("el_refresh"):
            headers["X-Session-Refresh"] = "unavailable"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers=headers,
        )

    if bearer_token is None and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        csrf_cookie = request.cookies.get("el_csrf") or ""
        csrf_header = request.headers.get("X-CSRF-Token") or ""
        if (
            not csrf_cookie
            or not csrf_header
            or not secrets.compare_digest(csrf_cookie, csrf_header)
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token missing or invalid",
            )

    try:
        claims = decode_access_token(raw_token, secret=settings.jwt_secret_key)
    except AuthTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = await auth_repo.get_user_by_id(claims.sub)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account unavailable",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUserDep = Annotated[UserDocument, Depends(get_current_user)]


async def require_curator(current_user: CurrentUserDep) -> UserDocument:
    """Enforce curator role for human verification state transitions."""
    if current_user.role != "curator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Curator privileges required for review updates",
        )
    return current_user


CuratorUserDep = Annotated[UserDocument, Depends(require_curator)]


def get_search_repository(db: DatabaseDep) -> SearchRepository:
    """Construct `SearchRepository` bound to the current application database."""
    return SearchRepository(db)


SearchRepoDep = Annotated[SearchRepository, Depends(get_search_repository)]


def get_watchlist_repository(db: DatabaseDep) -> WatchlistRepository:
    """Construct `WatchlistRepository` bound to the current application database."""
    return WatchlistRepository(db)


WatchlistRepoDep = Annotated[WatchlistRepository, Depends(get_watchlist_repository)]


def get_workspace_repository(db: DatabaseDep) -> WorkspaceRepository:
    """Construct `WorkspaceRepository` bound to the current application database."""
    return WorkspaceRepository(db)


WorkspaceRepoDep = Annotated[WorkspaceRepository, Depends(get_workspace_repository)]


def get_literature_repository(db: DatabaseDep) -> LiteratureRepository:
    """Construct `LiteratureRepository` bound to the current application database."""
    return LiteratureRepository(db)


LiteratureRepoDep = Annotated[LiteratureRepository, Depends(get_literature_repository)]


def get_literature_registry(
    request: Request,
    http_client: HttpClientDep,
    settings: SettingsDep,
) -> LiteratureProviderRegistry:
    """Return lifespan-managed `LiteratureProviderRegistry` or build one on demand."""
    reg: LiteratureProviderRegistry | None = getattr(request.app.state, "literature_registry", None)
    if reg is None:
        reg = LiteratureProviderRegistry(http=http_client, settings=settings)
        request.app.state.literature_registry = reg
    return reg


LiteratureRegistryDep = Annotated[LiteratureProviderRegistry, Depends(get_literature_registry)]


def get_literature_search_service(
    registry: LiteratureRegistryDep,
    paper_repo: PaperRepoDep,
    lit_repo: LiteratureRepoDep,
    settings: SettingsDep,
) -> UnifiedLiteratureSearchService:
    """Construct `UnifiedLiteratureSearchService`."""
    return UnifiedLiteratureSearchService(
        registry=registry,
        paper_repo=paper_repo,
        lit_repo=lit_repo,
        settings=settings,
    )


LiteratureSearchDep = Annotated[
    UnifiedLiteratureSearchService, Depends(get_literature_search_service)
]


def get_fulltext_retrieval_service(
    registry: LiteratureRegistryDep,
    paper_repo: PaperRepoDep,
    lit_repo: LiteratureRepoDep,
    artifact_repo: ArtifactRepoDep,
    http_client: HttpClientDep,
    settings: SettingsDep,
    workflow: IngestionWorkflowDep,
) -> FulltextRetrievalService:
    """Construct `FulltextRetrievalService` connected to existing RAG workflow."""
    return FulltextRetrievalService(
        registry=registry,
        paper_repo=paper_repo,
        lit_repo=lit_repo,
        artifact_repo=artifact_repo,
        acquisition=ArtifactAcquisitionService(
            http=http_client,
            settings=settings,
            repo=artifact_repo,
        ),
        settings=settings,
        workflow=workflow,
    )


FulltextRetrievalDep = Annotated[FulltextRetrievalService, Depends(get_fulltext_retrieval_service)]


def get_memory_repository(db: DatabaseDep) -> MemoryRepository:
    """Construct `MemoryRepository` bound to the current application database."""
    return MemoryRepository(db)


MemoryRepoDep = Annotated[MemoryRepository, Depends(get_memory_repository)]


def get_memory_orchestrator(
    repo: MemoryRepoDep,
    settings: SettingsDep,
) -> MemoryOrchestrator:
    """Construct `MemoryOrchestrator` wired to MongoDB repository and Mem0 provider."""
    return MemoryOrchestrator(repo=repo, settings=settings)


MemoryOrchDep = Annotated[MemoryOrchestrator, Depends(get_memory_orchestrator)]
