from datetime import UTC, datetime
from typing import Any, Self
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(UTC)


def new_record_id() -> str:
    """Generate a compact URL-safe unique document identifier."""
    return uuid4().hex


class StrictModel(BaseModel):
    """Base Pydantic v2 schema forbidding undeclared fields."""

    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        str_strip_whitespace=True,
    )


class MongoDocumentModel(StrictModel):
    """Shared MongoDB document mixin handling `_id` serialization uniformly."""

    id: str = Field(default_factory=new_record_id, alias="_id")

    def to_mongo(self) -> dict[str, Any]:
        """Serialize model using `_id` alias cleanly for PyMongo inserts/upserts."""
        return self.model_dump(by_alias=True, mode="python")

    @classmethod
    def from_mongo(cls, raw: dict[str, Any]) -> Self:
        """Validate a raw MongoDB BSON dictionary back into a typed document model."""
        return cls.model_validate(raw)
