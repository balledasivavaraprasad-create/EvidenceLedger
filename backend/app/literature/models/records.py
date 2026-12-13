from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.models.common import MongoDocumentModel, StrictModel, utc_now

TriStatePermission = Literal["allowed", "denied", "unknown"]

AccessStatus = Literal[
    "open_access",
    "repository_copy_available",
    "licensed_access",
    "abstract_only",
    "restricted",
    "unavailable",
    "unknown",
]


class OALocationRecord(StrictModel):
    """Single resolved open-access location with provenance."""

    url: str
    pdf_url: str | None = None
    xml_url: str | None = None
    host_type: Literal["publisher", "repository", "unknown"] = "unknown"
    version: str | None = None
    license: str | None = None
    source_provider: str


class PaperSourceDocument(MongoDocumentModel):
    """Per-provider source attribution & field-level provenance stored in `paper_sources`."""

    paper_id: str = Field(min_length=1)
    provider: str = Field(min_length=1)
    external_id: str = Field(min_length=1)
    title: str
    doi: str | None = None
    pmid: str | None = None
    pmcid: str | None = None
    openalex_id: str | None = None
    semantic_scholar_id: str | None = None
    citation_count: int | None = Field(default=None, ge=0)
    reference_count: int | None = Field(default=None, ge=0)
    is_oa_reported: bool | None = None
    license_reported: str | None = None
    provider_url: str | None = None
    supplied_fields: dict[str, Any] = Field(default_factory=dict)
    retrieved_at: datetime = Field(default_factory=utc_now)


class PaperAccessRightsDocument(MongoDocumentModel):
    """Explicit access-rights and licensing determination stored in `paper_access_rights`."""

    paper_id: str = Field(min_length=1)
    access_status: AccessStatus = "unknown"
    license_name: str | None = None
    license_url: str | None = None
    license_source: str | None = None
    oa_evidence: list[str] = Field(default_factory=list)
    oa_locations: list[OALocationRecord] = Field(default_factory=list)
    fulltext_url: str | None = None
    fulltext_format: Literal["jats_xml", "bioc_xml", "pdf", "html", "none"] = "none"
    article_version: str | None = None
    retrieval_method: str | None = None
    usage_terms: str | None = None
    tdm_permitted: TriStatePermission = "unknown"
    storage_permitted: TriStatePermission = "unknown"
    ai_processing_permitted: TriStatePermission = "unknown"
    checked_at: datetime = Field(default_factory=utc_now)


class PaperFulltextDocument(MongoDocumentModel):
    """Permitted full-text extraction summary stored in `paper_fulltexts`."""

    paper_id: str = Field(min_length=1)
    artifact_id: str | None = None
    provider: str
    content_format: Literal["jats_xml", "bioc_xml", "pdf", "html"]
    sha256: str = Field(min_length=64, max_length=64)
    byte_size: int = Field(ge=1)
    section_count: int = Field(default=0, ge=0)
    chunk_count: int = Field(default=0, ge=0)
    license_name: str | None = None
    ai_processing_permitted: TriStatePermission = "unknown"
    retrieved_at: datetime = Field(default_factory=utc_now)


class ProviderFailureRecord(StrictModel):
    """Structured failure summary preserved for partial search transparency."""

    provider: str
    error_type: str
    message: str


class ResearchSearchDocument(MongoDocumentModel):
    """Cached unified literature search record stored in `research_searches` (TTL)."""

    cache_key: str = Field(min_length=1)
    owner_user_id: str | None = None
    query: str = Field(min_length=1)
    domain: Literal["biomedical", "interdisciplinary"] = "interdisciplinary"
    providers_queried: list[str] = Field(default_factory=list)
    providers_succeeded: list[str] = Field(default_factory=list)
    provider_failures: list[ProviderFailureRecord] = Field(default_factory=list)
    paper_ids: list[str] = Field(default_factory=list)
    total_candidates: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime


class LiteratureIngestionJobDocument(MongoDocumentModel):
    """Durable, idempotent literature full-text ingestion job (`literature_ingestion_jobs`)."""

    idempotency_key: str = Field(min_length=1)
    owner_user_id: str = Field(min_length=1)
    paper_id: str = Field(min_length=1)
    source_provider: str | None = None
    processing_stage: str = "queued"
    status: Literal[
        "queued",
        "running",
        "completed",
        "partially_completed",
        "failed",
        "cancelled",
    ] = "queued"
    retry_count: int = Field(default=0, ge=0)
    failure_classification: str | None = None
    error_message: str | None = None
    artifact_id: str | None = None
    extraction_run_id: str | None = None
    chunks_created: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ProviderHealthDocument(MongoDocumentModel):
    """Persisted provider health & circuit-breaker telemetry (`provider_health`)."""

    provider: str = Field(min_length=1)
    enabled: bool = True
    status: Literal["healthy", "degraded", "unhealthy", "disabled", "circuit_open"] = "healthy"
    consecutive_failures: int = Field(default=0, ge=0)
    last_latency_ms: float | None = None
    last_error_type: str | None = None
    last_checked_at: datetime = Field(default_factory=utc_now)
