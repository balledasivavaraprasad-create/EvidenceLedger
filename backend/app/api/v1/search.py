from typing import Literal

from fastapi import APIRouter, Query

from app.api.deps import SearchRepoDep
from app.models.common import StrictModel
from app.models.evidence import EvidenceRecordDocument
from app.models.paper import PaperDocument

router = APIRouter(prefix="/search", tags=["search"])


class PaperSearchResponse(StrictModel):
    """Paginated paper search results."""

    total: int
    limit: int
    offset: int
    items: list[PaperDocument]


class EvidenceSearchResponse(StrictModel):
    """Paginated condition-filtered evidence search results."""

    total: int
    limit: int
    offset: int
    items: list[EvidenceRecordDocument]


@router.get("/papers", response_model=PaperSearchResponse)
async def search_papers(
    search_repo: SearchRepoDep,
    q: str | None = Query(default=None, max_length=200),
    year_from: int | None = Query(default=None, ge=1900, le=2100),
    year_to: int | None = Query(default=None, ge=1900, le=2100),
    include_retracted: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=5000),
) -> PaperSearchResponse:
    """Discover registered papers, excluding retracted studies by default."""
    items, total = await search_repo.search_papers(
        query=q,
        year_from=year_from,
        year_to=year_to,
        include_retracted=include_retracted,
        limit=limit,
        offset=offset,
    )
    return PaperSearchResponse(total=total, limit=limit, offset=offset, items=items)


@router.get("/evidence", response_model=EvidenceSearchResponse)
async def search_evidence(
    search_repo: SearchRepoDep,
    q: str | None = Query(default=None, max_length=200),
    model_name: str | None = Query(default=None, max_length=120),
    precision: Literal["BF16", "FP8", "INT4", "FP16", "INT8", "unspecified"] | None = Query(
        default=None
    ),
    hardware_sku: str | None = Query(default=None, max_length=80),
    metric_name: str | None = Query(default=None, max_length=80),
    claim_category: Literal["latency", "throughput", "memory", "quality_tradeoff", "other"]
    | None = Query(default=None),
    review_status: Literal["extracted", "schema_checked", "flagged", "curator_reviewed"]
    | None = Query(default=None, alias="status"),
    batch_policy: Literal["continuous", "static", "bs=1", "unspecified"] | None = Query(
        default=None
    ),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=5000),
) -> EvidenceSearchResponse:
    """Filter extracted evidence records across hardware, precision, and workload facets."""
    items, total = await search_repo.search_evidence(
        query=q,
        model_name=model_name,
        precision=precision,
        hardware_sku=hardware_sku,
        metric_name=metric_name,
        claim_category=claim_category,
        review_status=review_status,
        batch_policy=batch_policy,
        limit=limit,
        offset=offset,
    )
    return EvidenceSearchResponse(total=total, limit=limit, offset=offset, items=items)
