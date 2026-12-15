import re
from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.models.common import MongoDocumentModel, StrictModel, utc_now

_DOI_PREFIX_RE = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.IGNORECASE)
_ARXIV_PREFIX_RE = re.compile(r"^(?:https?://arxiv\.org/(?:abs|pdf)/|arxiv:\s*)", re.IGNORECASE)
_OPENALEX_PREFIX_RE = re.compile(r"^https?://openalex\.org/", re.IGNORECASE)


def normalize_doi(raw: str | None) -> str | None:
    """Normalize DOI strings to lowercase canonical form without URL prefixes."""
    if raw is None:
        return None
    cleaned = _DOI_PREFIX_RE.sub("", raw.strip()).strip().lower()
    return cleaned or None


def normalize_arxiv_id(raw: str | None) -> str | None:
    """Normalize arXiv identifiers, removing URL prefixes and `.pdf` suffix."""
    if raw is None:
        return None
    cleaned = _ARXIV_PREFIX_RE.sub("", raw.strip()).strip()
    if cleaned.lower().endswith(".pdf"):
        cleaned = cleaned[:-4]
    return cleaned or None


class AuthorInfo(StrictModel):
    """Bibliographic author metadata."""

    name: str = Field(min_length=1)
    orcid: str | None = None
    affiliation: str | None = None


class PaperIdentifiers(StrictModel):
    """Canonical external scholarly identifiers for a paper."""

    doi: str | None = None
    arxiv_id: str | None = None
    pmid: str | None = None
    pmcid: str | None = None
    openalex_id: str | None = None
    semantic_scholar_id: str | None = None

    @field_validator("doi")
    @classmethod
    def _clean_doi(cls, value: str | None) -> str | None:
        return normalize_doi(value)

    @field_validator("arxiv_id")
    @classmethod
    def _clean_arxiv(cls, value: str | None) -> str | None:
        return normalize_arxiv_id(value)

    @field_validator("openalex_id")
    @classmethod
    def _clean_openalex(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = _OPENALEX_PREFIX_RE.sub("", value.strip()).strip().upper()
        return cleaned or None

    @field_validator("pmid", "pmcid", "semantic_scholar_id")
    @classmethod
    def _clean_optional_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class RetractionStatus(StrictModel):
    """Retraction and correction tracking state."""

    is_retracted: bool = False
    notice_source: str | None = None
    checked_at: datetime | None = None


class OpenAccessInfo(StrictModel):
    """Open-access availability metadata."""

    is_oa: bool = False
    oa_url: str | None = None
    license: str | None = None


class PaperDocument(MongoDocumentModel):
    """Canonical paper registry record stored in `papers`."""

    canonical_key: str = Field(min_length=3)
    identifiers: PaperIdentifiers
    title: str = Field(min_length=1)
    abstract: str | None = None
    authors: list[AuthorInfo] = Field(default_factory=list)
    year: int | None = Field(default=None, ge=1900, le=2100)
    publication_date: str | None = None
    venue: str | None = None
    publisher: str | None = None
    publication_type: Literal["journal", "conference", "preprint", "other"] = "other"
    study_type: str | None = None
    mesh_terms: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    canonical_url: str | None = None
    source_urls: list[str] = Field(default_factory=list)
    retraction: RetractionStatus = Field(default_factory=RetractionStatus)
    oa_status: OpenAccessInfo = Field(default_factory=OpenAccessInfo)
    full_text_status: Literal[
        "not_checked",
        "available_xml",
        "available_pdf",
        "retrieved",
        "abstract_only",
        "restricted",
        "unavailable",
    ] = "not_checked"
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
