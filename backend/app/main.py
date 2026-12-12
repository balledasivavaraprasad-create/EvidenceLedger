from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health import router as health_router
from app.core.config import Settings, get_settings
from app.core.db import MongoClientType, build_mongo_client, close_mongo_client


def create_app(*, init_db: bool = True, settings: Settings | None = None) -> FastAPI:
    """Construct the EvidenceLedger FastAPI application with explicit lifespan state."""
    resolved_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI) -> AsyncGenerator[None]:
        app_instance.state.settings = resolved_settings
        client: MongoClientType | None = None
        if init_db:
            client = build_mongo_client(resolved_settings)
            app_instance.state.mongo_client = client
        else:
            app_instance.state.mongo_client = None

        try:
            yield
        finally:
            if client is not None:
                await close_mongo_client(client)

    application = FastAPI(
        title=resolved_settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.app_cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    v1_router = APIRouter(prefix="/api/v1")
    v1_router.include_router(health_router)
    application.include_router(v1_router)

    return application


app = create_app()
