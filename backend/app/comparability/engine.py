from pydantic import Field

from app.models.common import StrictModel
from app.models.condition import ExecutionConditionEnvelope
from app.models.evidence import EvidenceRecordDocument

_UNIT_ALIASES: dict[str, str] = {
    "tok/s": "tokens/s",
    "tokens/sec": "tokens/s",
    "token/s": "tokens/s",
    "ms/token": "ms/tok",
    "ms/t": "ms/tok",
}


def _normalize_unit(raw: str) -> str:
    cleaned = raw.strip().lower()
    return _UNIT_ALIASES.get(cleaned, cleaned)


class CompatibilityAssessment(StrictModel):
    """Condition-gated pairwise compatibility verdict between baseline and candidate records."""

    baseline_record_id: str
    candidate_record_id: str
    compatible: bool
    mismatch_reasons: list[str] = Field(default_factory=list)
    undisclosed_warnings: list[str] = Field(default_factory=list)
    delta_value: float | None = None
    ratio_vs_baseline: float | None = None


class ParetoPointResult(StrictModel):
    """Paired (x, y) benchmark observation evaluated under explicit execution conditions."""

    label: str
    x_record_id: str
    y_record_id: str
    x_value: float
    y_value: float
    conditions: ExecutionConditionEnvelope
    compatible: bool
    on_frontier: bool = False
    mismatch_reasons: list[str] = Field(default_factory=list)
    undisclosed_warnings: list[str] = Field(default_factory=list)


class ParetoFrontierResponse(StrictModel):
    """Condition-filtered Pareto output separating comparable runs from excluded regimes."""

    x_metric: str
    y_metric: str
    reference_conditions: ExecutionConditionEnvelope
    compatible_points: list[ParetoPointResult] = Field(default_factory=list)
    excluded_points: list[ParetoPointResult] = Field(default_factory=list)


def _collect_undisclosed_warnings(cond: ExecutionConditionEnvelope) -> list[str]:
    warnings: list[str] = []
    if cond.precision == "unspecified":
        warnings.append("precision_undisclosed")
    if not cond.hardware_sku:
        warnings.append("hardware_sku_undisclosed")
    if cond.isl is None or cond.osl is None:
        warnings.append("isl_osl_undisclosed")
    if cond.batch_policy == "unspecified" and cond.batch_size is None:
        warnings.append("batch_policy_undisclosed")
    if not cond.kv_cache_precision:
        warnings.append("kv_cache_precision_undisclosed")
    if cond.warmup_iters is None:
        warnings.append("warmup_iters_undisclosed")
    return warnings


def assess_condition_compatibility(
    reference: ExecutionConditionEnvelope,
    candidate: ExecutionConditionEnvelope,
    *,
    require_same_hardware: bool = True,
    require_same_precision: bool = False,
    max_seq_len_delta_ratio: float = 0.1,
) -> tuple[list[str], list[str]]:
    """Evaluate execution-envelope comparability and undisclosed condition risks."""
    mismatches: list[str] = []

    if reference.model_name.strip().lower() != candidate.model_name.strip().lower():
        mismatches.append(
            f"model_name mismatch: {candidate.model_name} != {reference.model_name}"
        )

    if require_same_hardware:
        if (reference.hardware_sku or "").upper() != (candidate.hardware_sku or "").upper():
            mismatches.append(
                f"hardware_sku mismatch: {candidate.hardware_sku} != {reference.hardware_sku}"
            )
        if (
            reference.gpu_count is not None
            and candidate.gpu_count is not None
            and reference.gpu_count != candidate.gpu_count
        ):
            mismatches.append(
                f"gpu_count mismatch: {candidate.gpu_count} != {reference.gpu_count}"
            )

    if require_same_precision and reference.precision != candidate.precision:
        mismatches.append(f"precision mismatch: {candidate.precision} != {reference.precision}")

    if reference.batch_policy != candidate.batch_policy:
        mismatches.append(
            f"batch_policy mismatch: {candidate.batch_policy} != {reference.batch_policy}"
        )
    elif (
        reference.batch_size is not None
        and candidate.batch_size is not None
        and reference.batch_size != candidate.batch_size
    ):
        mismatches.append(f"batch_size mismatch: {candidate.batch_size} != {reference.batch_size}")

    for seq_label, ref_len, cand_len in (
        ("isl", reference.isl, candidate.isl),
        ("osl", reference.osl, candidate.osl),
    ):
        if ref_len is not None and cand_len is not None and ref_len > 0:
            rel_delta = abs(cand_len - ref_len) / ref_len
            if rel_delta > max_seq_len_delta_ratio:
                mismatches.append(f"{seq_label} regime mismatch: {cand_len} != {ref_len}")

    warnings = sorted(
        set(_collect_undisclosed_warnings(reference) + _collect_undisclosed_warnings(candidate))
    )
    return mismatches, warnings


def assess_compatibility(
    baseline: EvidenceRecordDocument,
    candidate: EvidenceRecordDocument,
    *,
    require_same_hardware: bool = True,
    require_same_precision: bool = False,
    max_seq_len_delta_ratio: float = 0.1,
) -> CompatibilityAssessment:
    """Assess whether two quantitative evidence records may be meaningfully compared."""
    mismatches, warnings = assess_condition_compatibility(
        baseline.conditions,
        candidate.conditions,
        require_same_hardware=require_same_hardware,
        require_same_precision=require_same_precision,
        max_seq_len_delta_ratio=max_seq_len_delta_ratio,
    )

    if baseline.measurement.metric_name.lower() != candidate.measurement.metric_name.lower():
        mismatches.append(
            f"metric_name mismatch: {candidate.measurement.metric_name} "
            f"!= {baseline.measurement.metric_name}"
        )

    base_unit = _normalize_unit(baseline.measurement.unit)
    cand_unit = _normalize_unit(candidate.measurement.unit)
    if base_unit != cand_unit:
        mismatches.append(
            f"unit mismatch: {candidate.measurement.unit} != {baseline.measurement.unit}"
        )

    if baseline.measurement.aggregation != candidate.measurement.aggregation:
        mismatches.append(
            f"aggregation mismatch: {candidate.measurement.aggregation} "
            f"!= {baseline.measurement.aggregation}"
        )

    compatible = len(mismatches) == 0
    delta: float | None = None
    ratio: float | None = None
    if compatible:
        delta = round(candidate.measurement.numeric_value - baseline.measurement.numeric_value, 4)
        if baseline.measurement.numeric_value != 0:
            ratio = round(
                candidate.measurement.numeric_value / baseline.measurement.numeric_value, 4
            )

    return CompatibilityAssessment(
        baseline_record_id=baseline.id,
        candidate_record_id=candidate.id,
        compatible=compatible,
        mismatch_reasons=mismatches,
        undisclosed_warnings=warnings,
        delta_value=delta,
        ratio_vs_baseline=ratio,
    )


def _condition_signature(cond: ExecutionConditionEnvelope) -> tuple[object, ...]:
    return (
        cond.model_name.strip().lower(),
        cond.precision,
        (cond.hardware_sku or "").upper(),
        cond.gpu_count,
        cond.batch_policy,
        cond.batch_size,
        cond.isl,
        cond.osl,
        (cond.serving_engine or "").lower(),
    )


def compute_pareto_frontier(
    records: list[EvidenceRecordDocument],
    *,
    reference_conditions: ExecutionConditionEnvelope,
    x_metric: str,
    y_metric: str,
    require_same_hardware: bool = True,
    allow_mixed_precision: bool = True,
) -> ParetoFrontierResponse:
    """Pair compatible (x, y) metrics and compute strict non-dominated Pareto frontier."""
    x_map: dict[tuple[str, tuple[object, ...]], EvidenceRecordDocument] = {}
    y_map: dict[tuple[str, tuple[object, ...]], EvidenceRecordDocument] = {}

    x_target = x_metric.strip().lower()
    y_target = y_metric.strip().lower()

    for rec in records:
        key = (rec.paper_id, _condition_signature(rec.conditions))
        m_name = rec.measurement.metric_name.strip().lower()
        if m_name == x_target and key not in x_map:
            x_map[key] = rec
        elif m_name == y_target and key not in y_map:
            y_map[key] = rec

    compatible_points: list[ParetoPointResult] = []
    excluded_points: list[ParetoPointResult] = []

    for key, x_rec in x_map.items():
        y_rec = y_map.get(key)
        if y_rec is None:
            continue

        mismatches, warnings = assess_condition_compatibility(
            reference_conditions,
            x_rec.conditions,
            require_same_hardware=require_same_hardware,
            require_same_precision=not allow_mixed_precision,
        )
        point = ParetoPointResult(
            label=f"{x_rec.id} / {y_rec.id}",
            x_record_id=x_rec.id,
            y_record_id=y_rec.id,
            x_value=x_rec.measurement.numeric_value,
            y_value=y_rec.measurement.numeric_value,
            conditions=x_rec.conditions,
            compatible=len(mismatches) == 0,
            mismatch_reasons=mismatches,
            undisclosed_warnings=warnings,
        )
        if point.compatible:
            compatible_points.append(point)
        else:
            excluded_points.append(point)

    # Frontier minimizes x (latency) and maximizes y (throughput)
    for idx, pt in enumerate(compatible_points):
        dominated = any(
            idx != other_idx
            and other.x_value <= pt.x_value
            and other.y_value >= pt.y_value
            and (other.x_value < pt.x_value or other.y_value > pt.y_value)
            for other_idx, other in enumerate(compatible_points)
        )
        pt.on_frontier = not dominated

    return ParetoFrontierResponse(
        x_metric=x_metric,
        y_metric=y_metric,
        reference_conditions=reference_conditions,
        compatible_points=compatible_points,
        excluded_points=excluded_points,
    )
