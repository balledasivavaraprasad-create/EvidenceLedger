from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.api.deps import get_evidence_repository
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
from app.repositories.evidence import EvidenceRepository


@pytest.mark.asyncio
async def test_compare_and_pareto_endpoints() -> None:
    r1 = EvidenceRecordDocument(
        _id="rec-1",
        paper_id="paper-1",
        extraction_run_id="run-1",
        claim=ClaimAnchor(
            verbatim_quote="18.4 ms/tok TPOT p50",
            chunk_id="chunk-1",
            char_span=[0, 20],
            claim_category="latency",
        ),
        measurement=ReportedMeasurement(
            metric_name="TPOT_p50", numeric_value=18.4, unit="ms/tok", aggregation="p50"
        ),
        conditions=ExecutionConditionEnvelope(
            model_name="LLaMA-3-70B",
            precision="BF16",
            hardware_sku="H100",
            gpu_count=8,
            batch_policy="continuous",
            batch_size=16,
            isl=1024,
            osl=256,
            warmup_iters=5,
            kv_cache_precision="BF16",
        ),
        source_evidence=SourceCoordinate(
            artifact_id="art-1", chunk_id="chunk-1", page_number=4, location_label="Table B"
        ),
        review_history=ReviewHistory(
            status="schema_checked",
            extraction_run_id="run-1",
            grounding_checks=GroundingChecks(
                value_found_in_source=True, quote_found_in_source=True
            ),
        ),
    )
    r2 = r1.model_copy(
        update={
            "id": "rec-2",
            "measurement": ReportedMeasurement(
                metric_name="TPOT_p50", numeric_value=13.5, unit="ms/tok", aggregation="p50"
            ),
            "conditions": r1.conditions.model_copy(update={"precision": "FP8"}),
        }
    )
    r3_mismatch = r1.model_copy(
        update={
            "id": "rec-3",
            "measurement": ReportedMeasurement(
                metric_name="TPOT_p50", numeric_value=52.0, unit="ms/tok", aggregation="p50"
            ),
            "conditions": r1.conditions.model_copy(
                update={"batch_policy": "static", "batch_size": 128}
            ),
        }
    )
    r1_thr = r1.model_copy(
        update={
            "id": "rec-1-thr",
            "measurement": ReportedMeasurement(
                metric_name="throughput_per_gpu",
                numeric_value=540.0,
                unit="tok/s",
                aggregation="mean",
            ),
        }
    )
    r2_thr = r2.model_copy(
        update={
            "id": "rec-2-thr",
            "measurement": ReportedMeasurement(
                metric_name="throughput_per_gpu",
                numeric_value=920.0,
                unit="tok/s",
                aggregation="mean",
            ),
        }
    )

    store = {r.id: r.to_mongo() for r in (r1, r2, r3_mismatch, r1_thr, r2_thr)}

    class _FakeCursor:
        def __init__(self, rows: list[dict[str, Any]]) -> None:
            self._rows = rows

        def sort(self, *_args: Any, **_kwargs: Any) -> "_FakeCursor":
            return self

        async def to_list(self, length: int = 500) -> list[dict[str, Any]]:
            return self._rows[:length]

    async def find_one(q: dict[str, Any]) -> dict[str, Any] | None:
        return store.get(q.get("_id", ""))

    def find(q: dict[str, Any]) -> _FakeCursor:
        if "_id" in q and "$in" in q["_id"]:
            ids = set(q["_id"]["$in"])
            return _FakeCursor([row for k, row in store.items() if k in ids])
        return _FakeCursor([row for row in store.values() if row["paper_id"] == q.get("paper_id")])

    db = MagicMock()
    db.__getitem__.return_value = MagicMock(
        find_one=AsyncMock(side_effect=find_one),
        find=MagicMock(side_effect=find),
    )

    app = create_app(init_db=False, settings=Settings(_env_file=None))
    app.dependency_overrides[get_evidence_repository] = lambda: EvidenceRepository(db)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as api:
        cmp_resp = await api.post(
            "/api/v1/compare",
            json={
                "baseline_record_id": "rec-1",
                "candidate_record_ids": ["rec-2", "rec-3"],
                "require_same_precision": False,
            },
        )
        assert cmp_resp.status_code == 200
        body = cmp_resp.json()
        assert len(body["assessments"]) == 2
        by_id = {item["candidate_record_id"]: item for item in body["assessments"]}
        assert by_id["rec-2"]["compatible"] is True
        assert by_id["rec-3"]["compatible"] is False

        pareto_resp = await api.post(
            "/api/v1/compare/pareto",
            json={
                "record_ids": ["rec-1", "rec-1-thr", "rec-2", "rec-2-thr", "rec-3"],
                "x_metric": "TPOT_p50",
                "y_metric": "throughput_per_gpu",
            },
        )
        assert pareto_resp.status_code == 200
        p_body = pareto_resp.json()
        assert len(p_body["compatible_points"]) == 2
        assert any(pt["on_frontier"] for pt in p_body["compatible_points"])
