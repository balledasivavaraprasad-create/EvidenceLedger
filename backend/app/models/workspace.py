from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.models.common import MongoDocumentModel, StrictModel, utc_now

PicoSource = Literal["user", "ai_extracted", "uncertain"]
ExecutionProfile = Literal["quick", "deep"]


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
        "understanding_query",
        "extracting_pico",
        "searching_sources",
        "searching_literature",
        "ranking_papers",
        "resolving_access",
        "retrieving_documents",
        "processing_papers",
        "processing_documents",
        "retrieving_evidence",
        "comparing_studies",
        "generating_synthesis",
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
    doi: str | None = None
    pmid: str | None = None
    pmcid: str | None = None
    source_url: str | None = None
    evidence_record_id: str | None = None
    chunk_id: str | None = None
    supporting_passage: str = ""
    location_label: str = ""
    section: str = ""
    page_number: int | None = None
    evidence_type: Literal["full_text", "abstract"] = "abstract"
    verified: bool = True
    verification_status: Literal["extracted", "schema_checked", "flagged", "curator_reviewed"] = (
        "extracted"
    )


class ResearchRunMetrics(StrictModel):
    """Real execution counters collected during the unified research run."""

    papers_discovered: int = 0
    duplicates_removed: int = 0
    papers_shortlisted: int = 0
    access_resolved: int = 0
    fulltext_retrieved: int = 0
    abstract_only_count: int = 0
    restricted_count: int = 0
    chunks_indexed: int = 0
    passages_retrieved: int = 0
    claims_verified: int = 0
    claims_repaired: int = 0
    claims_removed: int = 0
    iterations_executed: int = 1
    model_calls: int = 0
    duration_ms: float = 0.0
    prompt_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    tokens_measured: bool = False


class ResearchSynthesisSummary(StrictModel):
    """Grounded empirical synthesis strictly sourced from persisted ledger records."""

    research_summary: str = ""
    key_findings: list[str] = Field(default_factory=list)
    evidence_comparison: list[str] = Field(default_factory=list)
    quantitative_results: list[str] = Field(default_factory=list)
    methodology: list[str] = Field(default_factory=list)
    supporting_findings: list[str] = Field(default_factory=list)
    contradictory_findings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    research_gaps: list[str] = Field(default_factory=list)
    citations: list[ResearchCitation] = Field(default_factory=list)
    insufficient_evidence: bool = False
    ai_synthesis_available: bool = True
    missing_credentials: list[str] = Field(default_factory=list)
    provider_failures: list[str] = Field(default_factory=list)
    metrics: ResearchRunMetrics = Field(default_factory=ResearchRunMetrics)
    summary_note: str = ""


ResearchRunStatus = Literal[
    "queued",
    "waiting",
    "understanding_query",
    "searching_literature",
    "ranking_papers",
    "resolving_access",
    "retrieving_documents",
    "processing_documents",
    "retrieving_evidence",
    "generating_synthesis",
    "verifying_citations",
    "running",
    "completed",
    "insufficient_evidence",
    "partially_completed",
    "failed",
    "cancelled",
]


class ResearchRunDocument(MongoDocumentModel):
    """Tracked multi-stage research investigation stored in MongoDB `research_runs`."""

    owner_user_id: str = Field(min_length=1)
    project_id: str | None = None
    question: str = Field(min_length=3, max_length=1000)
    domain: Literal["biomedical", "ai_cs", "interdisciplinary"] = "interdisciplinary"
    execution_profile: ExecutionProfile = "quick"
    search_queries: list[str] = Field(default_factory=list)
    pico: PicoBreakdown = Field(default_factory=PicoBreakdown)
    status: ResearchRunStatus = "queued"
    stages: list[ResearchRunStageEvent] = Field(default_factory=list)
    paper_ids: list[str] = Field(default_factory=list)
    evidence_record_ids: list[str] = Field(default_factory=list)
    current_iteration: int = 0
    loop_termination_reason: str = ""
    knowledge_gaps: list[str] = Field(default_factory=list)
    execution_state: dict[str, Any] | None = None
    worker_id: str | None = None
    lease_expires_at: datetime | None = None
    heartbeat_at: datetime | None = None
    attempt_count: int = 0
    synthesis: ResearchSynthesisSummary | None = None
    error_message: str | None = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    completed_at: datetime | None = None


class ResearchRunSummary(MongoDocumentModel):
    """Lightweight owner-scoped list row; full evidence remains on the detail endpoint."""

    owner_user_id: str
    project_id: str | None = None
    question: str
    domain: Literal["biomedical", "ai_cs", "interdisciplinary"] = "interdisciplinary"
    execution_profile: ExecutionProfile = "quick"
    status: ResearchRunStatus
    paper_ids: list[str] = Field(default_factory=list)
    evidence_record_ids: list[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None


class ResearchRunProgress(MongoDocumentModel):
    """Only the persisted state needed to emit live progress events."""

    status: ResearchRunStatus
    stages: list[ResearchRunStageEvent] = Field(default_factory=list)
