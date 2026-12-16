import asyncio
import contextlib
import logging
import time
from collections.abc import Generator
from typing import Any

from app.core.config import Settings
from app.core.db import MongoDatabaseType
from app.core.telemetry import TelemetryManager
from app.ingestion.acquisition import ArtifactAcquisitionService
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.literature.models.records import (
    LiteratureIngestionJobDocument,
    PaperAccessRightsDocument,
)
from app.literature.schemas.literature import LiteratureSearchRequest, UnifiedRankedPaper
from app.literature.services.fulltext_retrieval import FulltextRetrievalService
from app.literature.services.literature_search import UnifiedLiteratureSearchService
from app.memory.orchestrator import MemoryOrchestrator
from app.models.common import utc_now
from app.models.memory import MemoryRecordDocument
from app.models.paper import PaperDocument
from app.models.workspace import (
    PicoBreakdown,
    ResearchRunDocument,
    ResearchRunMetrics,
    ResearchRunStageEvent,
    ResearchSynthesisSummary,
)
from app.repositories.artifacts import ArtifactRepository
from app.repositories.literature import LiteratureRepository
from app.repositories.memory import MemoryRepository
from app.repositories.papers import PaperRepository
from app.repositories.search import SearchRepository
from app.repositories.workspaces import WorkspaceRepository
from app.research.chunk_retriever import LocalPassageRetriever, RetrievedPassage
from app.research.context_assembler import TokenBudgetManager
from app.research.coverage import EvidenceCoverageEvaluator, _normalize_query
from app.research.planner import build_research_plan
from app.research.query_understanding import understand_research_question
from app.research.state import (
    ExecutionBudgets,
    ResearchExecutionState,
)
from app.research.synthesis_engine import synthesize_and_verify
from app.research.tools import (
    GenericToolOutput,
    HybridRetrieveInput,
    RegisteredTool,
    ResearchToolRegistry,
    SearchLiteratureInput,
    ToolMetadata,
)
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.indexer import VectorIndexingService
from app.security.guardrails import get_guardrails_service

_LOGGER = logging.getLogger(__name__)


class UnifiedResearchOrchestrator:
    """Durable, bounded research harness connecting query understanding, 7-provider
    literature discovery, rights-gated full-text retrieval, hybrid retrieval,
    context assembly, Gemini synthesis, and claim-level verification + repair.
    """

    def __init__(
        self,
        *,
        db: MongoDatabaseType,
        settings: Settings,
        registry: LiteratureProviderRegistry,
        http_client: Any,
        telemetry: TelemetryManager | None = None,
    ) -> None:
        self._db = db
        self._settings = settings
        self._registry = registry
        self._http = http_client
        self._telemetry = telemetry

        self._workspace_repo = WorkspaceRepository(db)
        self._paper_repo = PaperRepository(db)
        self._lit_repo = LiteratureRepository(db)
        self._artifact_repo = ArtifactRepository(db)
        self._search_repo = SearchRepository(db)
        self._memory_repo = MemoryRepository(db)
        self._memory_orch = MemoryOrchestrator(repo=self._memory_repo, settings=settings)

        self._lit_search = UnifiedLiteratureSearchService(
            registry=registry,
            paper_repo=self._paper_repo,
            lit_repo=self._lit_repo,
            settings=settings,
        )
        self._acquisition = ArtifactAcquisitionService(
            http=http_client,
            settings=settings,
            repo=self._artifact_repo,
        )
        self._vector_indexer = VectorIndexingService(db=db, settings=settings)
        self._fulltext_svc = FulltextRetrievalService(
            registry=registry,
            paper_repo=self._paper_repo,
            lit_repo=self._lit_repo,
            artifact_repo=self._artifact_repo,
            acquisition=self._acquisition,
            settings=settings,
            workflow=None,
            vector_indexer=self._vector_indexer,
        )
        self._passage_retriever = LocalPassageRetriever(db)
        self._hybrid_retriever = HybridRetriever(
            db=db,
            settings=settings,
            bm25=self._passage_retriever,
        )
        self._coverage_eval = EvidenceCoverageEvaluator()
        self._tool_registry = self._build_tool_registry()

    def _build_tool_registry(self) -> ResearchToolRegistry:
        reg = ResearchToolRegistry()

        async def _handle_search(args: Any) -> GenericToolOutput:
            res = await self._lit_search.search(
                LiteratureSearchRequest(query=args.query, limit=args.limit),
                owner_user_id=None,
            )
            return GenericToolOutput(items_returned=len(res.items), payload=res)

        async def _handle_retrieve(args: Any) -> GenericToolOutput:
            # Payload passed through invoke raw_args context via _pending_retrieve_ctx
            ctx = getattr(self, "_retrieve_ctx", {})
            res = await self._hybrid_retriever.retrieve(
                query=args.query,
                papers=ctx.get("papers", []),
                is_public=True,
                final_top_k=args.top_k,
                profile=ctx.get("profile", "quick"),
            )
            return GenericToolOutput(items_returned=len(res.passages), payload=res)

        reg.register(
            RegisteredTool(
                metadata=ToolMetadata(
                    tool_id="search_literature",
                    purpose="Federated 7-provider scientific literature search",
                    required_permissions=["authenticated_researcher"],
                    side_effect="read_only",
                    timeout_sec=25.0,
                    max_retries=0,
                    budget_category="provider",
                    security_requirements=["presidio_sanitized_query", "ssrf_guard"],
                ),
                input_schema=SearchLiteratureInput,
                output_schema=GenericToolOutput,
                handler=_handle_search,
            )
        )
        reg.register(
            RegisteredTool(
                metadata=ToolMetadata(
                    tool_id="retrieve_passages",
                    purpose="Rights-aware hybrid Pinecone + BM25 passage retrieval",
                    required_permissions=["authenticated_researcher"],
                    side_effect="read_only",
                    timeout_sec=20.0,
                    max_retries=0,
                    budget_category="retrieval",
                    security_requirements=["namespace_isolation", "retraction_filter"],
                ),
                input_schema=HybridRetrieveInput,
                output_schema=GenericToolOutput,
                handler=_handle_retrieve,
            )
        )
        return reg

    @contextlib.contextmanager
    def _span(self, name: str, **attrs: str) -> Generator[str]:
        if self._telemetry is not None:
            with self._telemetry.span(name, attributes=attrs) as tid:
                yield tid
        else:
            yield ""

    async def _append_stage(
        self,
        run: ResearchRunDocument,
        state: ResearchExecutionState,
        *,
        status: Any,
        step_key: Any,
        label: str,
        detail: str,
        stage_status: Any = "completed",
        extra_updates: dict[str, Any] | None = None,
    ) -> bool:
        """Persist stage transition & checkpoint; returns False if caller cancelled."""
        latest = await self._workspace_repo.get_run_for_owner(run.id, run.owner_user_id)
        if latest is not None and latest.status == "cancelled":
            state.cancellation_requested = True
            state.loop_termination_reason = "user_cancelled"
            return False

        run.stages.append(
            ResearchRunStageEvent(
                seq=len(run.stages) + 1,
                step_key=step_key,
                label=label,
                status=stage_status,
                detail=detail,
            )
        )
        state.current_stage = str(status)
        state.checkpoint_version += 1
        updates: dict[str, Any] = {
            "status": status,
            "stages": [s.model_dump(mode="python") for s in run.stages],
        }
        if extra_updates:
            updates.update(extra_updates)
        await self._workspace_repo.save_checkpoint(
            run.id, run.owner_user_id, state, extra_fields=updates
        )
        return True

    def _init_or_restore_state(self, run: ResearchRunDocument) -> ResearchExecutionState:
        if run.execution_state:
            try:
                restored = ResearchExecutionState.model_validate(run.execution_state)
                restored.attempt_count = run.attempt_count
                restored.worker_id = run.worker_id
                return restored
            except Exception:
                _LOGGER.warning("Failed to restore checkpoint for run=%s; starting fresh", run.id)
        budgets = ExecutionBudgets.for_profile(
            run.execution_profile,
            deadline_sec=self._settings.research_execution_timeout_sec,
            max_fulltext_downloads=self._settings.research_max_fulltext_downloads,
        )
        return ResearchExecutionState(
            run_id=run.id,
            owner_user_id=run.owner_user_id,
            original_question=run.question,
            domain=run.domain,
            execution_profile=run.execution_profile,
            search_queries=list(run.search_queries),
            budgets=budgets,
            worker_id=run.worker_id,
            attempt_count=run.attempt_count,
        )

    async def _build_continuity_memories(
        self, run: ResearchRunDocument
    ) -> list[MemoryRecordDocument]:
        """Load recent user runs for continuity and revalidate paper retraction/rights."""
        prior_runs = await self._workspace_repo.list_runs_for_owner(run.owner_user_id)
        continuity_items: list[MemoryRecordDocument] = []
        for prev in prior_runs:
            if prev.id == run.id or prev.synthesis is None:
                continue
            if prev.project_id and run.project_id and prev.project_id != run.project_id:
                continue
            valid_titles: list[str] = []
            for cite in prev.synthesis.citations[:4]:
                paper = await self._paper_repo.get_by_id(cite.paper_id)
                if paper is None or paper.retraction.is_retracted:
                    continue
                rights = await self._lit_repo.get_access_rights(cite.paper_id)
                if rights is not None and (
                    rights.storage_permitted == "denied"
                    or rights.ai_processing_permitted == "denied"
                ):
                    continue
                valid_titles.append(cite.paper_title)
            summary_snippet = prev.synthesis.research_summary[:260].strip()
            cites_str = "; ".join(valid_titles) if valid_titles else "none revalidated"
            text = (
                f"Prior run ({prev.id}): Q='{prev.question[:120]}' | "
                f"Summary='{summary_snippet}' | Validated papers=[{cites_str}]"
            )
            continuity_items.append(
                MemoryRecordDocument(
                    memory_id=f"continuity-{prev.id}",
                    owner_user_id=run.owner_user_id,
                    category="research_history",
                    content=text,
                    sanitized_content=text,
                    source_run_id=prev.id,
                    project_id=prev.project_id,
                    consent_source="explicit_prompt_command",
                )
            )
            if len(continuity_items) >= 2:
                break
        return continuity_items

    async def execute_run(
        self,
        run: ResearchRunDocument,
        *,
        user_pico: PicoBreakdown | None = None,
    ) -> ResearchRunDocument:
        """Execute bounded, checkpointed research lifecycle inside execution deadline."""
        started = time.monotonic()
        metrics = ResearchRunMetrics()
        provider_failures: list[str] = []
        state = self._init_or_restore_state(run)
        budget_mgr = TokenBudgetManager(max_context_tokens=state.budgets.max_context_tokens)

        try:
            with self._span(
                "research_run",
                run_id=run.id,
                profile=state.execution_profile,
            ):
                async with asyncio.timeout(state.budgets.deadline_sec):
                    guardrails = get_guardrails_service()
                    safe_question, input_decisions = await guardrails.evaluate_input_runtime(
                        run.question
                    )
                    state.sanitized_question = safe_question
                    state.security_decisions.extend(
                        [
                            {
                                "policy_id": d.policy_id,
                                "stage": d.stage,
                                "action": d.action,
                                "reason_code": d.reason_code,
                            }
                            for d in input_decisions
                        ]
                    )
                    blocked_input = next((d for d in input_decisions if d.blocked), None)
                    if blocked_input is not None:
                        state.loop_termination_reason = "security_policy_blocked"
                        summary = ResearchSynthesisSummary(
                            research_summary=(
                                "Research execution blocked by security policy "
                                f"({blocked_input.reason_code})."
                            ),
                            limitations=[
                                f"Security policy blocked input: {blocked_input.reason_code}"
                            ],
                            insufficient_evidence=False,
                            ai_synthesis_available=False,
                            metrics=metrics,
                            summary_note="Request rejected by input security policy.",
                        )
                        await self._workspace_repo.save_checkpoint(
                            run.id,
                            run.owner_user_id,
                            state,
                            extra_fields={
                                "status": "failed",
                                "error_message": (
                                    f"Security policy blocked request: {blocked_input.reason_code}"
                                ),
                                "synthesis": summary.model_dump(mode="python"),
                                "completed_at": utc_now(),
                            },
                        )
                        return run

                    memory_ctx = await self._memory_orch.retrieve_for_query(
                        owner_user_id=run.owner_user_id,
                        query=safe_question,
                        project_id=run.project_id,
                    )
                    memory_items = list(memory_ctx.items)
                    if memory_ctx.continuity_requested:
                        continuity_items = await self._build_continuity_memories(run)
                        seen_mem_ids = {m.memory_id for m in memory_items}
                        for c_item in continuity_items:
                            if c_item.memory_id not in seen_mem_ids:
                                memory_items.append(c_item)
                                seen_mem_ids.add(c_item.memory_id)

                    # 1. Query Understanding & Research Planning
                    with self._span("understanding_and_planning", run_id=run.id):
                        understanding = await understand_research_question(
                            safe_question,
                            settings=self._settings,
                            user_pico=user_pico,
                            profile=state.execution_profile,
                        )
                        search_queries = understanding.search_queries[
                            : self._settings.research_max_search_variants
                        ]
                        plan = build_research_plan(
                            understanding, profile=state.execution_profile
                        )
                        state.domain = understanding.domain
                        state.intent = understanding.intent
                        state.constraints = understanding.constraints
                        state.plan = plan
                        state.search_queries = search_queries

                    if not await self._append_stage(
                        run,
                        state,
                        status="understanding_query",
                        step_key="understanding_query",
                        label="Understanding research question",
                        detail=(
                            f"Domain={understanding.domain}; intent={understanding.intent}; "
                            f"plan={plan.complexity} ({len(plan.dimensions)} dimension(s))"
                        ),
                        extra_updates={
                            "domain": understanding.domain,
                            "search_queries": search_queries,
                            "pico": understanding.pico.model_dump(mode="python"),
                        },
                    ):
                        return run

                    # 2. Bounded Iterative Discovery & Retrieval Loop
                    discovered_map: dict[str, UnifiedRankedPaper] = {}
                    duplicates_removed = 0
                    passages: list[RetrievedPassage] = []
                    executed_norm: set[str] = {_normalize_query(q) for q in state.executed_queries}

                    # Restore candidate papers if resuming from a checkpoint
                    if state.candidate_paper_ids:
                        for pid in state.candidate_paper_ids:
                            p_doc = await self._paper_repo.get_by_id(pid)
                            if p_doc is not None:
                                rights = await self._lit_repo.get_access_rights(
                                    pid
                                ) or PaperAccessRightsDocument(paper_id=pid)
                                discovered_map[pid] = UnifiedRankedPaper(
                                    paper=p_doc,
                                    access_rights=rights,
                                    relevance_score=5.0,
                                    ranking_reasons=["checkpoint_restored"],
                                )

                    pending_queries = [
                        q for q in search_queries if _normalize_query(q) not in executed_norm
                    ]
                    if not pending_queries and not discovered_map:
                        pending_queries = list(search_queries)

                    max_iters = state.budgets.max_iterations
                    for iteration in range(1, max_iters + 1):
                        if state.budgets.remaining_iterations <= 0:
                            state.loop_termination_reason = "iteration_budget_exhausted"
                            break

                        state.current_iteration = iteration
                        state.budgets.remaining_iterations -= 1

                        with self._span(
                            f"research_iteration_{iteration}",
                            run_id=run.id,
                            iteration=str(iteration),
                        ):
                            # 2a. Local + External Literature Discovery
                            if iteration == 1 and not discovered_map:
                                local_q = (
                                    understanding.technique_or_intervention or search_queries[0]
                                )
                                local_papers, _ = await self._search_repo.search_papers(
                                    query=local_q, limit=12
                                )
                                ext_queries = (
                                    pending_queries[:1]
                                    if state.execution_profile == "quick"
                                    else pending_queries
                                )
                                if len(local_papers) < 5:
                                    for sq in ext_queries:
                                        if state.budgets.remaining_provider_calls <= 0:
                                            break
                                        tool_out, rec = await self._tool_registry.invoke(
                                            "search_literature",
                                            {"query": sq, "limit": 12},
                                            iteration=iteration,
                                            budget_remaining=state.budgets.remaining_provider_calls,
                                        )
                                        state.budgets.remaining_provider_calls -= 1
                                        state.executed_queries.append(sq)
                                        executed_norm.add(_normalize_query(sq))
                                        state.tool_records.append(rec)
                                        if tool_out is None or tool_out.payload is None:
                                            continue
                                        res = tool_out.payload
                                        for f in res.provider_failures:
                                            msg = f"{f.provider}: {f.error_type}"
                                            if msg not in provider_failures:
                                                provider_failures.append(msg)
                                        for item in res.items:
                                            if item.paper.id in discovered_map:
                                                duplicates_removed += 1
                                            else:
                                                discovered_map[item.paper.id] = item
                                for lp in local_papers:
                                    if lp.id not in discovered_map:
                                        rights = await self._lit_repo.get_access_rights(
                                            lp.id
                                        ) or PaperAccessRightsDocument(paper_id=lp.id)
                                        discovered_map[lp.id] = UnifiedRankedPaper(
                                            paper=lp,
                                            access_rights=rights,
                                            relevance_score=5.0,
                                            ranking_reasons=["local_corpus"],
                                        )
                            elif iteration > 1 and pending_queries:
                                for sq in pending_queries:
                                    if state.budgets.remaining_provider_calls <= 0:
                                        break
                                    tool_out, rec = await self._tool_registry.invoke(
                                        "search_literature",
                                        {"query": sq, "limit": 8},
                                        iteration=iteration,
                                        budget_remaining=state.budgets.remaining_provider_calls,
                                    )
                                    state.budgets.remaining_provider_calls -= 1
                                    state.executed_queries.append(sq)
                                    executed_norm.add(_normalize_query(sq))
                                    state.tool_records.append(rec)
                                    if tool_out is None or tool_out.payload is None:
                                        continue
                                    res = tool_out.payload
                                    for item in res.items:
                                        if item.paper.id not in discovered_map:
                                            discovered_map[item.paper.id] = item

                            ranked_items = sorted(
                                discovered_map.values(),
                                key=lambda x: x.relevance_score,
                                reverse=True,
                            )[: self._settings.research_max_candidate_papers]
                            state.candidate_paper_ids = [i.paper.id for i in ranked_items]
                            metrics.papers_discovered = len(discovered_map)
                            metrics.duplicates_removed = duplicates_removed
                            metrics.papers_shortlisted = len(ranked_items)

                            if iteration == 1:
                                if not await self._append_stage(
                                    run,
                                    state,
                                    status="searching_literature",
                                    step_key="searching_literature",
                                    label="Searching scientific databases",
                                    detail=(
                                        f"Discovered {metrics.papers_discovered} unique paper(s) "
                                        f"(duplicates suppressed: {duplicates_removed})"
                                    ),
                                ):
                                    return run

                            if not ranked_items and provider_failures:
                                state.loop_termination_reason = "all_providers_failed"
                                summary = ResearchSynthesisSummary(
                                    research_summary=(
                                        "All queried scientific literature providers failed."
                                    ),
                                    limitations=provider_failures,
                                    insufficient_evidence=True,
                                    ai_synthesis_available=bool(self._settings.gemini_api_key),
                                    provider_failures=provider_failures,
                                    metrics=metrics,
                                    summary_note=(
                                        "Technical provider failure prevented literature discovery."
                                    ),
                                )
                                await self._workspace_repo.save_checkpoint(
                                    run.id,
                                    run.owner_user_id,
                                    state,
                                    extra_fields={
                                        "status": "failed",
                                        "error_message": "; ".join(provider_failures),
                                        "synthesis": summary.model_dump(mode="python"),
                                        "completed_at": utc_now(),
                                    },
                                )
                                return run

                            # 2b. Access Resolution & Permitted Full-Text Acquisition
                            oa_permitted: list[UnifiedRankedPaper] = []
                            if iteration == 1:
                                for item in ranked_items:
                                    metrics.access_resolved += 1
                                    st = item.access_rights.access_status
                                    if (
                                        item.access_rights.tdm_permitted == "allowed"
                                        and item.access_rights.storage_permitted == "allowed"
                                        and item.access_rights.fulltext_url
                                    ):
                                        oa_permitted.append(item)
                                    elif st == "abstract_only":
                                        metrics.abstract_only_count += 1
                                    elif st in {"restricted", "licensed_access"}:
                                        metrics.restricted_count += 1

                                if not await self._append_stage(
                                    run,
                                    state,
                                    status="resolving_access",
                                    step_key="resolving_access",
                                    label="Resolving full-text access & licenses",
                                    detail=(
                                        f"{len(oa_permitted)} permitted OA full-text candidate(s)"
                                        f", {metrics.abstract_only_count} abstract-only, "
                                        f"{metrics.restricted_count} restricted"
                                    ),
                                ):
                                    return run

                                skip_slow_pdf = (
                                    state.execution_profile == "quick"
                                    and plan.complexity == "simple"
                                )
                                for item in oa_permitted[: state.budgets.max_fulltext_downloads]:
                                    if state.budgets.remaining_fulltext_downloads <= 0:
                                        break
                                    existing_chunks = await self._lit_repo.count_chunks_for_paper(
                                        item.paper.id
                                    )
                                    if existing_chunks > 0:
                                        metrics.fulltext_retrieved += 1
                                        metrics.chunks_indexed += existing_chunks
                                        continue
                                    if skip_slow_pdf:
                                        continue
                                    job = LiteratureIngestionJobDocument(
                                        idempotency_key=f"run:{run.id}:{item.paper.id}",
                                        owner_user_id=run.owner_user_id,
                                        paper_id=item.paper.id,
                                        source_provider=item.access_rights.retrieval_method,
                                    )
                                    saved_job, _ = await self._lit_repo.create_or_get_job(job)
                                    done_job = await self._fulltext_svc.execute_job(
                                        job=saved_job,
                                        paper=item.paper,
                                        access_rights=item.access_rights,
                                        run_rag_extraction=False,
                                    )
                                    state.budgets.remaining_fulltext_downloads -= 1
                                    if done_job.status == "completed":
                                        metrics.fulltext_retrieved += 1
                                        metrics.chunks_indexed += done_job.chunks_created

                                if not await self._append_stage(
                                    run,
                                    state,
                                    status="retrieving_documents",
                                    step_key="retrieving_documents",
                                    label="Retrieving & indexing permitted full text",
                                    detail=(
                                        f"Processed {metrics.fulltext_retrieved} full-text "
                                        f"document(s) ({metrics.chunks_indexed} coordinate chunks)"
                                    ),
                                ):
                                    return run

                            # 2c. Hybrid Retrieval + NeMo Passage Rail
                            papers_list: list[PaperDocument] = [i.paper for i in ranked_items]
                            if (
                                iteration == 1
                                and self._vector_indexer._pinecone.enabled  # noqa: SLF001
                                and not (
                                    state.execution_profile == "quick"
                                    and plan.complexity == "simple"
                                )
                            ):
                                bg_limit = 3 if state.execution_profile == "quick" else 6

                                async def _bg_index(
                                    items_to_index: list[UnifiedRankedPaper] = ranked_items[
                                        :bg_limit
                                    ],
                                ) -> None:
                                    await asyncio.gather(
                                        *(
                                            self._vector_indexer.index_paper(
                                                paper=item.paper,
                                                access_rights=item.access_rights,
                                                is_public=True,
                                            )
                                            for item in items_to_index
                                        ),
                                        return_exceptions=True,
                                    )

                                asyncio.create_task(_bg_index())

                            is_simple_quick = (
                                state.execution_profile == "quick"
                                and plan.complexity == "simple"
                            )
                            target_k = (
                                6
                                if is_simple_quick
                                else (10 if state.execution_profile == "quick" else 16)
                            )
                            self._retrieve_ctx = {
                                "papers": papers_list,
                                "profile": state.execution_profile,
                            }
                            ret_out, ret_rec = await self._tool_registry.invoke(
                                "retrieve_passages",
                                {
                                    "query": f"{safe_question} {' '.join(understanding.concepts)}",
                                    "top_k": target_k,
                                },
                                iteration=iteration,
                            )
                            state.tool_records.append(ret_rec)
                            if ret_out is not None and ret_out.payload is not None:
                                retrieval_res = ret_out.payload
                            else:
                                retrieval_res = await self._hybrid_retriever.retrieve(
                                    query=f"{safe_question} {' '.join(understanding.concepts)}",
                                    papers=papers_list,
                                    is_public=True,
                                    final_top_k=target_k,
                                    profile=state.execution_profile,
                                )
                            passages, ret_decisions = guardrails.evaluate_retrieval_passages(
                                retrieval_res.passages
                            )
                            state.selected_passage_ids = [p.passage_id for p in passages]
                            metrics.passages_retrieved = len(passages)
                            metrics.iterations_executed = iteration

                            # 2d. Evidence Coverage Assessment & Loop Exit Check
                            with self._span("coverage_evaluation", run_id=run.id):
                                cov = self._coverage_eval.evaluate(
                                    question=safe_question,
                                    understanding=understanding,
                                    plan=plan,
                                    passages=passages,
                                    profile=state.execution_profile,
                                )
                            state.coverage = cov
                            state.knowledge_gaps = list(cov.gaps)

                            backends_label = ", ".join(retrieval_res.used_backends) or "bm25"
                            if not await self._append_stage(
                                run,
                                state,
                                status="retrieving_evidence",
                                step_key="retrieving_evidence",
                                label=f"Retrieving evidence (iteration {iteration}/{max_iters})",
                                detail=(
                                    f"Selected {len(passages)} passage(s) across "
                                    f"{len(papers_list)} paper(s) [{backends_label}]; "
                                    f"coverage_sufficient={cov.sufficient}"
                                ),
                            ):
                                return run

                            if cov.sufficient:
                                state.loop_termination_reason = "coverage_sufficient"
                                break
                            if state.execution_profile == "quick" or iteration >= max_iters:
                                state.loop_termination_reason = (
                                    "quick_profile_single_pass"
                                    if state.execution_profile == "quick"
                                    else "max_iterations_reached"
                                )
                                break

                            pending_queries = self._coverage_eval.generate_refinement_queries(
                                question=safe_question,
                                understanding=understanding,
                                coverage=cov,
                                executed_queries=state.executed_queries,
                                max_queries=2,
                            )
                            if not pending_queries:
                                state.loop_termination_reason = "no_novel_refinement_queries"
                                break

                    # 3. Context Assembly, Synthesis & Claim-Level Verification + Repair
                    metrics.duration_ms = round((time.monotonic() - started) * 1000.0, 2)
                    with self._span("synthesis_and_verification", run_id=run.id):
                        raw_synthesis, outcomes, repairs, _ = await synthesize_and_verify(
                            question=safe_question,
                            passages=passages,
                            metrics=metrics,
                            provider_failures=provider_failures,
                            settings=self._settings,
                            plan=state.plan,
                            budget_manager=budget_mgr,
                            profile=state.execution_profile,
                            memory_items=memory_items,
                        )
                    state.verification_outcomes = outcomes
                    state.repair_attempts = repairs
                    state.model_usage = budget_mgr.usage
                    state.contradictory_findings = list(raw_synthesis.contradictory_findings)
                    if state.knowledge_gaps:
                        for g in state.knowledge_gaps:
                            if g not in raw_synthesis.research_gaps:
                                raw_synthesis.research_gaps.append(g)

                    synthesis, out_decisions = guardrails.evaluate_output(raw_synthesis)
                    for dec in out_decisions:
                        if dec.action != "allow":
                            _LOGGER.info(
                                "Security output decision run=%s policy=%s action=%s code=%s",
                                run.id,
                                dec.policy_id,
                                dec.action,
                                dec.reason_code,
                            )

                    terminal_status: Any = "completed"
                    if synthesis.insufficient_evidence:
                        terminal_status = "insufficient_evidence"
                    elif (
                        not synthesis.ai_synthesis_available
                        or not state.coverage.sufficient
                        or (provider_failures and len(synthesis.citations) < 3)
                    ):
                        terminal_status = "partially_completed"
                    state.final_result_status = str(terminal_status)

                    await self._append_stage(
                        run,
                        state,
                        status=terminal_status,
                        step_key="verifying_citations",
                        label="Verifying citations & finalizing report",
                        detail=(
                            f"Verified {len(synthesis.citations)} citation(s) "
                            f"(repairs={repairs}, status={terminal_status})"
                        ),
                        extra_updates={
                            "synthesis": synthesis.model_dump(mode="python"),
                            "completed_at": utc_now(),
                        },
                    )

        except Exception as exc:
            _LOGGER.exception("Research run %s failed: %s", run.id, type(exc).__name__)
            state.loop_termination_reason = f"exception:{type(exc).__name__}"
            await self._workspace_repo.save_checkpoint(
                run.id,
                run.owner_user_id,
                state,
                extra_fields={
                    "status": "failed",
                    "error_message": f"Execution error: {type(exc).__name__}",
                    "completed_at": utc_now(),
                },
            )

        final = await self._workspace_repo.get_run_for_owner(run.id, run.owner_user_id)
        return final or run
