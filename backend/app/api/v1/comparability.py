from fastapi import APIRouter, HTTPException, status
from pydantic import Field

from app.api.deps import EvidenceRepoDep
from app.comparability.engine import (
    CompatibilityAssessment,
    ParetoFrontierResponse,
    assess_compatibility,
    compute_pareto_frontier,
)
from app.models.common import StrictModel

router = APIRouter(prefix="/compare", tags=["comparability"])


class CompareEvidenceRequest(StrictModel):
    """Pairwise baseline vs candidate comparability assessment payload."""

    baseline_record_id: str = Field(min_length=1)
    candidate_record_ids: list[str] = Field(min_length=1, max_length=50)
    require_same_hardware: bool = True
    require_same_precision: bool = False
    max_seq_len_delta_ratio: float = Field(default=0.1, ge=0.0, le=1.0)


class CompareEvidenceResponse(StrictModel):
    """Condition-gated pairwise compatibility results."""

    baseline_record_id: str
    assessments: list[CompatibilityAssessment]


class ParetoFrontierRequest(StrictModel):
    """Request to compute a condition-filtered 2D Pareto frontier."""

    record_ids: list[str] = Field(min_length=2, max_length=200)
    x_metric: str = Field(default="TPOT_p50", min_length=1)
    y_metric: str = Field(default="throughput_per_gpu", min_length=1)
    reference_record_id: str | None = None
    require_same_hardware: bool = True
    allow_mixed_precision: bool = True


@router.post("", response_model=CompareEvidenceResponse)
async def compare_evidence_records(
    payload: CompareEvidenceRequest,
    evidence_repo: EvidenceRepoDep,
) -> CompareEvidenceResponse:
    """Assess condition compatibility between a baseline record and candidate records."""
    all_ids = [payload.baseline_record_id, *payload.candidate_record_ids]
    records = await evidence_repo.get_many_by_ids(all_ids)
    by_id = {rec.id: rec for rec in records}

    baseline = by_id.get(payload.baseline_record_id)
    if baseline is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Baseline record not found: {payload.baseline_record_id}",
        )

    assessments: list[CompatibilityAssessment] = []
    for cand_id in payload.candidate_record_ids:
        cand = by_id.get(cand_id)
        if cand is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Candidate record not found: {cand_id}",
            )
        assessments.append(
            assess_compatibility(
                baseline,
                cand,
                require_same_hardware=payload.require_same_hardware,
                require_same_precision=payload.require_same_precision,
                max_seq_len_delta_ratio=payload.max_seq_len_delta_ratio,
            )
        )

    return CompareEvidenceResponse(
        baseline_record_id=baseline.id,
        assessments=assessments,
    )


@router.post("/pareto", response_model=ParetoFrontierResponse)
async def build_pareto_frontier(
    payload: ParetoFrontierRequest,
    evidence_repo: EvidenceRepoDep,
) -> ParetoFrontierResponse:
    """Compute a condition-checked Pareto frontier across selected evidence records."""
    records = await evidence_repo.get_many_by_ids(payload.record_ids)
    if not records:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No matching evidence records found",
        )

    by_id = {rec.id: rec for rec in records}
    reference = (
        by_id.get(payload.reference_record_id)
        if payload.reference_record_id
        else records[0]
    )
    if reference is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reference record not found: {payload.reference_record_id}",
        )

    return compute_pareto_frontier(
        records,
        reference_conditions=reference.conditions,
        x_metric=payload.x_metric,
        y_metric=payload.y_metric,
        require_same_hardware=payload.require_same_hardware,
        allow_mixed_precision=payload.allow_mixed_precision,
    )
