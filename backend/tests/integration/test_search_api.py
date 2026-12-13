from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.api.deps import get_search_repository
from app.core.config import Settings
from app.main import create_app
from app.models.condition import ExecutionConditionEnvelope
from app.models.evidence import (
    ClaimAnchor,
    EvidenceRecordDocument,
    GroundingChecks,
    ReportedMeasurement,
    ReviewHistory,
    SourceCoordinate,
)
from app.models.paper import PaperDocument, PaperIdentifiers, RetractionStatus
from app.repositories.search import SearchRepository


@pytest.mark.asyncio
async def test_search_papers_and_evidence_endpoints() -> None:
    p_active = PaperDocument(
        _id="p-active",
        canonical_key="doi:10.1000/spec-dec",
        identifiers=PaperIdentifiers(doi="10.1000/spec-dec"),
        title="Speculative Decoding with Draft Verification",
        abstract="Reduces decode latency under continuous batching on H100.",
        year=2025,
    )
    p_retracted = PaperDocument(
        _id="p-retracted",
        canonical_key="doi:10.1000/retracted-spec",
        identifiers=PaperIdentifiers(doi="10.1000/retracted-spec"),
        title="Retracted Speculative Decoding Claim",
        abstract="Should stay hidden unless include_retracted=true.",
        year=2025,
        retraction=RetractionStatus(is_retracted=True, notice_source="crossref"),
    )

    ev_fp8 = EvidenceRecordDocument(
        _id="ev-fp8",
        paper_id="p-active",
        extraction_run_id="run-1",
        claim=ClaimAnchor(
            verbatim_quote="TPOT p50 dropped to 15.1 ms/tok on H100 FP8.",
            chunk_id="chunk-1",
            char_span=[0, 44],
            claim_category="latency",
        ),
        measurement=ReportedMeasurement(
            metric_name="TPOT_p50", numeric_value=15.1, unit="ms/tok", aggregation="p50"
        ),
        conditions=ExecutionConditionEnvelope(
            model_name="LLaMA-3-70B",
            precision="FP8",
            hardware_sku="H100",
            batch_policy="continuous",
            isl=1024,
            osl=256,
        ),
        source_evidence=SourceCoordinate(
            artifact_id="art-1", chunk_id="chunk-1", page_number=4, location_label="Table 1"
        ),
        review_history=ReviewHistory(
            status="schema_checked",
            extraction_run_id="run-1",
            grounding_checks=GroundingChecks(
                value_found_in_source=True, quote_found_in_source=True
            ),
        ),
    )

    paper_docs = [p_active.to_mongo(), p_retracted.to_mongo()]
    ev_docs = [ev_fp8.to_mongo()]

    class _FakeCursor:
        def __init__(self, rows: list[dict[str, Any]]) -> None:
            self._rows = rows

        def sort(self, *_args: Any, **_kwargs: Any) -> "_FakeCursor":
            return self

        def skip(self, offset: int) -> "_FakeCursor":
            self._rows = self._rows[offset:]
            return self

        def limit(self, count: int) -> "_FakeCursor":
            self._rows = self._rows[:count]
            return self

        async def to_list(self, length: int = 100) -> list[dict[str, Any]]:
            return self._rows[:length]

    def match_doc(doc: dict[str, Any], filt: dict[str, Any]) -> bool:
        for key, val in filt.items():
            if key == "retraction.is_retracted":
                if doc["retraction"]["is_retracted"] != val:
                    return False
            elif key == "conditions.precision":
                if doc["conditions"]["precision"] != val:
                    return False
            elif key == "claim.claim_category":
                if doc["claim"]["claim_category"] != val:
                    return False
        return True

    def make_col(rows: list[dict[str, Any]]) -> MagicMock:
        col = MagicMock()
        col.count_documents = AsyncMock(
            side_effect=lambda q: sum(1 for d in rows if match_doc(d, q))
        )
        col.find = MagicMock(
            side_effect=lambda q: _FakeCursor([d for d in rows if match_doc(d, q)])
        )
        return col

    db = MagicMock()
    cols = {
        "papers": make_col(paper_docs),
        "evidence_records": make_col(ev_docs),
    }
    db.__getitem__.side_effect = cols.__getitem__

    app = create_app(init_db=False, settings=Settings(_env_file=None))
    app.dependency_overrides[get_search_repository] = lambda: SearchRepository(db)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as api:
        p_resp = await api.get("/api/v1/search/papers", params={"q": "Speculative"})
        assert p_resp.status_code == 200
        p_data = p_resp.json()
        assert p_data["total"] == 1
        assert p_data["items"][0]["_id"] == "p-active"

        p_all = await api.get(
            "/api/v1/search/papers", params={"q": "Speculative", "include_retracted": "true"}
        )
        assert p_all.status_code == 200
        assert p_all.json()["total"] == 2

        e_resp = await api.get(
            "/api/v1/search/evidence",
            params={"precision": "FP8", "claim_category": "latency", "hardware_sku": "H100"},
        )
        assert e_resp.status_code == 200
        e_data = e_resp.json()
        assert e_data["total"] == 1
        assert e_data["items"][0]["_id"] == "ev-fp8"
