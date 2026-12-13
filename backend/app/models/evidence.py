from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.common import MongoDocumentModel, StrictModel, utc_now
from app.models.condition import ExecutionConditionEnvelope


class ClaimAnchor(StrictModel):
    """Stage 1: Quantitative claim text and document chunk span."""

    verbatim_quote: str = Field(min_length=1)
    chunk_id: str = Field(min_length=1)
    char_span: list[int] = Field(min_length=2, max_length=2)
    claim_category: Literal["latency", "throughput", "memory", "quality_tradeoff", "other"] = (
        "other"
    )


class ReportedMeasurement(StrictModel):
    """Stage 2: Normalized performance metric, unit, aggregation, and baseline."""

    metric_name: str = Field(min_length=1)
    numeric_value: float
    unit: str = Field(min_length=1)
    aggregation: Literal["p50", "p95", "p99", "mean", "unspecified"] = "unspecified"
    speedup_multiplier: float | None = Field(default=None, gt=0.0)
    baseline_description: str | None = None


class SourceCoordinate(StrictModel):
    """Stage 4: Exact physical page, table/section label, cell ID, and bounding box."""

    artifact_id: str = Field(min_length=1)
    chunk_id: str = Field(min_length=1)
    page_number: int = Field(ge=1)
    location_label: str = Field(min_length=1)
    cell_id: str | None = None
    bbox: list[float] | None = Field(default=None, min_length=4, max_length=4)
    raw_cell_text: str | None = None


class GroundingChecks(StrictModel):
    """Deterministic checks verifying extracted figures appear in cited source text."""

    value_found_in_source: bool = False
    quote_found_in_source: bool = False


class ReviewHistory(StrictModel):
    """Stage 5: Audit trail of disclosed vs undisclosed parameters without overclaiming."""

    status: Literal["extracted", "schema_checked", "flagged", "curator_reviewed"] = "extracted"
    disclosed_fields: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    grounding_checks: GroundingChecks = Field(default_factory=GroundingChecks)
    completeness_flags: list[str] = Field(default_factory=list)
    reviewer_notes: str | None = None
    extraction_run_id: str = Field(min_length=1)
    updated_at: datetime = Field(default_factory=utc_now)


class EvidenceRecordDocument(MongoDocumentModel):
    """Complete 5-stage evidence traceability record stored in `evidence_records`."""

    paper_id: str = Field(min_length=1)
    extraction_run_id: str = Field(min_length=1)
    claim: ClaimAnchor
    measurement: ReportedMeasurement
    conditions: ExecutionConditionEnvelope
    source_evidence: SourceCoordinate
    review_history: ReviewHistory


class TokenUsage(StrictModel):
    """Token accounting recorded per LLM extraction run."""

    input_tokens: int = Field(default=0, ge=0)
    output_tokens: int = Field(default=0, ge=0)
    total_tokens: int = Field(default=0, ge=0)


class ExtractionRunDocument(MongoDocumentModel):
    """Append-only extraction audit record stored in `extraction_runs`."""

    paper_id: str = Field(min_length=1)
    artifact_id: str | None = None
    langgraph_thread_id: str | None = None
    langfuse_trace_id: str | None = None
    model_id: str = Field(min_length=1)
    prompt_version: str = Field(min_length=1)
    schema_version: str = Field(min_length=1)
    stage_timings_ms: dict[str, float] = Field(default_factory=dict)
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
    estimated_cost_usd: float = Field(default=0.0, ge=0.0)
    status: Literal["running", "completed", "failed"] = "running"
    error_code: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    completed_at: datetime | None = None
