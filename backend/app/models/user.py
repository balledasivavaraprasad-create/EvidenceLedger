import re
from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.models.common import MongoDocumentModel, StrictModel, utc_now

UserRole = Literal["researcher", "curator"]

_USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,29}$")
RESERVED_USERNAMES: frozenset[str] = frozenset(
    {
        "admin",
        "administrator",
        "api",
        "auth",
        "curator",
        "evidenceledger",
        "help",
        "moderator",
        "null",
        "oauth",
        "root",
        "support",
        "system",
    }
)


def normalize_username(raw: str) -> str:
    """Normalize and validate an account handle (3-30 lowercase alphanumeric/._-)."""
    cleaned = raw.strip().lstrip("@").lower()
    if cleaned in RESERVED_USERNAMES:
        raise ValueError("This username is reserved")
    if not _USERNAME_RE.match(cleaned) or ".." in cleaned:
        raise ValueError(
            "Username must be 3-30 characters starting with a letter or digit (a-z, 0-9, _, ., -)"
        )
    return cleaned


class UserPublic(StrictModel):
    """Safe public representation of a user account without credentials or MFA secrets."""

    id: str
    email: str
    username: str | None = None
    first_name: str = ""
    last_name: str = ""
    full_name: str
    role: UserRole
    is_active: bool
    email_verified: bool
    totp_enabled: bool
    needs_username_onboarding: bool = False
    google_linked: bool = False
    created_at: datetime


class UserDocument(MongoDocumentModel):
    """Authenticated user account stored in MongoDB `users`."""

    email: str = Field(min_length=5, max_length=320)
    username: str | None = None
    first_name: str = ""
    last_name: str = ""
    full_name: str = Field(min_length=1, max_length=120)
    role: UserRole = "researcher"
    password_hash: str | None = None
    is_active: bool = True
    email_verified: bool = True
    totp_enabled: bool = False
    totp_secret: str | None = None
    totp_pending_secret: str | None = None
    recovery_code_hashes: list[str] = Field(default_factory=list)
    google_sub: str | None = None
    needs_username_onboarding: bool = False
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

    @field_validator("username")
    @classmethod
    def validate_username_field(cls, value: str | None) -> str | None:
        """Normalize username when provided."""
        if value is None or value == "":
            return None
        return normalize_username(value)

    def to_public(self) -> UserPublic:
        """Project safe public user fields excluding `password_hash` and TOTP secrets."""
        return UserPublic(
            id=self.id,
            email=self.email,
            username=self.username,
            first_name=self.first_name,
            last_name=self.last_name,
            full_name=self.full_name,
            role=self.role,
            is_active=self.is_active,
            email_verified=self.email_verified,
            totp_enabled=self.totp_enabled,
            needs_username_onboarding=self.needs_username_onboarding,
            google_linked=bool(self.google_sub),
            created_at=self.created_at,
        )


class AuthSessionDocument(MongoDocumentModel):
    """Opaque hashed refresh session stored in MongoDB `auth_sessions`."""

    user_id: str = Field(min_length=1)
    token_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    expires_at: datetime
    revoked_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)


class AuthActionTokenDocument(MongoDocumentModel):
    """Single-use hashed token for email verification or password reset."""

    user_id: str = Field(min_length=1)
    purpose: Literal["verify_email", "reset_password"]
    token_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    expires_at: datetime
    consumed_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now)
