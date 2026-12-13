import asyncio
from datetime import datetime
from typing import Any

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from app.api.deps import get_current_user
from app.core.config import Settings
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.main import create_app
from app.models.user import UserDocument


class _InMemoryCursor:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = list(rows)
        self._idx = 0

    def sort(self, field: Any, direction: int = 1) -> "_InMemoryCursor":
        if isinstance(field, str):
            self._rows.sort(
                key=lambda r: str(r.get(field, "")),
                reverse=(direction < 0),
            )
        return self

    def limit(self, n: int) -> "_InMemoryCursor":
        self._rows = self._rows[:n]
        return self

    async def to_list(self, length: int = 100) -> list[dict[str, Any]]:
        return self._rows[:length]

    def __aiter__(self) -> "_InMemoryCursor":
        self._idx = 0
        return self

    async def __anext__(self) -> dict[str, Any]:
        if self._idx >= len(self._rows):
            raise StopAsyncIteration
        row = self._rows[self._idx]
        self._idx += 1
        return row


class _InMemoryCollection:
    def __init__(self) -> None:
        self.docs: list[dict[str, Any]] = []

    @staticmethod
    def _matches(doc: dict[str, Any], filt: dict[str, Any]) -> bool:
        for k, v in filt.items():
            if isinstance(v, dict) and "$gt" in v:
                val = doc.get(k)
                if not isinstance(val, datetime) or val <= v["$gt"]:
                    return False
            elif doc.get(k) != v:
                return False
        return True

    async def find_one(self, filt: dict[str, Any]) -> dict[str, Any] | None:
        for d in self.docs:
            if self._matches(d, filt):
                return d
        return None

    def find(self, filt: dict[str, Any]) -> _InMemoryCursor:
        return _InMemoryCursor([d for d in self.docs if self._matches(d, filt)])

    async def count_documents(self, filt: dict[str, Any]) -> int:
        return sum(1 for d in self.docs if self._matches(d, filt))

    async def insert_one(self, doc: dict[str, Any]) -> None:
        self.docs.append(dict(doc))

    async def insert_many(self, docs: list[dict[str, Any]]) -> None:
        for d in docs:
            self.docs.append(dict(d))

    async def update_one(self, filt: dict[str, Any], upd: dict[str, Any]) -> None:
        for d in self.docs:
            if self._matches(d, filt):
                if "$set" in upd:
                    d.update(upd["$set"])
                return

    async def find_one_and_update(
        self,
        filt: dict[str, Any],
        upd: dict[str, Any],
        *,
        upsert: bool = False,
        return_document: Any = None,  # noqa: ARG002
    ) -> dict[str, Any] | None:
        for d in self.docs:
            if self._matches(d, filt):
                if "$set" in upd:
                    d.update(upd["$set"])
                return d
        if not upsert:
            return None
        new_doc: dict[str, Any] = dict(filt)
        if "$setOnInsert" in upd:
            new_doc.update(upd["$setOnInsert"])
        if "$set" in upd:
            new_doc.update(upd["$set"])
        self.docs.append(new_doc)
        return new_doc


class _InMemoryDatabase:
    def __init__(self) -> None:
        self.cols: dict[str, _InMemoryCollection] = {}

    def __getitem__(self, name: str) -> _InMemoryCollection:
        if name not in self.cols:
            self.cols[name] = _InMemoryCollection()
        return self.cols[name]


@pytest.mark.asyncio
async def test_unified_literature_e2e_search_partial_failure_rights_and_rag_chunks(
    tmp_path: Any,
) -> None:
    db = _InMemoryDatabase()
    settings = Settings(
        openalex_api_key="oa-test-secret",
        crossref_mailto="research@example.org",
        ncbi_tool_email="research@example.org",
        unpaywall_email="research@example.org",
        artifact_storage_dir=tmp_path / "artifacts",
        literature_max_retries=0,
    )

    sample_jats_xml = b"""<?xml version="1.0"?>
    <article>
      <body>
        <sec>
          <title>Results</title>
          <p>
            Regular aerobic exercise reduced systolic blood pressure by 6.2 mmHg across
            12-week trials (10.1001/jama.2024.0002).
          </p>
        </sec>
      </body>
    </article>"""

    def mock_transport(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host == "api.openalex.org":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": "https://openalex.org/W777777",
                            "doi": "https://doi.org/10.1001/jama.2024.0002",
                            "title": "Aerobic Activity Effects on Hypertension",
                            "publication_year": 2024,
                            "cited_by_count": 19,
                            "open_access": {"is_oa": True},
                            "best_oa_location": {"license": "cc-by"},
                            "locations": [],
                        }
                    ]
                },
            )
        if host == "eutils.ncbi.nlm.nih.gov":
            return httpx.Response(503, text="Upstream busy")
        if host == "www.ebi.ac.uk":
            if request.url.path.endswith("/fullTextXML"):
                return httpx.Response(200, content=sample_jats_xml)
            return httpx.Response(
                200,
                json={
                    "resultList": {
                        "result": [
                            {
                                "pmid": "39000002",
                                "pmcid": "PMC2220002",
                                "doi": "10.1001/jama.2024.0002",
                                "title": "Aerobic Activity Effects on Hypertension",
                                "pubYear": "2024",
                                "isOpenAccess": "Y",
                                "inEPMC": "Y",
                                "abstractText": "Hypertension exercise intervention abstract.",
                            }
                        ]
                    }
                },
            )
        if host == "api.crossref.org":
            return httpx.Response(200, json={"message": {"items": []}})
        if host == "api.semanticscholar.org":
            return httpx.Response(200, json={"data": []})
        if host == "api.unpaywall.org":
            return httpx.Response(404, json={"error": True})
        return httpx.Response(404)

    app = create_app(init_db=False, settings=settings)
    app.state.mongo_client = type("C", (), {"get_database": lambda _s, _n: db})()
    app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(mock_transport))
    app.state.literature_registry = LiteratureProviderRegistry(
        http=app.state.http_client, settings=settings
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Unauthenticated request must be rejected cleanly
        unauth = await ac.get("/api/v1/literature/providers")
        assert unauth.status_code == 401

        test_user = UserDocument(
            email="ada@example.org",
            first_name="Ada",
            last_name="Lovelace",
            full_name="Ada Lovelace",
            username="adalovelace",
        )
        app.dependency_overrides[get_current_user] = lambda: test_user
        headers: dict[str, str] = {}

        prov_res = await ac.get("/api/v1/literature/providers", headers=headers)
        assert prov_res.status_code == 200
        assert len(prov_res.json()) == 7
        assert "oa-test-secret" not in prov_res.text

        search_res = await ac.post(
            "/api/v1/literature/search",
            headers=headers,
            json={
                "query": "effects of regular physical activity on blood pressure in hypertension",
                "limit": 10,
            },
        )
        assert search_res.status_code == 200
        body = search_res.json()
        assert body["domain"] == "biomedical"
        assert body["partial_failure"] is True
        assert any(f["provider"] == "pubmed" for f in body["provider_failures"])
        assert body["total_results"] == 1

        paper_id = body["items"][0]["paper"]["_id"]
        assert body["items"][0]["paper"]["identifiers"]["pmcid"] == "PMC2220002"
        assert body["items"][0]["access_rights"]["access_status"] == "open_access"
        assert body["items"][0]["access_rights"]["ai_processing_permitted"] == "allowed"

        cached_res = await ac.post(
            "/api/v1/literature/search",
            headers=headers,
            json={
                "query": "effects of regular physical activity on blood pressure in hypertension",
                "limit": 10,
            },
        )
        assert cached_res.status_code == 200
        assert cached_res.json()["cache_hit"] is True

        ret_res = await ac.post(
            f"/api/v1/literature/papers/{paper_id}/retrieve",
            headers=headers,
            json={"run_rag_extraction": False},
        )
        assert ret_res.status_code == 202
        job_id = ret_res.json()["job"]["_id"]

        poll_json: dict[str, Any] = {}
        for _ in range(30):
            poll = await ac.get(f"/api/v1/literature/jobs/{job_id}", headers=headers)
            poll_json = poll.json()
            if poll_json["status"] in {"completed", "failed"}:
                break
            await asyncio.sleep(0.05)

        assert poll_json["status"] == "completed"
        assert poll_json["chunks_created"] >= 1

        detail = await ac.get(f"/api/v1/literature/papers/{paper_id}", headers=headers)
        assert detail.status_code == 200
        assert detail.json()["fulltext_chunks_count"] >= 1
        assert len(detail.json()["sources"]) >= 2

        hist = await ac.get("/api/v1/literature/history", headers=headers)
        assert hist.status_code == 200
        assert len(hist.json()) == 1

    await app.state.http_client.aclose()
