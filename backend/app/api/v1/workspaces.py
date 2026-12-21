import asyncio
import json
from collections.abc import AsyncGenerator
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from pydantic import Field

from app.api.deps import (
    CurrentUserDep,
    SearchRepoDep,
    SettingsDep,
    TelemetryDep,
    WorkspaceRepoDep,
)
from app.comparability.engine import assess_compatibility
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.models.common import StrictModel, utc_now
from app.models.workspace import (
    ExecutionProfile,
    PicoBreakdown,
    ResearchCitation,
    ResearchProjectDocument,
    ResearchRunDocument,
    ResearchRunStageEvent,
    ResearchRunSummary,
    ResearchSynthesisSummary,
)
from app.research.query_understanding import (
    _deterministic_understand,
    understand_research_question,
)
from app.research.state import ExecutionBudgets, ResearchExecutionState

router = APIRouter(tags=["workspaces"])

_ACTIVE_RESEARCH_TASKS: set[asyncio.Task[object]] = set()
_TERMINAL_RUN_STATUSES = {
    "completed",
    "insufficient_evidence",
    "partially_completed",
    "failed",
    "cancelled",
}


async def extract_structured_pico(question: str, settings: SettingsDep) -> PicoBreakdown:
    """Decompose a research question into domain-adaptive PICO fields."""
    understanding = await understand_research_question(question, settings=settings)
    return understanding.pico


class ParsePicoRequest(StrictModel):
    """Natural-language research question to decompose."""

    question: str = Field(min_length=5, max_length=1000)


class CreateProjectRequest(StrictModel):
    """Create research workspace request."""

    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)
    research_question: str = Field(default="", max_length=1000)
    pico: PicoBreakdown = Field(default_factory=PicoBreakdown)
    paper_ids: list[str] = Field(default_factory=list, max_length=100)


class UpdateProjectRequest(StrictModel):
    """Partial update for researcher project workspace."""

    title: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    research_question: str | None = Field(default=None, max_length=1000)
    pico: PicoBreakdown | None = None
    paper_ids: list[str] | None = Field(default=None, max_length=100)
    evidence_record_ids: list[str] | None = Field(default=None, max_length=200)


class StartResearchRunRequest(StrictModel):
    """Launch a tracked multi-stage research query over the persisted ledger."""

    project_id: str | None = None
    question: str = Field(min_length=5, max_length=1000)
    pico: PicoBreakdown | None = None
    execution_profile: ExecutionProfile = "quick"


@router.post("/research/pico/parse", response_model=PicoBreakdown)
async def parse_pico_question(
    payload: ParsePicoRequest,
    _current_user: CurrentUserDep,
    settings: SettingsDep,
) -> PicoBreakdown:
    """Inspect a research question and propose editable domain-adaptive PICO fields."""
    return await extract_structured_pico(payload.question, settings)


@router.post(
    "/projects", response_model=ResearchProjectDocument, status_code=status.HTTP_201_CREATED
)
async def create_project(
    payload: CreateProjectRequest,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> ResearchProjectDocument:
    """Create a research project scoped strictly to the authenticated researcher."""
    doc = ResearchProjectDocument(
        owner_user_id=current_user.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        research_question=payload.research_question.strip(),
        pico=payload.pico,
        paper_ids=payload.paper_ids,
    )
    return await repo.create_project(doc)


@router.get("/projects", response_model=list[ResearchProjectDocument])
async def list_projects(
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> list[ResearchProjectDocument]:
    """List projects owned by the authenticated researcher."""
    return await repo.list_projects_for_owner(current_user.id)


@router.get("/projects/{project_id}", response_model=ResearchProjectDocument)
async def get_project(
    project_id: str,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> ResearchProjectDocument:
    """Fetch a single owner-scoped project."""
    project = await repo.get_project_for_owner(project_id, current_user.id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


@router.patch("/projects/{project_id}", response_model=ResearchProjectDocument)
async def update_project(
    project_id: str,
    payload: UpdateProjectRequest,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> ResearchProjectDocument:
    """Update a researcher's project details or attached papers/records."""
    updates: dict[str, Any] = {}
    if payload.title is not None:
        updates["title"] = payload.title.strip()
    if payload.description is not None:
        updates["description"] = payload.description.strip()
    if payload.research_question is not None:
        updates["research_question"] = payload.research_question.strip()
    if payload.pico is not None:
        updates["pico"] = payload.pico.model_dump(mode="python")
    if payload.paper_ids is not None:
        updates["paper_ids"] = payload.paper_ids
    if payload.evidence_record_ids is not None:
        updates["evidence_record_ids"] = payload.evidence_record_ids

    updated = await repo.update_project_for_owner(project_id, current_user.id, updates)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return updated


@router.post(
    "/research/runs", response_model=ResearchRunDocument, status_code=status.HTTP_201_CREATED
)
async def start_research_run(
    payload: StartResearchRunRequest,
    request: Request,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
    search_repo: SearchRepoDep,
    settings: SettingsDep,
    telemetry: TelemetryDep,
) -> ResearchRunDocument:
    """Launch unified async research orchestration (or local fallback in mocked DI tests)."""
    if payload.project_id:
        project = await repo.get_project_for_owner(payload.project_id, current_user.id)
        if project is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    understanding = _deterministic_understand(payload.question, profile=payload.execution_profile)
    pico = payload.pico or understanding.pico

    mongo_client = getattr(request.app.state, "mongo_client", None)
    http_client = getattr(request.app.state, "http_client", None)
    if mongo_client is not None and http_client is not None:
        from app.research.orchestrator import UnifiedResearchOrchestrator

        db = mongo_client.get_database(settings.mongodb_db_name)
        registry: LiteratureProviderRegistry = getattr(
            request.app.state,
            "literature_registry",
            None,
        ) or LiteratureProviderRegistry(http=http_client, settings=settings)
        run_doc = ResearchRunDocument(
            owner_user_id=current_user.id,
            project_id=payload.project_id,
            question=payload.question.strip(),
            domain=understanding.domain,
            execution_profile=payload.execution_profile,
            search_queries=understanding.search_queries,
            pico=pico,
            status="queued",
            stages=[],
        )
        initial_state = ResearchExecutionState(
            run_id=run_doc.id,
            owner_user_id=current_user.id,
            original_question=run_doc.question,
            domain=understanding.domain,
            execution_profile=payload.execution_profile,
            search_queries=understanding.search_queries,
            budgets=ExecutionBudgets.for_profile(
                payload.execution_profile,
                deadline_sec=settings.research_execution_timeout_sec,
                max_fulltext_downloads=settings.research_max_fulltext_downloads,
            ),
        )
        run_doc.execution_state = initial_state.model_dump(mode="python")
        saved_run = await repo.create_run(run_doc)

        research_worker = getattr(request.app.state, "research_worker", None)
        if research_worker is not None:
            research_worker.notify()
        else:
            orchestrator = UnifiedResearchOrchestrator(
                db=db,
                settings=settings,
                registry=registry,
                http_client=http_client,
                telemetry=telemetry,
            )
            task = asyncio.create_task(orchestrator.execute_run(saved_run, user_pico=payload.pico))
            _ACTIVE_RESEARCH_TASKS.add(task)
            task.add_done_callback(_ACTIVE_RESEARCH_TASKS.discard)
        return saved_run

    stages: list[ResearchRunStageEvent] = []

    def add_stage(
        step_key: Any,
        label: str,
        detail: str,
    ) -> None:
        stages.append(
            ResearchRunStageEvent(
                seq=len(stages) + 1,
                step_key=step_key,
                label=label,
                status="completed",
                detail=detail,
            )
        )

    add_stage("parsing_question", "Understanding research question", payload.question)
    add_stage(
        "extracting_pico",
        "Structuring PICO / execution decomposition",
        f"Intervention={pico.intervention.value or 'unspecified'}",
    )

    # Search real persisted papers and evidence matching question terms
    query_terms = pico.intervention.value or pico.population.value or payload.question
    papers, paper_total = await search_repo.search_papers(query=query_terms, limit=25)
    add_stage(
        "searching_sources",
        "Searching indexed scientific papers",
        f"Matched {paper_total} persisted paper(s)",
    )

    records, ev_total = await search_repo.search_evidence(query=query_terms, limit=50)
    if not records:
        # Broaden cleanly to all non-retracted indexed evidence before concluding insufficient
        records, ev_total = await search_repo.search_evidence(limit=50)

    add_stage(
        "processing_papers",
        "Reviewing paper artifacts & coordinates",
        f"Audited {len(papers)} source paper(s)",
    )
    add_stage(
        "retrieving_evidence",
        "Retrieving grounded evidence records",
        f"Loaded {len(records)} persisted evidence record(s) (total {ev_total})",
    )

    supporting: list[str] = []
    contradictory: list[str] = []
    limitations: list[str] = []
    citations: list[ResearchCitation] = []
    paper_titles = {p.id: p.title for p in papers}

    if len(records) >= 2:
        baseline = records[0]
        for cand in records[1:6]:
            verdict = assess_compatibility(baseline, cand)
            if not verdict.compatible:
                contradictory.append(
                    f"Record {cand.id} ({cand.conditions.model_name} {cand.conditions.precision}) "
                    f"is not comparable to baseline {baseline.id}: "
                    f"{'; '.join(verdict.mismatch_reasons)}"
                )
    add_stage(
        "comparing_studies",
        "Evaluating experimental comparability",
        f"Checked {max(len(records) - 1, 0)} condition pairings",
    )

    flagged_count = 0
    for rec in records[:10]:
        if rec.review_history.missing_fields:
            flagged_count += 1
        title = paper_titles.get(rec.paper_id, f"Paper {rec.paper_id}")
        supporting.append(
            f"{rec.conditions.model_name} ({rec.conditions.precision}, "
            f"{rec.conditions.hardware_sku or 'hardware undisclosed'}): "
            f"{rec.measurement.metric_name}={rec.measurement.numeric_value} {rec.measurement.unit} "
            f"[{rec.review_history.status}]"
        )
        citations.append(
            ResearchCitation(
                paper_id=rec.paper_id,
                paper_title=title,
                evidence_record_id=rec.id,
                location_label=rec.source_evidence.location_label,
                verification_status=rec.review_history.status,
            )
        )

    if flagged_count > 0:
        limitations.append(
            f"{flagged_count} cited record(s) omit one or more execution parameters "
            "(such as warmup_iters or kv_cache_precision)."
        )
    if not records:
        limitations.append(
            "No matching grounded evidence records exist in the ledger yet; ingest a paper first."
        )

    add_stage(
        "verifying_citations",
        "Verifying source anchors & disclosure completeness",
        f"Linked {len(citations)} traceable citation(s)",
    )
    add_stage(
        "preparing_synthesis",
        "Preparing grounded synthesis report",
        "Synthesis assembled strictly from persisted ledger records",
    )

    synthesis = ResearchSynthesisSummary(
        supporting_findings=supporting,
        contradictory_findings=contradictory,
        limitations=limitations,
        citations=citations,
        insufficient_evidence=len(records) == 0,
        summary_note=(
            f"Synthesized {len(records)} grounded evidence record(s) across "
            f"{len({c.paper_id for c in citations})} paper(s)."
            if records
            else "Insufficient persisted evidence to synthesize numeric conclusions."
        ),
    )

    run_doc = ResearchRunDocument(
        owner_user_id=current_user.id,
        project_id=payload.project_id,
        question=payload.question.strip(),
        domain=understanding.domain,
        search_queries=understanding.search_queries,
        pico=pico,
        status="completed" if records else "insufficient_evidence",
        stages=stages,
        paper_ids=sorted({p.id for p in papers} | {r.paper_id for r in records}),
        evidence_record_ids=[r.id for r in records],
        synthesis=synthesis,
        completed_at=utc_now(),
    )
    return await repo.create_run(run_doc)


@router.get("/research/runs", response_model=list[ResearchRunDocument])
async def list_research_runs(
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> list[ResearchRunDocument]:
    """Return authenticated researcher's investigation history newest first."""
    return await repo.list_runs_for_owner(current_user.id)


@router.get("/research/run-summaries", response_model=list[ResearchRunSummary])
async def list_research_run_summaries(
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> list[ResearchRunSummary]:
    """Small list payloads with the same authentication and owner isolation as full runs."""
    return await repo.list_run_summaries_for_owner(current_user.id)


@router.get("/research/runs/{run_id}/view", response_model=ResearchRunDocument)
async def get_research_run_view(
    run_id: str,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> ResearchRunDocument:
    """Reader view containing real synthesis, citations and stages, without checkpoints."""
    run = await repo.get_run_view_for_owner(run_id, current_user.id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research run not found")
    return run


@router.get("/research/runs/{run_id}", response_model=ResearchRunDocument)
async def get_research_run(
    run_id: str,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> ResearchRunDocument:
    """Fetch full research synthesis and stage events for an owner's run."""
    run = await repo.get_run_for_owner(run_id, current_user.id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research run not found")
    return run


@router.post("/research/runs/{run_id}/cancel", response_model=ResearchRunDocument)
async def cancel_research_run(
    run_id: str,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
) -> ResearchRunDocument:
    """Mark an in-flight research run cancelled cleanly."""
    run = await repo.get_run_for_owner(run_id, current_user.id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research run not found")
    updated = await repo.request_cancellation(run_id, current_user.id)
    return updated or run


@router.get("/research/runs/{run_id}/stream")
async def stream_research_run(
    run_id: str,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
) -> StreamingResponse:
    """Stream SSE stage events with Last-Event-ID deduplication for reconnect resilience."""
    run = await repo.get_run_progress_for_owner(run_id, current_user.id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research run not found")

    after_seq = 0
    if last_event_id and last_event_id.isdigit():
        after_seq = int(last_event_id)

    async def event_generator() -> AsyncGenerator[str]:
        seen_seq = after_seq
        for _ in range(180):
            latest = await repo.get_run_progress_for_owner(run_id, current_user.id)
            if latest is None:
                break
            for stage in latest.stages:
                if stage.seq <= seen_seq:
                    continue
                seen_seq = stage.seq
                payload = stage.model_dump(mode="json")
                yield f"id: {stage.seq}\nevent: stage\ndata: {json.dumps(payload)}\n\n"
            if latest.status in _TERMINAL_RUN_STATUSES:
                terminal = json.dumps({"run_id": latest.id, "status": latest.status})
                yield f"event: done\ndata: {terminal}\n\n"
                return
            await asyncio.sleep(0.45)

        terminal = json.dumps({"run_id": run.id, "status": run.status})
        yield f"event: done\ndata: {terminal}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
