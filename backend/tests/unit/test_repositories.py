from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.models.artifact import DocumentChunkDocument, SourceArtifactDocument
from app.models.condition import ExecutionConditionEnvelope
from app.models.evidence import (
    ClaimAnchor,
    EvidenceRecordDocument,
    ExtractionRunDocument,
    GroundingChecks,
    ReportedMeasurement,
    ReviewHistory,
    SourceCoordinate,
)
from app.models.paper import PaperDocument, PaperIdentifiers
from app.repositories.artifacts import ArtifactRepository
from app.repositories.evidence import EvidenceRepository
from app.repositories.indexes import ensure_indexes
from app.repositories.papers import PaperRepository
from app.repositories.runs import ExtractionRunRepository


@pytest.mark.asyncio
async def test_ensure_indexes_creates_indexes_on_all_five_collections() -> None:
    collections: dict[str, MagicMock] = {}

    def get_collection(name: str) -> MagicMock:
        if name not in collections:
            col = MagicMock()
            col.create_indexes = AsyncMock(return_value=[])
            collections[name] = col
        return collections[name]

    db = MagicMock()
    db.__getitem__.side_effect = get_collection

    await ensure_indexes(db)

    assert set(collections.keys()) == {
        "papers",
        "source_artifacts",
        "document_chunks",
        "evidence_records",
        "extraction_runs",
        "users",
        "auth_sessions",
        "auth_action_tokens",
        "watchlists",
        "watchlist_events",
        "projects",
        "research_runs",
        "research_checkpoints",
        "paper_sources",
        "paper_access_rights",
        "paper_fulltexts",
        "research_searches",
        "literature_ingestion_jobs",
        "provider_health",
        "memories",
        "memory_settings",
    }
    for col in collections.values():
        col.create_indexes.assert_awaited_once()


@pytest.mark.asyncio
async def test_paper_repository_upsert_and_lookup() -> None:
    col = MagicMock()
    paper = PaperDocument(
        canonical_key="doi:10.48550/arxiv.2401.00001",
        identifiers=PaperIdentifiers(doi="10.48550/arXiv.2401.00001"),
        title="Sample Paper",
    )
    stored = paper.to_mongo()
    col.find_one_and_update = AsyncMock(return_value=stored)
    col.find_one = AsyncMock(return_value=stored)

    db = MagicMock()
    db.__getitem__.return_value = col
    repo = PaperRepository(db)

    saved = await repo.upsert_paper(paper)
    fetched = await repo.get_by_id(paper.id)

    assert saved.id == paper.id
    assert fetched is not None
    assert fetched.identifiers.doi == "10.48550/arxiv.2401.00001"
    col.find_one_and_update.assert_awaited_once()


@pytest.mark.asyncio
async def test_artifact_and_evidence_repositories_roundtrip() -> None:
    stored_docs: dict[str, list[dict[str, Any]]] = {
        "source_artifacts": [],
        "document_chunks": [],
        "evidence_records": [],
        "extraction_runs": [],
    }

    def make_col(name: str) -> MagicMock:
        col = MagicMock()
        if name == "source_artifacts":

            async def find_one_art(query: dict[str, Any]) -> dict[str, Any] | None:
                for doc in stored_docs[name]:
                    if doc["paper_id"] == query.get("paper_id") and (
                        doc["sha256"] == query.get("sha256")
                    ):
                        return doc
                return None

            col.find_one = AsyncMock(side_effect=find_one_art)
            col.insert_one = AsyncMock(side_effect=lambda doc: stored_docs[name].append(doc))
        elif name == "document_chunks":
            col.insert_many = AsyncMock(side_effect=lambda docs: stored_docs[name].extend(docs))
            cursor = MagicMock()
            cursor.sort.return_value = cursor
            cursor.to_list = AsyncMock(side_effect=lambda length=None: stored_docs[name])
            col.find.return_value = cursor
        elif name == "evidence_records":
            col.insert_many = AsyncMock(side_effect=lambda docs: stored_docs[name].extend(docs))
            cursor = MagicMock()
            cursor.sort.return_value = cursor
            cursor.to_list = AsyncMock(side_effect=lambda length=None: stored_docs[name])
            col.find.return_value = cursor
            col.find_one = AsyncMock(
                side_effect=lambda query: next(
                    (d for d in stored_docs[name] if d["_id"] == query.get("_id")), None
                )
            )
        elif name == "extraction_runs":
            col.insert_one = AsyncMock(side_effect=lambda doc: stored_docs[name].append(doc))
            col.update_one = AsyncMock()
        return col

    cols = {k: make_col(k) for k in stored_docs}
    db = MagicMock()
    db.__getitem__.side_effect = lambda k: cols[k]

    art_repo = ArtifactRepository(db)
    ev_repo = EvidenceRepository(db)
    run_repo = ExtractionRunRepository(db)

    art = SourceArtifactDocument(
        paper_id="paper-1",
        artifact_type="pdf",
        source_url="https://arxiv.org/pdf/2401.00001.pdf",
        sha256="b" * 64,
        byte_size=2048,
        page_count=4,
    )
    saved_art, created = await art_repo.insert_if_new(art)
    _, created_again = await art_repo.insert_if_new(art)
    assert created is True
    assert created_again is False
    assert saved_art.id == art.id

    chunk = DocumentChunkDocument(
        paper_id="paper-1",
        artifact_id=art.id,
        chunk_index=0,
        kind="section_text",
        page_number=1,
        text="TPOT p50 was 12.5 ms/tok.",
        char_offset_start=0,
        char_offset_end=25,
    )
    await art_repo.insert_chunks([chunk])
    chunks = await art_repo.list_chunks_for_artifact(art.id)
    assert len(chunks) == 1

    run = ExtractionRunDocument(
        paper_id="paper-1",
        artifact_id=art.id,
        model_id="gemini-2.5-flash",
        prompt_version="v1",
        schema_version="v1",
    )
    await run_repo.create_run(run)
    await run_repo.mark_completed(run.id, status="completed")

    rec = EvidenceRecordDocument(
        paper_id="paper-1",
        extraction_run_id=run.id,
        claim=ClaimAnchor(verbatim_quote="12.5 ms/tok", chunk_id=chunk.id, char_span=[13, 24]),
        measurement=ReportedMeasurement(metric_name="TPOT_p50", numeric_value=12.5, unit="ms/tok"),
        conditions=ExecutionConditionEnvelope(model_name="Model-8B", precision="FP8"),
        source_evidence=SourceCoordinate(
            artifact_id=art.id,
            chunk_id=chunk.id,
            page_number=1,
            location_label="Page 1 · Section text",
        ),
        review_history=ReviewHistory(
            status="schema_checked",
            grounding_checks=GroundingChecks(
                value_found_in_source=True,
                quote_found_in_source=True,
            ),
            extraction_run_id=run.id,
        ),
    )
    await ev_repo.insert_records([rec])
    results = await ev_repo.list_for_paper("paper-1", precision="FP8")
    assert len(results) == 1
    fetched = await ev_repo.get_by_id(rec.id)
    assert fetched is not None
    assert fetched.id == rec.id
