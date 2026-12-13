import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import uuid4

import jwt
from pwdlib import PasswordHash

from app.models.common import StrictModel

_PASSWORD_HASHER = PasswordHash.recommended()


class AuthTokenError(ValueError):
    """Raised when a bearer access or refresh token is expired, malformed, or invalid."""


class AccessTokenClaims(StrictModel):
    """Validated JWT claims extracted from an EvidenceLedger access token."""

    sub: str
    role: Literal["researcher", "curator"]
    type: Literal["access"]
    jti: str
    exp: int


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _PASSWORD_HASHER.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a password against an Argon2id hash in constant time."""
    try:
        return _PASSWORD_HASHER.verify(plain_password, password_hash)
    except Exception:
        return False


def create_access_token(
    *,
    user_id: str,
    role: Literal["researcher", "curator"],
    secret: str,
    ttl_minutes: int = 30,
) -> str:
    """Sign an HS256 JWT access token with strict expiration and type claims."""
    now = datetime.now(UTC)
    payload = {
        "sub": user_id,
        "role": role,
        "type": "access",
        "jti": uuid4().hex,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl_minutes)).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_access_token(token: str, *, secret: str) -> AccessTokenClaims:
    """Decode and strictly validate an HS256 JWT access token."""
    try:
        decoded = jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "role", "type", "exp", "jti"]},
        )
        return AccessTokenClaims.model_validate(
            {
                "sub": decoded["sub"],
                "role": decoded["role"],
                "type": decoded["type"],
                "jti": decoded["jti"],
                "exp": decoded["exp"],
            }
        )
    except Exception as exc:
        raise AuthTokenError("Invalid or expired access token") from exc


def generate_refresh_token() -> str:
    """Generate a high-entropy opaque refresh token."""
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    """Return the SHA-256 hex digest of an opaque refresh token for DB storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
