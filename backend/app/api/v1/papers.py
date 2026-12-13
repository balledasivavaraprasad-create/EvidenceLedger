from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import Field

from app.api.deps import (
    EvidenceRepoDep,
    IngestionWorkflowDep,
    PaperRegistryDep,
    PaperRepoDep,
)
from app.core.security import ArtifactTooLargeError, SsrfBlockedError
from app.ingestion.providers.base import PaperNotFoundError, ProviderUnavailableError
from app.models.common import StrictModel
from app.models.evidence import EvidenceRecordDocument
from app.models.paper import PaperDocument

router = APIRouter(prefix="/papers", tags=["papers"])


class ResolvePaperRequest(StrictModel):
    """Input payload for scholarly paper identifier resolution."""

    identifier: str = Field(min_length=3, max_length=300)
    refresh: bool = False


class IngestPaperRequest(StrictModel):
    """Input payload triggering full-text acquisition and evidence extraction."""

    explicit_url: str | None = Field(default=None, max_length=1000)
    user_notes: str | None = Field(default=None, max_length=2000)


class IngestPaperResponse(StrictModel):
    """Execution summary returned after synchronous LangGraph ingestion completes."""

    paper_id: str
    run_id: str
    artifact_id: str
    status: Literal["running", "completed", "failed"]
    records_count: int
    schema_checked_count: int
    flagged_count: int
    stage_timings_ms: dict[str, float]


@router.post("/resolve", response_model=PaperDocument)
async def resolve_paper(
    payload: ResolvePaperRequest,
    registry: PaperRegistryDep,
) -> PaperDocument:
    """Resolve a DOI, arXiv ID, or OpenAlex ID and persist canonical paper metadata."""
    try:
        return await registry.resolve_and_upsert(
            payload.identifier,
            refresh=payload.refresh,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except PaperNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ProviderUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.get("/{paper_id}", response_model=PaperDocument)
async def get_paper(paper_id: str, repo: PaperRepoDep) -> PaperDocument:
    """Fetch a canonical paper registry entry by ID."""
    paper = await repo.get_by_id(paper_id)
    if paper is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )
    return paper


@router.post("/{paper_id}/ingest", response_model=IngestPaperResponse)
async def ingest_paper(
    paper_id: str,
    payload: IngestPaperRequest,
    repo: PaperRepoDep,
    workflow: IngestionWorkflowDep,
) -> IngestPaperResponse:
    """Acquire full-text evidence, run guarded Gemini extraction, and persist grounded claims."""
    paper = await repo.get_by_id(paper_id)
    if paper is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )

    try:
        result = await workflow.ainvoke(
            {
                "paper_id": paper_id,
                "explicit_url": payload.explicit_url,
                "user_notes": payload.user_notes,
            }
        )
    except (SsrfBlockedError, ArtifactTooLargeError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Upstream source download failed: {exc}",
        ) from exc

    records: list[EvidenceRecordDocument] = result["verified_records"]
    schema_checked_count = sum(1 for r in records if r.review_history.status == "schema_checked")
    flagged_count = len(records) - schema_checked_count
    return IngestPaperResponse(
        paper_id=paper_id,
        run_id=result["run_id"],
        artifact_id=result["artifact"].id,
        status=result["status"],
        records_count=len(records),
        schema_checked_count=schema_checked_count,
        flagged_count=flagged_count,
        stage_timings_ms=result["stage_timings_ms"],
    )


@router.get("/{paper_id}/evidence", response_model=list[EvidenceRecordDocument])
async def list_paper_evidence(
    paper_id: str,
    repo: PaperRepoDep,
    evidence_repo: EvidenceRepoDep,
    precision: str | None = Query(default=None),
    review_status: Literal["extracted", "schema_checked", "flagged", "curator_reviewed"]
    | None = Query(default=None, alias="status"),
    metric_name: str | None = Query(default=None),
) -> list[EvidenceRecordDocument]:
    """List verified and flagged evidence records for a paper with optional filters."""
    paper = await repo.get_by_id(paper_id)
    if paper is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )
    return await evidence_repo.list_for_paper(
        paper_id,
        precision=precision,
        status=review_status,
        metric_name=metric_name,
    )
