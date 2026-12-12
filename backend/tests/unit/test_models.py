import pytest
from pydantic import ValidationError

from app.models.artifact import DocumentChunkDocument, SourceArtifactDocument, TableData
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


def test_paper_identifiers_normalize_doi_and_arxiv() -> None:
    ids = PaperIdentifiers(
        doi="  https://doi.org/10.48550/arXiv.2302.01318  ",
        arxiv_id="arXiv:2302.01318v2",
        openalex_id="https://openalex.org/W4320000001",
    )
    assert ids.doi == "10.48550/arxiv.2302.01318"
    assert ids.arxiv_id == "2302.01318v2"
    assert ids.openalex_id == "W4320000001"


def test_strict_models_reject_extra_fields() -> None:
    with pytest.raises(ValidationError):
        ExecutionConditionEnvelope.model_validate(
            {"model_name": "Llama-3-70B", "unknown_extra": "bad"}
        )


def test_five_stage_evidence_record_roundtrip() -> None:
    paper = PaperDocument(
        canonical_key="arxiv:2302.01318v1",
        identifiers=PaperIdentifiers(arxiv_id="2302.01318v1"),
        title="Speculative Inference Evaluation",
        year=2024,
    )
    artifact = SourceArtifactDocument(
        paper_id=paper.id,
        artifact_type="pdf",
        source_url="https://arxiv.org/pdf/2302.01318.pdf",
        sha256="a" * 64,
        byte_size=102400,
        page_count=12,
    )
    chunk = DocumentChunkDocument(
        paper_id=paper.id,
        artifact_id=artifact.id,
        chunk_index=3,
        kind="table",
        section_path=["4 Experiments", "4.2 Latency"],
        page_number=6,
        bbox=[72.0, 140.0, 520.0, 310.0],
        table_data=TableData(
            table_label="Table 2",
            headers=["System", "Precision", "TPOT p50"],
            rows=[["SpecDec 70B/8B", "BF16", "18.4 ms/tok"]],
            cell_coords={"row-1-col-3": [400.0, 180.0, 490.0, 198.0]},
        ),
        text="SpecDec 70B/8B | BF16 | 18.4 ms/tok",
        char_offset_start=0,
        char_offset_end=35,
    )
    run = ExtractionRunDocument(
        paper_id=paper.id,
        artifact_id=artifact.id,
        model_id="gemini-2.5-flash",
        prompt_version="extraction-v1",
        schema_version="evidence-v1",
    )
    record = EvidenceRecordDocument(
        paper_id=paper.id,
        extraction_run_id=run.id,
        claim=ClaimAnchor(
            verbatim_quote="18.4 ms/tok median decode latency",
            chunk_id=chunk.id,
            char_span=[21, 35],
            claim_category="latency",
        ),
        measurement=ReportedMeasurement(
            metric_name="TPOT_p50",
            numeric_value=18.4,
            unit="ms/tok",
            aggregation="p50",
            speedup_multiplier=2.4,
            baseline_description="autoregressive FP16",
        ),
        conditions=ExecutionConditionEnvelope(
            model_name="Llama-3-70B",
            model_params_b=70.0,
            draft_model="8B",
            precision="BF16",
            hardware_sku="H100 SXM",
            gpu_count=8,
            isl=1024,
            osl=256,
            batch_size=16,
            batch_policy="continuous",
        ),
        source_evidence=SourceCoordinate(
            artifact_id=artifact.id,
            chunk_id=chunk.id,
            page_number=6,
            location_label="Table 2 · Section 4.2 · Row 1, Col 3",
            cell_id="row-1-col-3",
            bbox=[400.0, 180.0, 490.0, 198.0],
            raw_cell_text="18.4 ms/tok",
        ),
        review_history=ReviewHistory(
            status="flagged",
            disclosed_fields=[
                "model_name",
                "precision",
                "hardware_sku",
                "isl",
                "osl",
                "batch_size",
            ],
            missing_fields=["warmup_iters", "kv_cache_precision"],
            grounding_checks=GroundingChecks(
                value_found_in_source=True,
                quote_found_in_source=True,
            ),
            completeness_flags=["warmup_iters_undisclosed", "kv_cache_precision_undisclosed"],
            extraction_run_id=run.id,
        ),
    )

    payload = record.to_mongo()
    restored = EvidenceRecordDocument.from_mongo(payload)
    assert payload["_id"] == record.id
    assert restored.measurement.numeric_value == 18.4
    assert restored.review_history.completeness_flags == [
        "warmup_iters_undisclosed",
        "kv_cache_precision_undisclosed",
    ]
