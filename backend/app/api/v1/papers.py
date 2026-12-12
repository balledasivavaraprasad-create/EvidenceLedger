from fastapi import APIRouter, HTTPException, status
from pydantic import Field

from app.api.deps import PaperRegistryDep, PaperRepoDep
from app.ingestion.providers.base import PaperNotFoundError, ProviderUnavailableError
from app.models.common import StrictModel
from app.models.paper import PaperDocument

router = APIRouter(prefix="/papers", tags=["papers"])


class ResolvePaperRequest(StrictModel):
    """Input payload for scholarly paper identifier resolution."""

    identifier: str = Field(min_length=3, max_length=300)
    refresh: bool = False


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
