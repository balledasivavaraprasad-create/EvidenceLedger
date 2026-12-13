from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.common import MongoDocumentModel, utc_now


class WatchlistDocument(MongoDocumentModel):
    """User-owned research monitor subscription stored in MongoDB `watchlists`."""

    owner_user_id: str = Field(min_length=1)
    name: str = Field(min_length=1, max_length=140)
    paper_ids: list[str] = Field(default_factory=list)
    model_names: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    precision_filter: Literal["BF16", "FP8", "INT4", "FP16", "INT8", "unspecified"] | None = None
    alert_on_retraction: bool = True
    alert_on_new_evidence: bool = True
    last_evaluated_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)


class WatchlistEventDocument(MongoDocumentModel):
    """Idempotent change alert stored in MongoDB `watchlist_events`."""

    watchlist_id: str = Field(min_length=1)
    owner_user_id: str = Field(min_length=1)
    event_type: Literal["retraction_detected", "new_evidence", "new_paper_match"]
    dedupe_key: str = Field(min_length=1)
    paper_id: str | None = None
    evidence_record_id: str | None = None
    summary: str = Field(min_length=1, max_length=500)
    acknowledged: bool = False
    created_at: datetime = Field(default_factory=utc_now)
