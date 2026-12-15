import asyncio
import logging
import time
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
from app.models.common import utc_now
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
from app.repositories.papers import PaperRepository
from app.repositories.search import SearchRepository
from app.repositories.workspaces import WorkspaceRepository
from app.research.chunk_retriever import LocalPassageRetriever
from app.research.query_understanding import understand_research_question
from app.research.synthesis_engine import synthesize_grounded_report
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.indexer import VectorIndexingService
from app.security.guardrails import get_guardrails_service

_LOGGER = logging.getLogger(__name__)


class UnifiedResearchOrchestrator:
    """Durable multi-stage research workflow connecting query understanding, 7-provider
    literature discovery, rights-gated full-text retrieval, BM25 chunk retrieval,
    Gemini synthesis, and claim-level citation verification.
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

    async def _append_stage(
        self,
        run: ResearchRunDocument,
        *,
        status: Any,
        step_key: Any,
        label: str,
        detail: str,
        stage_status: Any = "completed",
        extra_updates: dict[str, Any] | None = None,
    ) -> bool:
        """Persist stage transition; returns False if caller cancelled the run."""
        latest = await self._workspace_repo.get_run_for_owner(run.id, run.owner_user_id)
        if latest is not None and latest.status == "cancelled":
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
        updates: dict[str, Any] = {
            "status": status,
            "stages": [s.model_dump(mode="python") for s in run.stages],
        }
        if extra_updates:
            updates.update(extra_updates)
        await self._workspace_repo.update_run_for_owner(run.id, run.owner_user_id, updates)
        return True

    async def execute_run(
        self,
        run: ResearchRunDocument,
        *,
        user_pico: PicoBreakdown | None = None,
    ) -> ResearchRunDocument:
        """Execute full research lifecycle inside configured execution timeout."""
        started = time.monotonic()
        metrics = ResearchRunMetrics()
        provider_failures: list[str] = []

        try:
            async with asyncio.timeout(self._settings.research_execution_timeout_sec):
                guardrails = get_guardrails_service()
                safe_question, input_decisions = await guardrails.evaluate_input_runtime(
                    run.question
                )
                for dec in input_decisions:
                    _LOGGER.info(
                        "Security policy decision run=%s policy=%s stage=%s action=%s code=%s",
                        run.id,
                        dec.policy_id,
                        dec.stage,
                        dec.action,
                        dec.reason_code,
                    )
                blocked_input = next((d for d in input_decisions if d.blocked), None)
                if blocked_input is not None:
                    summary = ResearchSynthesisSummary(
                        research_summary=(
                            "Research execution blocked by security policy "
                            f"({blocked_input.reason_code})."
                        ),
                        limitations=[f"Security policy blocked input: {blocked_input.reason_code}"],
                        insufficient_evidence=False,
                        ai_synthesis_available=False,
                        metrics=metrics,
                        summary_note="Request rejected by input security policy.",
                    )
                    await self._workspace_repo.update_run_for_owner(
                        run.id,
                        run.owner_user_id,
                        {
                            "status": "failed",
                            "error_message": (
                                f"Security policy blocked request: {blocked_input.reason_code}"
                            ),
                            "synthesis": summary.model_dump(mode="python"),
                            "completed_at": utc_now(),
                        },
                    )
                    return run

                # 1. Query Understanding (on Presidio-sanitized question)
                understanding = await understand_research_question(
                    safe_question, settings=self._settings, user_pico=user_pico
                )
                search_queries = understanding.search_queries[
                    : self._settings.research_max_search_variants
                ]
                if not await self._append_stage(
                    run,
                    status="understanding_query",
                    step_key="understanding_query",
                    label="Understanding research question",
                    detail=(
                        f"Domain={understanding.domain}; "
                        f"concepts={', '.join(understanding.concepts[:6]) or 'n/a'}"
                    ),
                    extra_updates={
                        "domain": understanding.domain,
                        "search_queries": search_queries,
                        "pico": understanding.pico.model_dump(mode="python"),
                    },
                ):
                    return run

                # 2. Local + External Federated Literature Discovery
                local_papers, _ = await self._search_repo.search_papers(
                    query=search_queries[0], limit=10
                )
                discovered_map: dict[str, UnifiedRankedPaper] = {}
                duplicates_removed = 0
                raw_candidates = len(local_papers)

                # Run external search whenever local corpus has < 5 matching papers (or empty)
                if len(local_papers) < 5:
                    for sq in search_queries:
                        res = await self._lit_search.search(
                            LiteratureSearchRequest(query=sq, limit=12),
                            owner_user_id=run.owner_user_id,
                        )
                        raw_candidates += res.total_results
                        for f in res.provider_failures:
                            msg = f"{f.provider}: {f.error_type}"
                            if msg not in provider_failures:
                                provider_failures.append(msg)
                        for item in res.items:
                            if item.paper.id in discovered_map:
                                duplicates_removed += 1
                            else:
                                discovered_map[item.paper.id] = item

                # Include any local papers not already in external results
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

                ranked_items = sorted(
                    discovered_map.values(),
                    key=lambda x: x.relevance_score,
                    reverse=True,
                )[: self._settings.research_max_candidate_papers]
                metrics.papers_discovered = len(discovered_map)
                metrics.duplicates_removed = duplicates_removed
                metrics.papers_shortlisted = len(ranked_items)

                if not await self._append_stage(
                    run,
                    status="searching_literature",
                    step_key="searching_literature",
                    label="Searching scientific databases",
                    detail=(
                        f"Discovered {metrics.papers_discovered} unique paper(s) across "
                        f"query variants (duplicates suppressed: {duplicates_removed})"
                    ),
                    extra_updates={"paper_ids": [i.paper.id for i in ranked_items]},
                ):
                    return run

                # Handle total external failure when 0 papers found
                if not ranked_items and provider_failures:
                    summary = ResearchSynthesisSummary(
                        research_summary="All queried scientific literature providers failed.",
                        limitations=provider_failures,
                        insufficient_evidence=True,
                        ai_synthesis_available=bool(self._settings.gemini_api_key),
                        provider_failures=provider_failures,
                        metrics=metrics,
                        summary_note="Technical provider failure prevented literature discovery.",
                    )
                    await self._workspace_repo.update_run_for_owner(
                        run.id,
                        run.owner_user_id,
                        {
                            "status": "failed",
                            "error_message": "; ".join(provider_failures),
                            "synthesis": summary.model_dump(mode="python"),
                            "completed_at": utc_now(),
                        },
                    )
                    return run

                # 3. Access Resolution & Permitted Full-Text Retrieval
                oa_permitted: list[UnifiedRankedPaper] = []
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
                    status="resolving_access",
                    step_key="resolving_access",
                    label="Resolving full-text access & licenses",
                    detail=(
                        f"{len(oa_permitted)} permitted OA full-text candidate(s), "
                        f"{metrics.abstract_only_count} abstract-only, "
                        f"{metrics.restricted_count} restricted"
                    ),
                ):
                    return run

                # Retrieve up to configured full-text budget sequentially/bounded
                for item in oa_permitted[: self._settings.research_max_fulltext_downloads]:
                    existing_chunks = await self._lit_repo.count_chunks_for_paper(item.paper.id)
                    if existing_chunks > 0:
                        metrics.fulltext_retrieved += 1
                        metrics.chunks_indexed += existing_chunks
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
                    if done_job.status == "completed":
                        metrics.fulltext_retrieved += 1
                        metrics.chunks_indexed += done_job.chunks_created

                if not await self._append_stage(
                    run,
                    status="retrieving_documents",
                    step_key="retrieving_documents",
                    label="Retrieving & indexing permitted full text",
                    detail=(
                        f"Processed {metrics.fulltext_retrieved} full-text document(s) "
                        f"({metrics.chunks_indexed} coordinate chunks)"
                    ),
                ):
                    return run

                # 4. Schedule background Pinecone indexing for newly discovered permitted papers
                #    so the live query path stays fast while BM25 + Pinecone search immediately.
                papers_list: list[PaperDocument] = [i.paper for i in ranked_items]
                if self._vector_indexer._pinecone.enabled:  # noqa: SLF001
                    limit = self._settings.research_max_candidate_papers

                    async def _bg_index() -> None:
                        await asyncio.gather(
                            *(
                                self._vector_indexer.index_paper(
                                    paper=item.paper,
                                    access_rights=item.access_rights,
                                    is_public=True,
                                )
                                for item in ranked_items[:limit]
                            ),
                            return_exceptions=True,
                        )

                    asyncio.create_task(_bg_index())
                retrieval_res = await self._hybrid_retriever.retrieve(
                    query=f"{safe_question} {' '.join(understanding.concepts)}",
                    papers=papers_list,
                    is_public=True,
                    final_top_k=self._settings.research_max_retrieved_passages,
                )
                passages, ret_decisions = guardrails.evaluate_retrieval_passages(
                    retrieval_res.passages
                )
                for dec in ret_decisions:
                    if dec.action != "allow":
                        _LOGGER.info(
                            "Security retrieval run=%s policy=%s action=%s code=%s meta=%s",
                            run.id,
                            dec.policy_id,
                            dec.action,
                            dec.reason_code,
                            dec.audit_metadata,
                        )
                metrics.passages_retrieved = len(passages)
                backends_label = ", ".join(retrieval_res.used_backends) or "bm25"

                if not await self._append_stage(
                    run,
                    status="retrieving_evidence",
                    step_key="retrieving_evidence",
                    label="Retrieving relevant passages & evidence",
                    detail=(
                        f"Selected {len(passages)} passage(s) across {len(papers_list)} paper(s) "
                        f"[{backends_label}]"
                    ),
                ):
                    return run

                # 5. Grounded Synthesis & Claim-Level Citation Verification
                metrics.duration_ms = round((time.monotonic() - started) * 1000.0, 2)
                raw_synthesis = await synthesize_grounded_report(
                    question=safe_question,
                    passages=passages,
                    metrics=metrics,
                    provider_failures=provider_failures,
                    settings=self._settings,
                )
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
                elif not synthesis.ai_synthesis_available or provider_failures:
                    terminal_status = "partially_completed"

                await self._append_stage(
                    run,
                    status=terminal_status,
                    step_key="verifying_citations",
                    label="Verifying citations & finalizing report",
                    detail=(
                        f"Verified {len(synthesis.citations)} citation(s) "
                        f"(status={terminal_status})"
                    ),
                    extra_updates={
                        "synthesis": synthesis.model_dump(mode="python"),
                        "completed_at": utc_now(),
                    },
                )

        except Exception as exc:
            _LOGGER.exception("Research run %s failed: %s", run.id, type(exc).__name__)
            await self._workspace_repo.update_run_for_owner(
                run.id,
                run.owner_user_id,
                {
                    "status": "failed",
                    "error_message": f"Execution error: {type(exc).__name__}",
                    "completed_at": utc_now(),
                },
            )

        final = await self._workspace_repo.get_run_for_owner(run.id, run.owner_user_id)
        return final or run
