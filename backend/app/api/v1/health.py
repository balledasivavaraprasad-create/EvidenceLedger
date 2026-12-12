from typing import Literal

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.api.deps import MongoClientDep
from app.core.db import ping_database

router = APIRouter(prefix="/health", tags=["health"])


class LivenessResponse(BaseModel):
    """Process liveness payload."""

    model_config = ConfigDict(extra="forbid")
    status: Literal["alive"]


class ReadinessResponse(BaseModel):
    """Dependency readiness payload."""

    model_config = ConfigDict(extra="forbid")
    status: Literal["ready", "degraded"]
    database: Literal["connected", "unavailable"]


@router.get("/live", response_model=LivenessResponse)
async def liveness() -> LivenessResponse:
    """Return 200 immediately when the FastAPI process can serve HTTP requests."""
    return LivenessResponse(status="alive")


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ReadinessResponse}},
)
async def readiness(client: MongoClientDep) -> ReadinessResponse | JSONResponse:
    """Verify MongoDB reachability via `admin.command('ping')`."""
    ok = await ping_database(client)
    if not ok:
        degraded = ReadinessResponse(status="degraded", database="unavailable")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=degraded.model_dump(),
        )
    return ReadinessResponse(status="ready", database="connected")
