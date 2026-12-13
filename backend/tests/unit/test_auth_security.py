import secrets
import time

import jwt
import pytest

from app.core.auth import (
    AuthTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.config import Settings


def test_argon2_password_hashing_and_verification() -> None:
    hashed = hash_password("CorrectHorse-BatteryStaple99!")
    assert hashed.startswith("$argon2")
    assert "CorrectHorse" not in hashed
    assert verify_password("CorrectHorse-BatteryStaple99!", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_jwt_access_token_roundtrip_and_tamper_rejection() -> None:
    signing_key = secrets.token_hex(24)
    token = create_access_token(
        user_id="usr-123", role="curator", secret=signing_key, ttl_minutes=15
    )
    claims = decode_access_token(token, secret=signing_key)
    assert claims.sub == "usr-123"
    assert claims.role == "curator"

    with pytest.raises(AuthTokenError):
        decode_access_token(token, secret=secrets.token_hex(24))

    expired = jwt.encode(
        {"sub": "usr-123", "role": "researcher", "type": "access", "exp": int(time.time()) - 10},
        signing_key,
        algorithm="HS256",
    )
    with pytest.raises(AuthTokenError):
        decode_access_token(expired, secret=signing_key)

    none_alg = jwt.encode(
        {"sub": "usr-123", "role": "curator", "type": "access", "exp": int(time.time()) + 60},
        "",
        algorithm="none",
    )
    with pytest.raises(AuthTokenError):
        decode_access_token(none_alg, secret=signing_key)


def test_refresh_token_digest_is_deterministic_and_secret_validated() -> None:
    digest_a = hash_refresh_token("raw-token-abc")
    digest_b = hash_refresh_token("raw-token-abc")
    assert digest_a == digest_b
    assert len(digest_a) == 64

    with pytest.raises(ValueError):
        Settings(
            _env_file=None,
            app_env="production",
            jwt_secret_key="too-short",  # noqa: S106
        )
