import secrets

import pyotp
import pytest

from app.core.auth import (
    AuthTokenError,
    create_scoped_token,
    decode_scoped_token,
    generate_recovery_codes,
    hash_refresh_token,
)
from app.models.user import normalize_username


def test_normalize_username_enforces_pattern_and_reserved_names() -> None:
    assert normalize_username("  Ada_Lovelace.01 ") == "ada_lovelace.01"

    for invalid in ("ab", "Admin", "root", "bad space", "invalid!name", "-starts-dash"):
        with pytest.raises(ValueError):
            normalize_username(invalid)


def test_totp_and_recovery_code_generation_and_verification() -> None:
    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)
    code = totp.now()
    assert totp.verify(code, valid_window=1) is True

    plain_codes, hashed_codes = generate_recovery_codes(count=8)
    assert len(plain_codes) == 8
    assert len(hashed_codes) == 8
    assert len(set(hashed_codes)) == 8
    assert hash_refresh_token(plain_codes[0]) == hashed_codes[0]


def test_scoped_tokens_reject_cross_scope_reuse() -> None:
    key = secrets.token_hex(24)
    mfa_tok = create_scoped_token(
        user_id="usr-1",
        role="researcher",
        scope="mfa_challenge",
        secret=key,
        ttl_minutes=5,
    )
    claims = decode_scoped_token(mfa_tok, expected_scope="mfa_challenge", secret=key)
    assert claims.sub == "usr-1"

    with pytest.raises(AuthTokenError):
        decode_scoped_token(mfa_tok, expected_scope="oauth_onboarding", secret=key)
