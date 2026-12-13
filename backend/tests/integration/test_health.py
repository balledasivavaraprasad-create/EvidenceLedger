from unittest.mock import AsyncMock

import httpx
import pytest
from pymongo.errors import ServerSelectionTimeoutError

from app.api.deps import get_mongo_client
from app.main import create_app


@pytest.mark.asyncio
async def test_health_live_returns_ok() -> None:
    app = create_app(init_db=False)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


@pytest.mark.asyncio
async def test_health_ready_returns_ok_when_mongodb_pings() -> None:
    fake_client = AsyncMock()
    fake_client.admin.command = AsyncMock(return_value={"ok": 1.0})

    app = create_app(init_db=False)
    app.dependency_overrides[get_mongo_client] = lambda: fake_client

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/v1/health/ready")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ready"
    assert payload["database"] == "connected"
    fake_client.admin.command.assert_awaited_once_with("ping")


@pytest.mark.asyncio
async def test_health_ready_returns_503_when_mongodb_unreachable() -> None:
    fake_client = AsyncMock()
    fake_client.admin.command = AsyncMock(
        side_effect=ServerSelectionTimeoutError("connection refused")
    )

    app = create_app(init_db=False)
    app.dependency_overrides[get_mongo_client] = lambda: fake_client

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/api/v1/health/ready")

    assert response.status_code == 503
    payload = response.json()
    assert payload["status"] == "degraded"
    assert payload["database"] == "unavailable"
    assert "connection refused" not in response.text
