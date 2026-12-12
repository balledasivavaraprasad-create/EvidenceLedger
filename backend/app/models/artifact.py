from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.common import MongoDocumentModel, StrictModel, utc_now


class MatchVerification(StrictModel):
    """Result of verifying downloaded full text matches the expected paper."""

    verified_by_doi: bool = False
    verified_by_title: bool = False
    method: Literal["doi_exact", "title_fuzzy", "xml_metadata", "unverified"] = "unverified"
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class SourceArtifactDocument(MongoDocumentModel):
    """Immutable acquired source document record stored in `source_artifacts`."""

    paper_id: str = Field(min_length=1)
    artifact_type: Literal["pdf", "jats_xml", "html"]
    source_url: str = Field(min_length=1)
    storage_uri: str | None = None
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    byte_size: int = Field(ge=1)
    page_count: int = Field(default=0, ge=0)
    match_verification: MatchVerification = Field(default_factory=MatchVerification)
    extraction_status: Literal["acquired", "parsed", "failed"] = "acquired"
    acquired_at: datetime = Field(default_factory=utc_now)


class TableData(StrictModel):
    """Structured table extraction with optional cell-level PDF bounding coordinates."""

    table_label: str | None = None
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)
    cell_coords: dict[str, list[float]] = Field(default_factory=dict)


class DocumentChunkDocument(MongoDocumentModel):
    """Coordinate-anchored document chunk stored in `document_chunks`."""

    paper_id: str = Field(min_length=1)
    artifact_id: str = Field(min_length=1)
    chunk_index: int = Field(ge=0)
    kind: Literal["section_text", "table", "caption", "footnote", "abstract"]
    section_path: list[str] = Field(default_factory=list)
    page_number: int = Field(ge=1)
    bbox: list[float] | None = Field(default=None, min_length=4, max_length=4)
    table_data: TableData | None = None
    text: str = Field(min_length=1)
    char_offset_start: int = Field(ge=0)
    char_offset_end: int = Field(ge=0)
