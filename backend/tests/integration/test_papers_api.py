import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.api.deps import get_paper_registry, get_paper_repository
from app.core.config import Settings
from app.ingestion.providers.arxiv import ArxivClient
from app.ingestion.providers.base import AsyncRateLimiter
from app.ingestion.providers.crossref import CrossrefClient
from app.ingestion.providers.openalex import OpenAlexClient
from app.ingestion.providers.unpaywall import UnpaywallClient
from app.ingestion.registry import PaperRegistryService
from app.main import create_app
from app.repositories.papers import PaperRepository


@pytest.mark.asyncio
async def test_resolve_and_get_paper_endpoints() -> None:
    stored: dict[str, dict[str, Any]] = {}

    col = MagicMock()

    async def find_one_fn(query: dict[str, Any]) -> dict[str, Any] | None:
        if "_id" in query:
            return stored.get(query["_id"])
        for doc in stored.values():
            for clause in query.get("$or", []):
                if "identifiers.arxiv_id" in clause and (
                    doc["identifiers"].get("arxiv_id") == clause["identifiers.arxiv_id"]
                ):
                    return doc
        return None

    async def upsert_fn(
        _filter: dict[str, Any], update: dict[str, Any], **_kw: Any
    ) -> dict[str, Any]:
        doc_id = update["$setOnInsert"]["_id"]
        doc = {
            "_id": doc_id,
            "created_at": update["$setOnInsert"]["created_at"],
            **update["$set"],
        }
        stored[doc_id] = doc
        return doc

    col.find_one = AsyncMock(side_effect=find_one_fn)
    col.find_one_and_update = AsyncMock(side_effect=upsert_fn)

    db = MagicMock()
    db.__getitem__.return_value = col

    atom_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>http://arxiv.org/abs/2402.99999v1</id>
        <published>2024-02-15T12:00:00Z</published>
        <title>KV Cache Compression Study</title>
        <summary>Benchmarks under continuous batching.</summary>
        <author><name>Alan Turing</name></author>
        <link title="pdf" href="https://arxiv.org/pdf/2402.99999v1" rel="related"/>
      </entry>
    </feed>"""

    def handler(request: httpx.Request) -> httpx.Response:
        if "export.arxiv.org" in str(request.url):
            return httpx.Response(200, text=atom_xml)
        return httpx.Response(404, content=json.dumps({"message": "not found"}))

    settings = Settings(_env_file=None, arxiv_min_interval_sec=0.0)
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    repo = PaperRepository(db)
    service = PaperRegistryService(
        repo=repo,
        crossref=CrossrefClient(http, settings),
        openalex=OpenAlexClient(http, settings),
        arxiv=ArxivClient(http, settings, AsyncRateLimiter(0.0)),
        unpaywall=UnpaywallClient(http, settings),
    )

    app = create_app(init_db=False)
    app.dependency_overrides[get_paper_registry] = lambda: service
    app.dependency_overrides[get_paper_repository] = lambda: repo

    transport = httpx.ASGITransport(app=app)
    async with http, httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resolve_res = await client.post(
            "/api/v1/papers/resolve",
            json={"identifier": "arXiv:2402.99999v1"},
        )
        assert resolve_res.status_code == 200
        paper_data = resolve_res.json()
        assert paper_data["title"] == "KV Cache Compression Study"
        assert paper_data["canonical_key"] == "arxiv:2402.99999v1"

        get_res = await client.get(f"/api/v1/papers/{paper_data['_id']}")
        assert get_res.status_code == 200
        assert get_res.json()["identifiers"]["arxiv_id"] == "2402.99999v1"
