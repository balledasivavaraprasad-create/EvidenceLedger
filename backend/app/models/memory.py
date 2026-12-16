from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.common import MongoDocumentModel, StrictModel, new_record_id, utc_now

MemoryCategory = Literal["personal_preferences", "research_history", "saved_notes"]
MemoryConsentSource = Literal["explicit_ui", "explicit_api", "explicit_prompt_command"]
MemoryStatus = Literal["active", "superseded", "deleted"]


class MemoryRecordDocument(MongoDocumentModel):
    """Authoritative MongoDB record for user-governed personal memory."""

    memory_id: str = Field(default_factory=new_record_id)
    owner_user_id: str = Field(min_length=1, max_length=128)
    category: MemoryCategory
    key: str | None = Field(default=None, max_length=120)
    content: str = Field(min_length=1, max_length=2000)
    sanitized_content: str = Field(min_length=1, max_length=2000)
    source_run_id: str | None = Field(default=None, max_length=128)
    project_id: str | None = Field(default=None, max_length=128)
    consent_source: MemoryConsentSource = "explicit_api"
    mem0_id: str | None = Field(default=None, max_length=256)
    status: MemoryStatus = "active"
    superseded_by: str | None = Field(default=None, max_length=128)
    pii_redacted: bool = False
    redaction_count: int = Field(default=0, ge=0)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    expires_at: datetime | None = None
    deleted_at: datetime | None = None


class MemorySettingsDocument(MongoDocumentModel):
    """Per-user memory consent, category toggles, and retention settings."""

    owner_user_id: str = Field(min_length=1, max_length=128)
    memory_enabled: bool = True
    allow_research_continuity: bool = True
    allow_preference_memory: bool = True
    allow_saved_notes: bool = True
    retention_days: int = Field(default=180, ge=1, le=3650)
    updated_at: datetime = Field(default_factory=utc_now)


class MemoryRecordPublic(StrictModel):
    """Public API representation of a persisted user memory item."""

    memory_id: str
    category: MemoryCategory
    key: str | None = None
    content: str
    source_run_id: str | None = None
    project_id: str | None = None
    consent_source: MemoryConsentSource
    status: MemoryStatus
    superseded_by: str | None = None
    pii_redacted: bool = False
    redaction_count: int = 0
    created_at: datetime
    updated_at: datetime
    expires_at: datetime | None = None


class MemorySettingsPublic(StrictModel):
    """Public API representation of per-user memory governance settings."""

    memory_enabled: bool
    allow_research_continuity: bool
    allow_preference_memory: bool
    allow_saved_notes: bool
    retention_days: int
    updated_at: datetime


class MemoryCreateRequest(StrictModel):
    """Explicit user-initiated memory creation payload."""

    category: MemoryCategory
    content: str = Field(min_length=1, max_length=2000)
    key: str | None = Field(default=None, max_length=120)
    source_run_id: str | None = Field(default=None, max_length=128)
    project_id: str | None = Field(default=None, max_length=128)
    consent_source: MemoryConsentSource = "explicit_api"
    confirm_consent: bool = True


class MemoryUpdateRequest(StrictModel):
    """Explicit user-initiated memory update payload."""

    content: str = Field(min_length=1, max_length=2000)
    key: str | None = Field(default=None, max_length=120)


class MemorySettingsUpdateRequest(StrictModel):
    """User preferences update for memory governance and retention."""

    memory_enabled: bool | None = None
    allow_research_continuity: bool | None = None
    allow_preference_memory: bool | None = None
    allow_saved_notes: bool | None = None
    retention_days: int | None = Field(default=None, ge=1, le=3650)


class MemoryListResponse(StrictModel):
    """Paginated/filtered memory list plus active governance settings."""

    items: list[MemoryRecordPublic]
    total: int
    settings: MemorySettingsPublic
    mem0_active: bool


class MemorySearchResponse(StrictModel):
    """Result of an explicit or diagnostic memory search."""

    query: str
    items: list[MemoryRecordPublic]
    provider: str
    latency_ms: float
