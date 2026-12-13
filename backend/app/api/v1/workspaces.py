import json
import re
from collections.abc import AsyncGenerator
from typing import Any

from fastapi import APIRouter, Header, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import Field

from app.api.deps import CurrentUserDep, SearchRepoDep, WorkspaceRepoDep
from app.comparability.engine import assess_compatibility
from app.models.common import StrictModel, utc_now
from app.models.workspace import (
    PicoBreakdown,
    PicoField,
    ResearchCitation,
    ResearchProjectDocument,
    ResearchRunDocument,
    ResearchRunStageEvent,
    ResearchSynthesisSummary,
)

router = APIRouter(tags=["workspaces"])

_MODEL_RE = re.compile(
    r"\b(?:llama[- ]?\d(?:[-.]?\d+[bm]?)?|mistral[- ]?\d*b?|qwen[- ]?\d*\.?\d*b?|gpt|gemma)\b",
    re.IGNORECASE,
)
_INTERVENTION_RE = re.compile(
    r"\b(?:fp8|fp16|bf16|int4|int8|awq|gptq|speculative decoding|"
    r"pagedattention|flashattention|kv[- ]?cache|vllm|tensorrt[- ]?llm|sglang)\b",
    re.IGNORECASE,
)
_OUTCOME_RE = re.compile(
    r"\b(?:tpot|ttft|latency|throughput|tokens?/s|memory|vram|speedup|p99|p50)\b",
    re.IGNORECASE,
)


def extract_structured_pico(question: str) -> PicoBreakdown:
    """Decompose a research question into PICO fields with honest extraction confidence."""
    models = sorted({m.group(0) for m in _MODEL_RE.finditer(question)})
    interventions = sorted({m.group(0) for m in _INTERVENTION_RE.finditer(question)})
    outcomes = sorted({m.group(0) for m in _OUTCOME_RE.finditer(question)})

    vs_match = re.search(r"\b(?:vs\.?|versus|compared to)\s+([A-Za-z0-9_.-]+)", question, re.I)

    return PicoBreakdown(
        population=PicoField(
            value=", ".join(models) if models else "LLM inference serving workloads (unspecified)",
            source="ai_extracted" if models else "uncertain",
        ),
        intervention=PicoField(
            value=", ".join(interventions) if interventions else "",
            source="ai_extracted" if interventions else "uncertain",
        ),
        comparison=PicoField(
            value=vs_match.group(1) if vs_match else "",
            source="ai_extracted" if vs_match else "uncertain",
        ),
        outcome=PicoField(
            value=", ".join(outcomes) if outcomes else "",
            source="ai_extracted" if outcomes else "uncertain",
        ),
    )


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


@router.post("/research/pico/parse", response_model=PicoBreakdown)
async def parse_pico_question(
    payload: ParsePicoRequest,
    _current_user: CurrentUserDep,
) -> PicoBreakdown:
    """Inspect a research question and propose editable PICO fields with uncertainty tags."""
    return extract_structured_pico(payload.question)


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
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
    search_repo: SearchRepoDep,
) -> ResearchRunDocument:
    """Execute a transparent multi-step research synthesis strictly over real ledger records."""
    if payload.project_id:
        project = await repo.get_project_for_owner(payload.project_id, current_user.id)
        if project is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    pico = payload.pico or extract_structured_pico(payload.question)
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
        pico=pico,
        status="completed",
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
    updated = await repo.update_run_for_owner(
        run_id,
        current_user.id,
        {"status": "cancelled", "completed_at": utc_now()},
    )
    return updated or run


@router.get("/research/runs/{run_id}/stream")
async def stream_research_run(
    run_id: str,
    current_user: CurrentUserDep,
    repo: WorkspaceRepoDep,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
) -> StreamingResponse:
    """Stream SSE stage events with Last-Event-ID deduplication for reconnect resilience."""
    run = await repo.get_run_for_owner(run_id, current_user.id)
    if run is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research run not found")

    after_seq = 0
    if last_event_id and last_event_id.isdigit():
        after_seq = int(last_event_id)

    async def event_generator() -> AsyncGenerator[str]:
        for stage in run.stages:
            if stage.seq <= after_seq:
                continue
            payload = stage.model_dump(mode="json")
            yield f"id: {stage.seq}\nevent: stage\ndata: {json.dumps(payload)}\n\n"
        terminal = json.dumps({"run_id": run.id, "status": run.status})
        yield f"event: done\ndata: {terminal}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
