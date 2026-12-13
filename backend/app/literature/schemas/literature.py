from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.literature.models.records import (
    LiteratureIngestionJobDocument,
    OALocationRecord,
    PaperAccessRightsDocument,
    PaperSourceDocument,
    ProviderFailureRecord,
)
from app.models.common import StrictModel
from app.models.paper import (
    AuthorInfo,
    OpenAccessInfo,
    PaperDocument,
    PaperIdentifiers,
    RetractionStatus,
)


class SearchFilters(StrictModel):
    """Structured filters applied across unified literature providers."""

    year_from: int | None = Field(default=None, ge=1900, le=2100)
    year_to: int | None = Field(default=None, ge=1900, le=2100)
    study_type: str | None = Field(default=None, max_length=64)
    sources: list[str] = Field(default_factory=list)
    open_access_only: bool = False
    pico_terms: list[str] = Field(default_factory=list)


class CitationStat(StrictModel):
    """Source-attributed citation/reference statistic (never conflated across providers)."""

    provider: str
    citation_count: int | None = None
    reference_count: int | None = None


class NormalizedProviderPaper(StrictModel):
    """Provider-agnostic intermediate representation returned by a single source adapter."""

    provider: str
    external_id: str
    identifiers: PaperIdentifiers
    title: str = Field(min_length=1)
    abstract: str | None = None
    authors: list[AuthorInfo] = Field(default_factory=list)
    publication_year: int | None = Field(default=None, ge=1900, le=2100)
    publication_date: str | None = None
    journal: str | None = None
    publisher: str | None = None
    publication_type: Literal["journal", "conference", "preprint", "other"] = "other"
    study_type: str | None = None
    mesh_terms: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    canonical_url: str | None = None
    source_urls: list[str] = Field(default_factory=list)
    retraction: RetractionStatus = Field(default_factory=RetractionStatus)
    oa_status: OpenAccessInfo = Field(default_factory=OpenAccessInfo)
    oa_locations: list[OALocationRecord] = Field(default_factory=list)
    citation_count: int | None = None
    reference_count: int | None = None
    is_oa_subset: bool = False
    raw_metadata: dict[str, Any] = Field(default_factory=dict)


class LiteratureSearchRequest(StrictModel):
    """Unified multi-provider search payload (`POST /api/v1/literature/search`)."""

    query: str = Field(min_length=2, max_length=500)
    pico: dict[str, Any] | None = None
    year_from: int | None = Field(default=None, ge=1900, le=2100)
    year_to: int | None = Field(default=None, ge=1900, le=2100)
    study_type: str | None = Field(default=None, max_length=64)
    sources: list[str] = Field(default_factory=list)
    open_access_only: bool = False
    limit: int = Field(default=20, ge=1, le=50)
    bypass_cache: bool = False


class UnifiedRankedPaper(StrictModel):
    """Unified search result entry with deterministic relevance breakdown & access status."""

    paper: PaperDocument
    access_rights: PaperAccessRightsDocument
    relevance_score: float
    ranking_reasons: list[str] = Field(default_factory=list)
    citations_by_provider: list[CitationStat] = Field(default_factory=list)


class LiteratureSearchResponse(StrictModel):
    """Unified search response preserving partial failures and cache provenance."""

    search_id: str
    query: str
    domain: Literal["biomedical", "interdisciplinary"]
    cache_hit: bool = False
    partial_failure: bool = False
    providers_queried: list[str] = Field(default_factory=list)
    providers_succeeded: list[str] = Field(default_factory=list)
    provider_failures: list[ProviderFailureRecord] = Field(default_factory=list)
    total_results: int
    items: list[UnifiedRankedPaper] = Field(default_factory=list)


class PaperAccessResponse(StrictModel):
    """Access-rights & OA location readout (`GET /api/v1/literature/papers/{paper_id}/access`)."""

    paper_id: str
    doi: str | None = None
    pmcid: str | None = None
    access_rights: PaperAccessRightsDocument


class PaperDetailBundle(StrictModel):
    """Detailed paper bundle including multi-provider source attribution & access status."""

    paper: PaperDocument
    sources: list[PaperSourceDocument] = Field(default_factory=list)
    access_rights: PaperAccessRightsDocument | None = None
    citations_by_provider: list[CitationStat] = Field(default_factory=list)
    fulltext_chunks_count: int = 0


class RetrieveFulltextRequest(StrictModel):
    """Options for permitted full-text retrieval & RAG ingestion."""

    run_rag_extraction: bool = False
    preferred_provider: str | None = Field(default=None, max_length=64)


class ProviderStatusItem(StrictModel):
    """Operational metadata and capabilities for one configured literature provider."""

    provider_id: str
    name: str
    base_url: str
    enabled: bool
    authenticated: bool
    auth_method: str
    capabilities: list[str]
    attribution: str
    status: Literal["healthy", "degraded", "unhealthy", "disabled", "circuit_open"]
    consecutive_failures: int = 0
    last_latency_ms: float | None = None
    last_error_type: str | None = None


class LiteratureSearchHistoryItem(StrictModel):
    """Summary entry for search history (`GET /api/v1/literature/history`)."""

    search_id: str = Field(alias="_id")
    query: str
    domain: Literal["biomedical", "interdisciplinary"]
    providers_succeeded: list[str] = Field(default_factory=list)
    provider_failures: list[ProviderFailureRecord] = Field(default_factory=list)
    result_count: int
    created_at: datetime


class RetrieveJobCreatedResponse(StrictModel):
    """Accepted background retrieval job handle."""

    job: LiteratureIngestionJobDocument
