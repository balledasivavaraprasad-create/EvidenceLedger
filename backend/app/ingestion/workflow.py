import time
from typing import Any, Literal, TypedDict, cast

from langgraph.graph import END, START, StateGraph

from app.core.telemetry import TelemetryManager
from app.ingestion.acquisition import ArtifactAcquisitionService
from app.ingestion.extractor import ExtractionBatchSchema, ExtractorProtocol
from app.ingestion.guardrails import (
    sanitize_untrusted_text_block,
    scrub_user_pii,
    verify_extracted_candidate,
)
from app.models.artifact import DocumentChunkDocument, SourceArtifactDocument
from app.models.evidence import EvidenceRecordDocument, ExtractionRunDocument, TokenUsage
from app.models.paper import PaperDocument
from app.repositories.artifacts import ArtifactRepository
from app.repositories.evidence import EvidenceRepository
from app.repositories.papers import PaperRepository
from app.repositories.runs import ExtractionRunRepository


class IngestionState(TypedDict, total=False):
    """Typed LangGraph state flowing through the 6-stage ingestion & extraction pipeline."""

    paper_id: str
    explicit_url: str | None
    user_notes: str | None
    scrubbed_notes: str | None
    run_id: str
    langfuse_trace_id: str
    paper: PaperDocument
    artifact: SourceArtifactDocument
    chunks: list[DocumentChunkDocument]
    guarded_prompt_text: str
    extraction_batch: ExtractionBatchSchema
    verified_records: list[EvidenceRecordDocument]
    stage_timings_ms: dict[str, float]
    status: Literal["running", "completed", "failed"]
    error_detail: str


def build_ingestion_workflow(
    *,
    paper_repo: PaperRepository,
    artifact_repo: ArtifactRepository,
    evidence_repo: EvidenceRepository,
    run_repo: ExtractionRunRepository,
    acquisition: ArtifactAcquisitionService,
    extractor: ExtractorProtocol,
    telemetry: TelemetryManager,
) -> Any:
    """Compile the official LangGraph `StateGraph` for EvidenceLedger ingestion."""

    async def load_paper_and_start_run(state: IngestionState) -> IngestionState:
        t0 = time.perf_counter()
        paper = await paper_repo.get_by_id(state["paper_id"])
        if paper is None:
            raise ValueError(f"Paper not found: {state['paper_id']}")

        run = ExtractionRunDocument(
            paper_id=paper.id,
            model_id=extractor.model_id,
            prompt_version="extraction-v1",
            schema_version="evidence-v1",
        )
        await run_repo.create_run(run)

        scrubbed_notes = state.get("user_notes")
        if scrubbed_notes:
            scrubbed_notes, _ = scrub_user_pii(scrubbed_notes)

        timings = dict(state.get("stage_timings_ms") or {})
        timings["load_paper"] = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "paper": paper,
            "run_id": run.id,
            "scrubbed_notes": scrubbed_notes,
            "stage_timings_ms": timings,
            "status": "running",
        }

    async def acquire_and_parse(state: IngestionState) -> IngestionState:
        t0 = time.perf_counter()
        paper = state["paper"]
        run_id = state["run_id"]
        try:
            artifact, _created = await acquisition.acquire_for_paper(
                paper,
                explicit_url=state.get("explicit_url"),
            )
            chunks = await artifact_repo.list_chunks_for_artifact(artifact.id)
        except Exception as exc:
            await run_repo.mark_completed(run_id, status="failed", error_code=type(exc).__name__)
            raise

        timings = dict(state.get("stage_timings_ms") or {})
        timings["acquire_and_parse"] = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "artifact": artifact,
            "chunks": chunks,
            "stage_timings_ms": timings,
        }

    async def guard_and_frame_chunks(state: IngestionState) -> IngestionState:
        t0 = time.perf_counter()
        chunks = state["chunks"]
        # Prioritize tables and dense text chunks first to keep extraction context focused
        tables = [c for c in chunks if c.kind == "table"]
        texts = [c for c in chunks if c.kind != "table"]
        selected = (tables + texts)[:40]
        framed = "\n\n".join(sanitize_untrusted_text_block(c) for c in selected)

        timings = dict(state.get("stage_timings_ms") or {})
        timings["guard_chunks"] = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "guarded_prompt_text": framed,
            "stage_timings_ms": timings,
        }

    async def extract_with_gemini(state: IngestionState) -> IngestionState:
        t0 = time.perf_counter()
        run_id = state["run_id"]
        paper = state["paper"]
        with telemetry.span("extract_evidence", {"paper_id": paper.id, "run_id": run_id}) as tid:
            try:
                batch = await extractor.extract(
                    paper_title=paper.title,
                    guarded_chunks_text=state["guarded_prompt_text"],
                )
            except Exception as exc:
                await run_repo.mark_completed(
                    run_id,
                    status="failed",
                    langfuse_trace_id=tid or None,
                    error_code=type(exc).__name__,
                )
                raise

        timings = dict(state.get("stage_timings_ms") or {})
        timings["extract_llm"] = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "extraction_batch": batch,
            "langfuse_trace_id": tid,
            "stage_timings_ms": timings,
        }

    async def verify_and_persist(state: IngestionState) -> IngestionState:
        t0 = time.perf_counter()
        paper = state["paper"]
        run_id = state["run_id"]
        chunk_map = {c.id: c for c in state["chunks"]}

        verified: list[EvidenceRecordDocument] = [
            verify_extracted_candidate(
                candidate,
                paper_id=paper.id,
                run_id=run_id,
                chunk_map=chunk_map,
            )
            for candidate in state["extraction_batch"].items
        ]
        if verified:
            await evidence_repo.insert_records(verified)

        timings = dict(state.get("stage_timings_ms") or {})
        timings["verify_and_persist"] = round((time.perf_counter() - t0) * 1000, 2)
        token_usage = getattr(extractor, "last_token_usage", TokenUsage())
        await run_repo.mark_completed(
            run_id,
            status="completed",
            token_usage=token_usage,
            stage_timings_ms=timings,
            langfuse_trace_id=state.get("langfuse_trace_id") or None,
        )
        return {
            "verified_records": verified,
            "stage_timings_ms": timings,
            "status": "completed",
        }

    builder = StateGraph(cast("type[Any]", IngestionState))
    builder.add_node("load_paper", load_paper_and_start_run)
    builder.add_node("acquire_and_parse", acquire_and_parse)
    builder.add_node("guard_chunks", guard_and_frame_chunks)
    builder.add_node("extract_with_gemini", extract_with_gemini)
    builder.add_node("verify_and_persist", verify_and_persist)

    builder.add_edge(START, "load_paper")
    builder.add_edge("load_paper", "acquire_and_parse")
    builder.add_edge("acquire_and_parse", "guard_chunks")
    builder.add_edge("guard_chunks", "extract_with_gemini")
    builder.add_edge("extract_with_gemini", "verify_and_persist")
    builder.add_edge("verify_and_persist", END)

    return builder.compile()
