from typing import Literal

from app.comparability.engine import assess_compatibility, compute_pareto_frontier
from app.models.condition import ExecutionConditionEnvelope
from app.models.evidence import (
    ClaimAnchor,
    EvidenceRecordDocument,
    GroundingChecks,
    ReportedMeasurement,
    ReviewHistory,
    SourceCoordinate,
)


def _make_record(
    rec_id: str,
    *,
    metric_name: str = "TPOT_p50",
    numeric_value: float = 18.4,
    unit: str = "ms/tok",
    aggregation: Literal["p50", "p95", "p99", "mean", "unspecified"] = "p50",
    model_name: str = "LLaMA-3-70B",
    precision: Literal["BF16", "FP8", "INT4", "FP16", "INT8", "unspecified"] = "BF16",
    hardware_sku: str = "H100",
    gpu_count: int = 8,
    batch_policy: Literal["continuous", "static", "bs=1", "unspecified"] = "continuous",
    batch_size: int | None = 16,
    isl: int | None = 1024,
    osl: int | None = 256,
    serving_engine: str | None = "vLLM",
    warmup_iters: int | None = 5,
    kv_cache_precision: str | None = "BF16",
) -> EvidenceRecordDocument:
    return EvidenceRecordDocument(
        _id=rec_id,
        paper_id="paper-comp-1",
        extraction_run_id="run-1",
        claim=ClaimAnchor(
            verbatim_quote=f"{metric_name}={numeric_value} {unit}",
            chunk_id="chunk-1",
            char_span=[0, 12],
            claim_category="latency" if "ms" in unit else "throughput",
        ),
        measurement=ReportedMeasurement(
            metric_name=metric_name,
            numeric_value=numeric_value,
            unit=unit,
            aggregation=aggregation,
        ),
        conditions=ExecutionConditionEnvelope(
            model_name=model_name,
            precision=precision,
            hardware_sku=hardware_sku,
            gpu_count=gpu_count,
            batch_policy=batch_policy,
            batch_size=batch_size,
            isl=isl,
            osl=osl,
            serving_engine=serving_engine,
            warmup_iters=warmup_iters,
            kv_cache_precision=kv_cache_precision,
        ),
        source_evidence=SourceCoordinate(
            artifact_id="art-1",
            chunk_id="chunk-1",
            page_number=4,
            location_label="Table B",
        ),
        review_history=ReviewHistory(
            status="schema_checked",
            extraction_run_id="run-1",
            grounding_checks=GroundingChecks(
                value_found_in_source=True, quote_found_in_source=True
            ),
        ),
    )


def test_assess_compatibility_rejects_mismatched_regimes_and_warns_undisclosed() -> None:
    baseline = _make_record("base")
    compatible_fp8 = _make_record("fp8", precision="FP8", numeric_value=14.2)
    static_bs128 = _make_record(
        "static128", batch_policy="static", batch_size=128, numeric_value=52.0
    )
    p99_wrong_agg = _make_record("p99", aggregation="p99", numeric_value=41.0)
    missing_warmup = _make_record("nowarmup", warmup_iters=None, kv_cache_precision=None)

    res_ok = assess_compatibility(baseline, compatible_fp8)
    assert res_ok.compatible is True
    assert res_ok.mismatch_reasons == []
    assert res_ok.delta_value == -4.2

    res_static = assess_compatibility(baseline, static_bs128)
    assert res_static.compatible is False
    assert any("batch_policy" in reason for reason in res_static.mismatch_reasons)

    res_agg = assess_compatibility(baseline, p99_wrong_agg)
    assert res_agg.compatible is False
    assert any("aggregation" in reason for reason in res_agg.mismatch_reasons)

    res_warn = assess_compatibility(baseline, missing_warmup)
    assert res_warn.compatible is True
    assert "warmup_iters_undisclosed" in res_warn.undisclosed_warnings
    assert "kv_cache_precision_undisclosed" in res_warn.undisclosed_warnings


def test_compute_pareto_frontier_separates_non_dominated_and_excluded_runs() -> None:
    run_a_lat = _make_record("a-lat", metric_name="TPOT_p50", numeric_value=28.5, unit="ms/tok")
    run_a_thr = _make_record(
        "a-thr", metric_name="throughput_per_gpu", numeric_value=540.0, unit="tok/s"
    )
    run_b_lat = _make_record(
        "b-lat", metric_name="TPOT_p50", numeric_value=17.8, unit="ms/tok", precision="FP8"
    )
    run_b_thr = _make_record(
        "b-thr",
        metric_name="throughput_per_gpu",
        numeric_value=920.0,
        unit="tok/s",
        precision="FP8",
    )
    # Dominated by Run A (higher latency AND lower throughput)
    run_d_lat = _make_record(
        "d-lat",
        metric_name="TPOT_p50",
        numeric_value=37.2,
        unit="ms/tok",
        serving_engine="Baseline",
    )
    run_d_thr = _make_record(
        "d-thr",
        metric_name="throughput_per_gpu",
        numeric_value=390.0,
        unit="tok/s",
        serving_engine="Baseline",
    )
    # Incompatible static batching bs=128
    run_e_lat = _make_record(
        "e-lat",
        metric_name="TPOT_p50",
        numeric_value=52.0,
        unit="ms/tok",
        batch_policy="static",
        batch_size=128,
    )
    run_e_thr = _make_record(
        "e-thr",
        metric_name="throughput_per_gpu",
        numeric_value=1480.0,
        unit="tok/s",
        batch_policy="static",
        batch_size=128,
    )

    frontier = compute_pareto_frontier(
        [
            run_a_lat,
            run_a_thr,
            run_b_lat,
            run_b_thr,
            run_d_lat,
            run_d_thr,
            run_e_lat,
            run_e_thr,
        ],
        reference_conditions=run_a_lat.conditions,
        x_metric="TPOT_p50",
        y_metric="throughput_per_gpu",
    )

    assert {pt.label for pt in frontier.compatible_points if pt.on_frontier} == {
        "b-lat / b-thr",
    }
    dominated = [pt for pt in frontier.compatible_points if not pt.on_frontier]
    assert len(dominated) == 2
    assert len(frontier.excluded_points) == 1
    assert frontier.excluded_points[0].compatible is False
    assert frontier.excluded_points[0].mismatch_reasons
