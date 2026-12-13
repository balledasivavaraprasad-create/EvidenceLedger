from typing import Literal

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import Field

from app.api.deps import CurrentUserDep, PaperRepoDep, SearchRepoDep, WatchlistRepoDep
from app.models.common import StrictModel
from app.models.watchlist import WatchlistDocument, WatchlistEventDocument

router = APIRouter(prefix="/watchlists", tags=["watchlists"])


class CreateWatchlistRequest(StrictModel):
    """Subscription payload for tracking papers, models, and condition regressions."""

    name: str = Field(min_length=1, max_length=140)
    paper_ids: list[str] = Field(default_factory=list, max_length=50)
    model_names: list[str] = Field(default_factory=list, max_length=20)
    keywords: list[str] = Field(default_factory=list, max_length=20)
    precision_filter: Literal["BF16", "FP8", "INT4", "FP16", "INT8", "unspecified"] | None = None
    alert_on_retraction: bool = True
    alert_on_new_evidence: bool = True


class WatchlistEvaluationResponse(StrictModel):
    """Summary returned after evaluating a watchlist against current MongoDB evidence."""

    watchlist_id: str
    new_events_count: int
    events: list[WatchlistEventDocument]


@router.post("", response_model=WatchlistDocument, status_code=status.HTTP_201_CREATED)
async def create_watchlist(
    payload: CreateWatchlistRequest,
    current_user: CurrentUserDep,
    repo: WatchlistRepoDep,
) -> WatchlistDocument:
    """Create a research monitoring watchlist scoped to the authenticated user."""
    doc = WatchlistDocument(
        owner_user_id=current_user.id,
        name=payload.name.strip(),
        paper_ids=payload.paper_ids,
        model_names=payload.model_names,
        keywords=payload.keywords,
        precision_filter=payload.precision_filter,
        alert_on_retraction=payload.alert_on_retraction,
        alert_on_new_evidence=payload.alert_on_new_evidence,
    )
    return await repo.create_watchlist(doc)


@router.get("", response_model=list[WatchlistDocument])
async def list_watchlists(
    current_user: CurrentUserDep,
    repo: WatchlistRepoDep,
) -> list[WatchlistDocument]:
    """List watchlists belonging to the authenticated researcher."""
    return await repo.list_for_owner(current_user.id)


@router.delete("/{watchlist_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_watchlist(
    watchlist_id: str,
    current_user: CurrentUserDep,
    repo: WatchlistRepoDep,
) -> Response:
    """Delete an owner's watchlist cleanly (returns 404 for non-owners)."""
    deleted = await repo.delete_for_owner(watchlist_id, current_user.id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{watchlist_id}/evaluate", response_model=WatchlistEvaluationResponse)
async def evaluate_watchlist(
    watchlist_id: str,
    current_user: CurrentUserDep,
    repo: WatchlistRepoDep,
    paper_repo: PaperRepoDep,
    search_repo: SearchRepoDep,
) -> WatchlistEvaluationResponse:
    """Evaluate retraction notices, matching papers, and new extracted evidence."""
    watchlist = await repo.get_for_owner(watchlist_id, current_user.id)
    if watchlist is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found",
        )

    candidates: list[WatchlistEventDocument] = []

    if watchlist.alert_on_retraction:
        for paper_id in watchlist.paper_ids:
            paper = await paper_repo.get_by_id(paper_id)
            if paper is not None and paper.retraction.is_retracted:
                candidates.append(
                    WatchlistEventDocument(
                        watchlist_id=watchlist.id,
                        owner_user_id=current_user.id,
                        event_type="retraction_detected",
                        dedupe_key=f"retraction:{paper.id}",
                        paper_id=paper.id,
                        summary=f"Retraction detected for '{paper.title}'",
                    )
                )

    for kw in watchlist.keywords:
        matched_papers, _ = await search_repo.search_papers(query=kw, limit=25)
        for paper in matched_papers:
            candidates.append(
                WatchlistEventDocument(
                    watchlist_id=watchlist.id,
                    owner_user_id=current_user.id,
                    event_type="new_paper_match",
                    dedupe_key=f"paper:{paper.id}",
                    paper_id=paper.id,
                    summary=f"Matched paper '{paper.title}' for keyword '{kw}'",
                )
            )

    if watchlist.alert_on_new_evidence:
        targets = watchlist.model_names or [None]  # type: ignore[list-item]
        for model_name in targets:
            records, _ = await search_repo.search_evidence(
                model_name=model_name,
                precision=watchlist.precision_filter,
                limit=50,
            )
            for rec in records:
                candidates.append(
                    WatchlistEventDocument(
                        watchlist_id=watchlist.id,
                        owner_user_id=current_user.id,
                        event_type="new_evidence",
                        dedupe_key=f"evidence:{rec.id}",
                        paper_id=rec.paper_id,
                        evidence_record_id=rec.id,
                        summary=(
                            f"New {rec.conditions.precision} {rec.measurement.metric_name}="
                            f"{rec.measurement.numeric_value} {rec.measurement.unit}"
                        ),
                    )
                )

    new_count = await repo.insert_events_idempotent(candidates)
    await repo.mark_evaluated(watchlist.id, current_user.id)
    events = await repo.list_events_for_owner(watchlist.id, current_user.id)
    return WatchlistEvaluationResponse(
        watchlist_id=watchlist.id,
        new_events_count=new_count,
        events=events,
    )


@router.get("/{watchlist_id}/events", response_model=list[WatchlistEventDocument])
async def list_watchlist_events(
    watchlist_id: str,
    current_user: CurrentUserDep,
    repo: WatchlistRepoDep,
) -> list[WatchlistEventDocument]:
    """List emitted change events for an owner's watchlist."""
    watchlist = await repo.get_for_owner(watchlist_id, current_user.id)
    if watchlist is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist not found",
        )
    return await repo.list_events_for_owner(watchlist.id, current_user.id)


@router.post("/events/{event_id}/ack", status_code=status.HTTP_204_NO_CONTENT)
async def acknowledge_watchlist_event(
    event_id: str,
    current_user: CurrentUserDep,
    repo: WatchlistRepoDep,
) -> Response:
    """Acknowledge a watchlist alert cleanly."""
    ok = await repo.acknowledge_event(event_id, current_user.id)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Watchlist event not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
