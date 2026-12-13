from typing import Literal

from fastapi import APIRouter, HTTPException, status
from pydantic import Field

from app.api.deps import ArtifactRepoDep, CuratorUserDep, EvidenceRepoDep
from app.models.artifact import DocumentChunkDocument
from app.models.common import StrictModel
from app.models.evidence import EvidenceRecordDocument

router = APIRouter(prefix="/evidence", tags=["evidence"])


class EvidenceTraceabilityResponse(StrictModel):
    """Complete 5-stage evidence record linked to its originating coordinate chunk."""

    record: EvidenceRecordDocument
    chunk: DocumentChunkDocument | None = None


class CuratorReviewRequest(StrictModel):
    """Curator audit action updating verification status and review notes."""

    status: Literal["schema_checked", "flagged", "curator_reviewed"]
    reviewer_notes: str | None = Field(default=None, max_length=2000)


@router.get("/{record_id}", response_model=EvidenceTraceabilityResponse)
async def get_evidence_traceability(
    record_id: str,
    evidence_repo: EvidenceRepoDep,
    artifact_repo: ArtifactRepoDep,
) -> EvidenceTraceabilityResponse:
    """Fetch an evidence record along with its grounded source coordinate chunk."""
    record = await evidence_repo.get_by_id(record_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence record not found",
        )
    chunk = await artifact_repo.get_chunk_by_id(record.source_evidence.chunk_id)
    return EvidenceTraceabilityResponse(record=record, chunk=chunk)


@router.post("/{record_id}/review", response_model=EvidenceRecordDocument)
async def submit_curator_review(
    record_id: str,
    payload: CuratorReviewRequest,
    curator: CuratorUserDep,
    evidence_repo: EvidenceRepoDep,
) -> EvidenceRecordDocument:
    """Allow an authenticated curator to record audit review status and notes."""
    annotated_notes = (
        f"[curator:{curator.id}] {payload.reviewer_notes.strip()}"
        if payload.reviewer_notes and payload.reviewer_notes.strip()
        else f"[curator:{curator.id}] status set to {payload.status}"
    )
    updated = await evidence_repo.update_curator_review(
        record_id,
        status=payload.status,
        reviewer_notes=annotated_notes,
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence record not found",
        )
    return updated
