from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.common import MongoDocumentModel, StrictModel, utc_now

PicoSource = Literal["user", "ai_extracted", "uncertain"]


class PicoField(StrictModel):
    """Single structured research decomposition field with source attribution."""

    value: str = ""
    source: PicoSource = "uncertain"


class PicoBreakdown(StrictModel):
    """Structured PICO decomposition adapted transparently for ML research queries."""

    population: PicoField = Field(default_factory=PicoField)
    intervention: PicoField = Field(default_factory=PicoField)
    comparison: PicoField = Field(default_factory=PicoField)
    outcome: PicoField = Field(default_factory=PicoField)


class ResearchProjectDocument(MongoDocumentModel):
    """Saved research workspace stored in MongoDB `projects`."""

    owner_user_id: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)
    research_question: str = Field(default="", max_length=1000)
    pico: PicoBreakdown = Field(default_factory=PicoBreakdown)
    paper_ids: list[str] = Field(default_factory=list)
    evidence_record_ids: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ResearchRunStageEvent(StrictModel):
    """Discrete workflow execution milestone streamed via SSE and persisted in MongoDB."""

    seq: int = Field(ge=1)
    step_key: Literal[
        "parsing_question",
        "extracting_pico",
        "searching_sources",
        "processing_papers",
        "retrieving_evidence",
        "comparing_studies",
        "verifying_citations",
        "preparing_synthesis",
    ]
    label: str = Field(min_length=1)
    status: Literal["waiting", "running", "completed", "failed", "cancelled"]
    detail: str = ""
    timestamp: datetime = Field(default_factory=utc_now)


class ResearchCitation(StrictModel):
    """Citation anchor linking synthesis text to real persisted papers/evidence records."""

    paper_id: str
    paper_title: str
    evidence_record_id: str | None = None
    location_label: str = ""
    verification_status: Literal["extracted", "schema_checked", "flagged", "curator_reviewed"] = (
        "extracted"
    )


class ResearchSynthesisSummary(StrictModel):
    """Grounded empirical synthesis strictly sourced from persisted ledger records."""

    supporting_findings: list[str] = Field(default_factory=list)
    contradictory_findings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    citations: list[ResearchCitation] = Field(default_factory=list)
    insufficient_evidence: bool = False
    summary_note: str = ""


class ResearchRunDocument(MongoDocumentModel):
    """Tracked multi-stage research investigation stored in MongoDB `research_runs`."""

    owner_user_id: str = Field(min_length=1)
    project_id: str | None = None
    question: str = Field(min_length=3, max_length=1000)
    pico: PicoBreakdown = Field(default_factory=PicoBreakdown)
    status: Literal[
        "waiting",
        "running",
        "completed",
        "failed",
        "cancelled",
        "partially_completed",
    ] = "running"
    stages: list[ResearchRunStageEvent] = Field(default_factory=list)
    paper_ids: list[str] = Field(default_factory=list)
    evidence_record_ids: list[str] = Field(default_factory=list)
    synthesis: ResearchSynthesisSummary | None = None
    error_message: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    completed_at: datetime | None = None
