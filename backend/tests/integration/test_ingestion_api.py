from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pymupdf
import pytest

from app.api.deps import (
    get_artifact_repository,
    get_evidence_repository,
    get_ingestion_workflow,
    get_paper_repository,
    get_run_repository,
)
from app.core.config import Settings
from app.core.telemetry import TelemetryManager
from app.ingestion.acquisition import ArtifactAcquisitionService
from app.ingestion.extractor import ExtractedEvidenceCandidate, ExtractionBatchSchema
from app.ingestion.workflow import build_ingestion_workflow
from app.main import create_app
from app.models.condition import ExecutionConditionEnvelope
from app.models.paper import OpenAccessInfo, PaperDocument, PaperIdentifiers
from app.repositories.artifacts import ArtifactRepository
from app.repositories.evidence import EvidenceRepository
from app.repositories.papers import PaperRepository
from app.repositories.runs import ExtractionRunRepository


def _build_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 96), text, fontsize=11)
    raw = doc.tobytes()
    doc.close()
    return raw


class _StubExtractor:
    model_id = "gemini-2.5-flash"

    def __init__(self, batch: ExtractionBatchSchema) -> None:
        self._batch = batch

    async def extract(
        self,
        *,
        paper_title: str,
        guarded_chunks_text: str,
    ) -> ExtractionBatchSchema:
        _ = (paper_title, guarded_chunks_text)
        return self._batch


@pytest.mark.asyncio
async def test_ingest_paper_list_evidence_and_trace_record_endpoints(
    tmp_path: Any,
) -> None:
    paper = PaperDocument(
        canonical_key="doi:10.1000/paged-attn",
        title="PagedAttention Serving Study",
        identifiers=PaperIdentifiers(doi="10.1000/paged-attn"),
        oa_status=OpenAccessInfo(is_oa=True, oa_url="https://arxiv.org/pdf/2309.06180"),
    )
    papers_store: dict[str, dict[str, Any]] = {paper.id: paper.to_mongo()}
    artifacts_store: dict[str, dict[str, Any]] = {}
    chunks_store: dict[str, dict[str, Any]] = {}
    evidence_store: dict[str, dict[str, Any]] = {}
    runs_store: dict[str, dict[str, Any]] = {}

    async def p_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        return papers_store.get(q.get("_id", ""))

    async def a_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        for row in artifacts_store.values():
            if row["paper_id"] == q.get("paper_id") and row["sha256"] == q.get("sha256"):
                return row
        return None

    async def a_insert_one(doc: dict[str, Any]) -> None:
        artifacts_store[doc["_id"]] = doc

    async def c_insert_many(docs: list[dict[str, Any]]) -> None:
        for d in docs:
            chunks_store[d["_id"]] = d

    async def c_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        return chunks_store.get(q.get("_id", ""))

    class _FakeCursor:
        def __init__(self, rows: list[dict[str, Any]]) -> None:
            self._rows = rows

        def sort(self, *_args: Any, **_kwargs: Any) -> "_FakeCursor":
            return self

        async def to_list(self, length: int = 100) -> list[dict[str, Any]]:
            return self._rows[:length]

    def c_find(q: dict[str, Any]) -> _FakeCursor:
        rows = [d for d in chunks_store.values() if d["artifact_id"] == q["artifact_id"]]
        return _FakeCursor(rows)

    async def e_insert_many(docs: list[dict[str, Any]]) -> None:
        for d in docs:
            evidence_store[d["_id"]] = d

    def e_find(q: dict[str, Any]) -> _FakeCursor:
        rows: list[dict[str, Any]] = []
        for row in evidence_store.values():
            if row["paper_id"] != q.get("paper_id"):
                continue
            if (
                "conditions.precision" in q
                and row["conditions"]["precision"] != q["conditions.precision"]
            ):
                continue
            if (
                "review_history.status" in q
                and row["review_history"]["status"] != q["review_history.status"]
            ):
                continue
            if (
                "measurement.metric_name" in q
                and row["measurement"]["metric_name"] != q["measurement.metric_name"]
            ):
                continue
            rows.append(row)
        return _FakeCursor(rows)

    async def e_find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        return evidence_store.get(q.get("_id", ""))

    async def r_insert_one(doc: dict[str, Any]) -> None:
        runs_store[doc["_id"]] = doc

    async def r_update_one(filt: dict[str, Any], upd: dict[str, Any]) -> None:
        runs_store[filt["_id"]].update(upd.get("$set", {}))

    p_col = MagicMock(find_one=AsyncMock(side_effect=p_find_one))
    a_col = MagicMock(
        find_one=AsyncMock(side_effect=a_find_one),
        insert_one=AsyncMock(side_effect=a_insert_one),
        update_one=AsyncMock(),
    )
    c_col = MagicMock(
        insert_many=AsyncMock(side_effect=c_insert_many),
        find=MagicMock(side_effect=c_find),
        find_one=AsyncMock(side_effect=c_find_one),
    )
    e_col = MagicMock(
        insert_many=AsyncMock(side_effect=e_insert_many),
        find=MagicMock(side_effect=e_find),
        find_one=AsyncMock(side_effect=e_find_one),
    )
    r_col = MagicMock(
        insert_one=AsyncMock(side_effect=r_insert_one),
        update_one=AsyncMock(side_effect=r_update_one),
    )
    collections = {
        "papers": p_col,
        "source_artifacts": a_col,
        "document_chunks": c_col,
        "evidence_records": e_col,
        "extraction_runs": r_col,
    }
    db = MagicMock()
    db.__getitem__.side_effect = collections.__getitem__

    quote = "PagedAttention reaches 24.3 tokens/s throughput on A100 FP16."
    pdf_bytes = _build_pdf_bytes(f"DOI: 10.1000/paged-attn\n{quote}")

    async def stub_dns(_host: str, _port: int) -> list[str]:
        return ["151.101.1.195"]

    http = httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda _req: httpx.Response(
                200,
                content=pdf_bytes,
                headers={"Content-Type": "application/pdf"},
            )
        )
    )
    settings = Settings(_env_file=None, artifact_storage_dir=tmp_path)
    paper_repo = PaperRepository(db)
    artifact_repo = ArtifactRepository(db)
    evidence_repo = EvidenceRepository(db)
    run_repo = ExtractionRunRepository(db)
    acquisition = ArtifactAcquisitionService(
        http=http,
        settings=settings,
        repo=artifact_repo,
        url_resolver=stub_dns,
    )

    class _DynamicExtractor(_StubExtractor):
        async def extract(
            self,
            *,
            paper_title: str,
            guarded_chunks_text: str,
        ) -> ExtractionBatchSchema:
            _ = paper_title
            # Extract actual persisted chunk_id from <untrusted_source_document chunk_id="...">
            marker = 'chunk_id="'
            start = guarded_chunks_text.index(marker) + len(marker)
            chunk_id = guarded_chunks_text[start : guarded_chunks_text.index('"', start)]
            return ExtractionBatchSchema(
                items=[
                    ExtractedEvidenceCandidate(
                        verbatim_quote=quote,
                        chunk_id=chunk_id,
                        claim_category="throughput",
                        metric_name="throughput",
                        numeric_value=24.3,
                        unit="tokens/s",
                        aggregation="mean",
                        location_label="Page 1",
                        conditions=ExecutionConditionEnvelope(
                            model_name="LLaMA-13B",
                            precision="FP16",
                            hardware_sku="A100",
                            serving_engine="vLLM",
                            batch_policy="continuous",
                            isl=512,
                            osl=128,
                            kv_cache_precision="FP16",
                            warmup_iters=5,
                        ),
                    )
                ]
            )

    graph = build_ingestion_workflow(
        paper_repo=paper_repo,
        artifact_repo=artifact_repo,
        evidence_repo=evidence_repo,
        run_repo=run_repo,
        acquisition=acquisition,
        extractor=_DynamicExtractor(ExtractionBatchSchema()),
        telemetry=TelemetryManager(enabled=False),
    )

    app = create_app(init_db=False, settings=settings)
    app.dependency_overrides[get_paper_repository] = lambda: paper_repo
    app.dependency_overrides[get_artifact_repository] = lambda: artifact_repo
    app.dependency_overrides[get_evidence_repository] = lambda: evidence_repo
    app.dependency_overrides[get_run_repository] = lambda: run_repo
    app.dependency_overrides[get_ingestion_workflow] = lambda: graph

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        ) as api:
            ingest_resp = await api.post(f"/api/v1/papers/{paper.id}/ingest", json={})
            assert ingest_resp.status_code == 200, ingest_resp.text
            ingest_body = ingest_resp.json()
            assert ingest_body["status"] == "completed"
            assert ingest_body["records_count"] == 1
            assert ingest_body["schema_checked_count"] == 1
            assert ingest_body["flagged_count"] == 0

            list_resp = await api.get(
                f"/api/v1/papers/{paper.id}/evidence",
                params={"precision": "FP16", "status": "schema_checked"},
            )
            assert list_resp.status_code == 200
            records = list_resp.json()
            assert len(records) == 1
            record_id = records[0]["_id"]

            trace_resp = await api.get(f"/api/v1/evidence/{record_id}")
            assert trace_resp.status_code == 200
            trace_body = trace_resp.json()
            assert trace_body["record"]["_id"] == record_id
            assert trace_body["record"]["measurement"]["numeric_value"] == 24.3
            expected_chunk_id = trace_body["record"]["source_evidence"]["chunk_id"]
            assert trace_body["chunk"]["_id"] == expected_chunk_id
            assert quote in trace_body["chunk"]["text"]

            missing_resp = await api.get("/api/v1/evidence/nonexistent-id")
            assert missing_resp.status_code == 404

            missing_paper_ev = await api.get("/api/v1/papers/nonexistent/evidence")
            assert missing_paper_ev.status_code == 404

            missing_paper_ing = await api.post("/api/v1/papers/nonexistent/ingest", json={})
            assert missing_paper_ing.status_code == 404

            blocked_resp = await api.post(
                f"/api/v1/papers/{paper.id}/ingest",
                json={"explicit_url": "http://127.0.0.1/secret.pdf"},
            )
            assert blocked_resp.status_code == 422
    finally:
        await http.aclose()
