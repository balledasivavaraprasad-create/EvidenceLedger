from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.models.common import StrictModel, utc_now

ExecutionProfile = Literal["quick", "deep"]

ResearchIntent = Literal[
    "exact_paper_lookup",
    "concept_explanation",
    "evidence_discovery",
    "comparative_research",
    "quantitative_research",
    "methodology_analysis",
    "contradictory_evidence",
    "research_gap_discovery",
    "literature_overview",
]


class ResearchConstraints(StrictModel):
    """Domain-adaptive constraints extracted without inventing missing values."""

    publication_year_from: int | None = None
    publication_year_to: int | None = None
    population_or_setting: str = ""
    intervention_or_technology: str = ""
    comparator: str = ""
    outcomes: list[str] = Field(default_factory=list)
    evaluation_metrics: list[str] = Field(default_factory=list)
    study_design: str = ""
    requested_depth: ExecutionProfile = "quick"


class ResearchDimension(StrictModel):
    """Single evidence dimension targeted by a structured research plan."""

    name: str = Field(min_length=1, max_length=120)
    rationale: str = ""
    required: bool = True
    covered: bool = False


class ResearchPlan(StrictModel):
    """Compact structured plan; skipped/minimal for simple single-dimension questions."""

    complexity: Literal["simple", "multi_dimension"] = "simple"
    requires_multi_iteration: bool = False
    dimensions: list[ResearchDimension] = Field(default_factory=list)
    notes: str = ""


class EvidenceCoverageReport(StrictModel):
    """Deterministic + bounded semantic assessment of retrieved evidence coverage."""

    covered_concepts: list[str] = Field(default_factory=list)
    missing_dimensions: list[str] = Field(default_factory=list)
    directness_score: float = Field(default=0.0, ge=0.0, le=1.0)
    source_diversity: int = Field(default=0, ge=0)
    quantitative_evidence_count: int = Field(default=0, ge=0)
    fulltext_passage_count: int = Field(default=0, ge=0)
    abstract_only_passage_count: int = Field(default=0, ge=0)
    contradictory_signal_count: int = Field(default=0, ge=0)
    sufficient: bool = False
    gaps: list[str] = Field(default_factory=list)
    rationale: str = ""


class ToolExecutionRecord(StrictModel):
    """Compact audit record for a single typed research tool invocation."""

    tool_id: str = Field(min_length=1)
    iteration: int = Field(default=1, ge=0)
    status: Literal["success", "error", "timeout", "blocked", "skipped"] = "success"
    duration_ms: float = Field(default=0.0, ge=0.0)
    items_returned: int = Field(default=0, ge=0)
    error_code: str = ""
    timestamp: datetime = Field(default_factory=utc_now)


class ExecutionBudgets(StrictModel):
    """Hard execution limits and remaining counters for bounded harness control."""

    max_iterations: int = Field(default=1, ge=1, le=5)
    remaining_iterations: int = Field(default=1, ge=0, le=5)
    max_model_calls: int = Field(default=4, ge=1, le=20)
    remaining_model_calls: int = Field(default=4, ge=0, le=20)
    max_provider_calls: int = Field(default=4, ge=1, le=20)
    remaining_provider_calls: int = Field(default=4, ge=0, le=20)
    max_fulltext_downloads: int = Field(default=4, ge=0, le=15)
    remaining_fulltext_downloads: int = Field(default=4, ge=0, le=15)
    max_context_tokens: int = Field(default=6000, ge=500, le=64000)
    deadline_sec: float = Field(default=90.0, ge=10.0, le=300.0)

    @classmethod
    def for_profile(
        cls,
        profile: ExecutionProfile,
        *,
        deadline_sec: float = 90.0,
        max_fulltext_downloads: int = 4,
    ) -> "ExecutionBudgets":
        if profile == "deep":
            ft = max(max_fulltext_downloads, 6)
            return cls(
                max_iterations=3,
                remaining_iterations=3,
                max_model_calls=8,
                remaining_model_calls=8,
                max_provider_calls=8,
                remaining_provider_calls=8,
                max_fulltext_downloads=ft,
                remaining_fulltext_downloads=ft,
                max_context_tokens=12000,
                deadline_sec=max(deadline_sec, 120.0),
            )
        return cls(
            max_iterations=1,
            remaining_iterations=1,
            max_model_calls=4,
            remaining_model_calls=4,
            max_provider_calls=4,
            remaining_provider_calls=4,
            max_fulltext_downloads=min(max_fulltext_downloads, 2),
            remaining_fulltext_downloads=min(max_fulltext_downloads, 2),
            max_context_tokens=6000,
            deadline_sec=deadline_sec,
        )


class ModelUsageSummary(StrictModel):
    """Measured or estimated LLM token usage & cost tracking."""

    model_calls: int = 0
    prompt_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    measured: bool = False


class ClaimVerificationOutcome(StrictModel):
    """Detailed verification & bounded repair record per synthesized claim."""

    claim_index: int = Field(ge=0)
    claim_text: str = ""
    status: Literal["supported", "repaired", "qualified", "removed"] = "supported"
    numeric_match: bool = True
    condition_match: bool = True
    cited_passage_ids: list[str] = Field(default_factory=list)
    notes: str = ""


class ResearchExecutionState(StrictModel):
    """Typed, versioned execution state persisted by reference in MongoDB checkpoints."""

    checkpoint_version: int = Field(default=1, ge=1)
    run_id: str = Field(min_length=1)
    owner_user_id: str = Field(min_length=1)
    original_question: str = Field(min_length=1)
    sanitized_question: str = ""
    domain: Literal["biomedical", "ai_cs", "interdisciplinary"] = "interdisciplinary"
    intent: ResearchIntent = "evidence_discovery"
    constraints: ResearchConstraints = Field(default_factory=ResearchConstraints)
    plan: ResearchPlan = Field(default_factory=ResearchPlan)
    search_queries: list[str] = Field(default_factory=list)
    executed_queries: list[str] = Field(default_factory=list)
    execution_profile: ExecutionProfile = "quick"
    # Reference-only identifiers (never duplicate full paper/chunk payloads in state)
    candidate_paper_ids: list[str] = Field(default_factory=list)
    selected_passage_ids: list[str] = Field(default_factory=list)
    evidence_record_ids: list[str] = Field(default_factory=list)
    coverage: EvidenceCoverageReport = Field(default_factory=EvidenceCoverageReport)
    contradictory_findings: list[str] = Field(default_factory=list)
    knowledge_gaps: list[str] = Field(default_factory=list)
    current_iteration: int = Field(default=0, ge=0)
    tool_records: list[ToolExecutionRecord] = Field(default_factory=list)
    security_decisions: list[dict[str, Any]] = Field(default_factory=list)
    budgets: ExecutionBudgets = Field(default_factory=ExecutionBudgets)
    model_usage: ModelUsageSummary = Field(default_factory=ModelUsageSummary)
    current_stage: str = "queued"
    cancellation_requested: bool = False
    loop_termination_reason: str = ""
    verification_outcomes: list[ClaimVerificationOutcome] = Field(default_factory=list)
    repair_attempts: int = Field(default=0, ge=0)
    final_result_status: str = ""
    # Durable worker lease metadata
    worker_id: str | None = None
    lease_expires_at: datetime | None = None
    heartbeat_at: datetime | None = None
    attempt_count: int = Field(default=0, ge=0)
    updated_at: datetime = Field(default_factory=utc_now)
