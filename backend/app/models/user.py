from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.models.common import MongoDocumentModel, StrictModel, utc_now

UserRole = Literal["researcher", "curator"]


class UserPublic(StrictModel):
    """Safe public representation of a user account without credentials."""

    id: str
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime


class UserDocument(MongoDocumentModel):
    """Authenticated user account stored in MongoDB `users`."""

    email: str = Field(min_length=5, max_length=320)
    full_name: str = Field(min_length=1, max_length=120)
    role: UserRole = "researcher"
    password_hash: str = Field(min_length=10)
    is_active: bool = True
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        """Canonicalize account email to trimmed lowercase."""
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@", 1)[-1]:
            raise ValueError("Invalid email address")
        return cleaned

    def to_public(self) -> UserPublic:
        """Project safe public user fields excluding `password_hash`."""
        return UserPublic(
            id=self.id,
            email=self.email,
            full_name=self.full_name,
            role=self.role,
            is_active=self.is_active,
            created_at=self.created_at,
        )


class AuthSessionDocument(MongoDocumentModel):
    """Opaque hashed refresh session stored in MongoDB `auth_sessions`."""

    user_id: str = Field(min_length=1)
    token_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    expires_at: datetime
    revoked_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
