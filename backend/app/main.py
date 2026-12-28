import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pymongo.errors import PyMongoError

from app.api.v1.auth import router as auth_router
from app.api.v1.comparability import router as comparability_router
from app.api.v1.evidence import router as evidence_router
from app.api.v1.health import router as health_router
from app.api.v1.literature import router as literature_router
from app.api.v1.memories import router as memories_router
from app.api.v1.papers import router as papers_router
from app.api.v1.search import router as search_router
from app.api.v1.watchlists import router as watchlists_router
from app.api.v1.workspaces import router as workspaces_router
from app.core.config import Settings, get_settings
from app.core.db import MongoClientType, build_mongo_client, close_mongo_client
from app.core.telemetry import TelemetryManager
from app.ingestion.providers.base import AsyncRateLimiter
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.memory.provider import build_memory_provider
from app.repositories.indexes import ensure_indexes
from app.research.durable_worker import DurableResearchWorker

_LOGGER = logging.getLogger(__name__)


def create_app(*, init_db: bool = True, settings: Settings | None = None) -> FastAPI:
    """Construct the EvidenceLedger FastAPI application with explicit lifespan state."""
    resolved_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI) -> AsyncGenerator[None]:
        app_instance.state.settings = resolved_settings
        app_instance.state.arxiv_rate_limiter = AsyncRateLimiter(
            resolved_settings.arxiv_min_interval_sec
        )
        telemetry = TelemetryManager(
            enabled=bool(
                resolved_settings.langfuse_public_key and resolved_settings.langfuse_secret_key
            ),
            public_key=resolved_settings.langfuse_public_key,
            secret_key=resolved_settings.langfuse_secret_key,
            base_url=resolved_settings.langfuse_base_url,
        )
        app_instance.state.telemetry = telemetry
        http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(resolved_settings.http_timeout_sec),
            follow_redirects=False,
        )
        app_instance.state.http_client = http_client
        literature_registry = LiteratureProviderRegistry(
            http=http_client, settings=resolved_settings
        )
        app_instance.state.literature_registry = literature_registry

        client: MongoClientType | None = None
        research_worker: DurableResearchWorker | None = None
        if init_db:
            client = build_mongo_client(resolved_settings)
            app_instance.state.mongo_client = client
            db = client.get_database(resolved_settings.mongodb_db_name)
            try:
                await ensure_indexes(db)
            except PyMongoError as exc:
                _LOGGER.warning("Deferred MongoDB index initialization: %s", type(exc).__name__)
            research_worker = DurableResearchWorker(
                db=db,
                settings=resolved_settings,
                registry=literature_registry,
                http_client=http_client,
                telemetry=telemetry,
            )
            await research_worker.start()
            app_instance.state.research_worker = research_worker
            memory_provider = build_memory_provider(resolved_settings)
            if not resolved_settings.memory_lazy_warmup:
                await memory_provider.warmup()
            app_instance.state.memory_provider = memory_provider
        else:
            app_instance.state.mongo_client = None
            app_instance.state.research_worker = None

        try:
            yield
        finally:
            if research_worker is not None:
                await research_worker.stop()
            await literature_registry.close_all()
            telemetry.shutdown()
            await http_client.aclose()
            if client is not None:
                await close_mongo_client(client)

    application = FastAPI(
        title=resolved_settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )
    application.state.settings = resolved_settings

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.app_cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
        expose_headers=["X-CSRF-Token", "X-Session-Refresh"],
    )

    v1_router = APIRouter(prefix="/api/v1")
    v1_router.include_router(auth_router)
    v1_router.include_router(comparability_router)
    v1_router.include_router(health_router)
    v1_router.include_router(literature_router)
    v1_router.include_router(memories_router)
    v1_router.include_router(papers_router)
    v1_router.include_router(evidence_router)
    v1_router.include_router(search_router)
    v1_router.include_router(watchlists_router)
    v1_router.include_router(workspaces_router)
    application.include_router(v1_router)

    return application


app = create_app()
