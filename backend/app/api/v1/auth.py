import json
import secrets
import time
from collections import defaultdict
from datetime import timedelta
from urllib.parse import urlencode, urlparse

import pyotp
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request, Response, status
from pydantic import Field
from pymongo.errors import DuplicateKeyError

from app.api.deps import AuthRepoDep, CurrentUserDep, HttpClientDep, SettingsDep
from app.core.auth import (
    AuthTokenError,
    create_access_token,
    create_scoped_token,
    decode_scoped_token,
    generate_csrf_token,
    generate_recovery_codes,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.email import (
    send_password_updated_email,
    send_recovery_email,
    send_signin_alert_email,
    send_verification_email,
    send_welcome_email,
)
from app.models.common import StrictModel, utc_now
from app.models.user import (
    AuthActionTokenDocument,
    AuthSessionDocument,
    UserDocument,
    UserPublic,
    normalize_username,
)

router = APIRouter(prefix="/auth", tags=["auth"])

# Process-local sliding window rate limiter for brute-force sensitive auth routes
_LOGIN_ATTEMPTS: dict[str, list[float]] = defaultdict(list)


def _check_auth_rate_limit(key: str, *, max_attempts: int = 12, window_sec: int = 60) -> None:
    now = time.monotonic()
    recent = [ts for ts in _LOGIN_ATTEMPTS[key] if now - ts < window_sec]
    _LOGIN_ATTEMPTS[key] = recent
    if len(recent) >= max_attempts:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Please wait a minute and try again.",
        )
    recent.append(now)


def _clear_auth_rate_limit(key: str) -> None:
    _LOGIN_ATTEMPTS.pop(key, None)


class UsernameAvailabilityResponse(StrictModel):
    """Availability result for normalized handles."""

    available: bool
    normalized: str
    reason: str | None = None


class RegisterRequest(StrictModel):
    """Researcher self-registration payload."""

    first_name: str = Field(default="", max_length=60)
    last_name: str = Field(default="", max_length=60)
    full_name: str = Field(default="", max_length=120)
    username: str = Field(min_length=3, max_length=30)
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=8, max_length=128)


class RegisterResponse(StrictModel):
    """Registration confirmation directing user to email verification."""

    id: str
    email: str
    username: str
    email_verified: bool
    next_step: str
    message: str
    email_delivery_status: str = "dev_fallback"
    email_delivery_note: str | None = None
    debug_verification_token: str | None = None


class AuthCapabilitiesResponse(StrictModel):
    """Non-sensitive auth feature readiness flags for UI state."""

    google_oauth_enabled: bool
    smtp_configured: bool
    smtp_from_email: str


def _extract_client_context(request: Request) -> tuple[str, str, str]:
    """Return (device_label, ip_address, utc_timestamp) from HTTP request headers."""
    ua = (request.headers.get("user-agent") or "").lower()
    if "iphone" in ua:
        os_name = "iPhone"
    elif "ipad" in ua:
        os_name = "iPad"
    elif "android" in ua:
        os_name = "Android"
    elif "mac os x" in ua or "macintosh" in ua:
        os_name = "macOS"
    elif "windows" in ua:
        os_name = "Windows"
    elif "linux" in ua:
        os_name = "Linux"
    else:
        os_name = "Unknown device"

    if "edg/" in ua:
        browser = "Edge"
    elif "crios/" in ua or ("chrome/" in ua and "edg/" not in ua):
        browser = "Chrome"
    elif "firefox/" in ua or "fxios/" in ua:
        browser = "Firefox"
    elif "safari/" in ua and "chrome/" not in ua:
        browser = "Safari"
    else:
        browser = "Browser"

    device_label = f"{browser} on {os_name}" if os_name != "Unknown device" else browser
    forwarded = request.headers.get("x-forwarded-for", "")
    ip_address = (
        forwarded.split(",")[0].strip()
        if forwarded
        else (request.client.host if request.client else "Unknown")
    )
    timestamp = utc_now().strftime("%Y-%m-%d %H:%M UTC")
    return device_label, ip_address, timestamp


def _resolve_frontend_origin(request: Request, settings: SettingsDep) -> str:
    allowed = {o.rstrip("/") for o in settings.app_cors_origins}
    origin = (request.headers.get("origin") or "").rstrip("/")
    if origin in allowed:
        return origin
    referer = request.headers.get("referer") or ""
    if referer:
        parsed = urlparse(referer)
        if parsed.scheme and parsed.netloc:
            ref_origin = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
            if ref_origin in allowed:
                return ref_origin
    return settings.frontend_base_url.rstrip("/")


class VerifyEmailRequest(StrictModel):
    """Email verification token submission."""

    token: str = Field(min_length=16, max_length=256)


class ResendVerificationRequest(StrictModel):
    """Email resend payload."""

    email: str = Field(min_length=5, max_length=320)


class LoginRequest(StrictModel):
    """Identifier (email or username) and password login request."""

    identifier: str = Field(default="", max_length=320)
    email: str = Field(default="", max_length=320)
    password: str = Field(min_length=1, max_length=128)


class AuthTokensResponse(StrictModel):
    """Session payload (HttpOnly cookies set for browser + Bearer fields for API)."""

    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str = "bearer"  # noqa: S105
    expires_in_seconds: int = 0
    mfa_required: bool = False
    challenge_token: str | None = None
    user: UserPublic | None = None


class RefreshRequest(StrictModel):
    """Optional explicit refresh token payload when cookies are unavailable."""

    refresh_token: str | None = Field(default=None, max_length=512)


class MfaSetupResponse(StrictModel):
    """TOTP secret and `otpauth://` provisioning URI for authenticator apps."""

    secret: str
    otpauth_uri: str


class MfaConfirmRequest(StrictModel):
    """Confirm initial 6-digit TOTP verification code."""

    code: str = Field(min_length=6, max_length=8)


class MfaConfirmResponse(StrictModel):
    """Backup recovery codes returned once on TOTP activation."""

    totp_enabled: bool
    backup_codes: list[str]


class MfaChallengeRequest(StrictModel):
    """Verify login MFA step using a 6-digit TOTP code or backup recovery code."""

    challenge_token: str = Field(min_length=20)
    code: str = Field(min_length=4, max_length=24)


class MfaDisableRequest(StrictModel):
    """Disable 2FA after confirming password and current TOTP code."""

    password: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=6, max_length=24)


class RecoverAccountRequest(StrictModel):
    """Account recovery email request."""

    email: str = Field(min_length=5, max_length=320)


class RecoverAccountResponse(StrictModel):
    """Non-enumerating password reset acknowledgment."""

    message: str
    debug_reset_token: str | None = None


class ResetPasswordRequest(StrictModel):
    """Reset password via single-use recovery token."""

    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class ProfileUpdateRequest(StrictModel):
    """Update researcher name details."""

    first_name: str = Field(min_length=1, max_length=60)
    last_name: str = Field(min_length=1, max_length=60)


class ChangePasswordRequest(StrictModel):
    """Authenticated password rotation."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class GoogleOAuthStartResponse(StrictModel):
    """OAuth authorization redirect URL and CSRF state token."""

    authorization_url: str


class GoogleOAuthCallbackRequest(StrictModel):
    """Google OAuth authorization code and state verification."""

    code: str = Field(min_length=1, max_length=2048)
    state: str = Field(min_length=16, max_length=512)


class GoogleOAuthCallbackResponse(StrictModel):
    """Outcome of Google OAuth sign-in or onboarding requirement."""

    status: str
    onboarding_token: str | None = None
    suggested_username: str | None = None
    challenge_token: str | None = None
    user: UserPublic | None = None


class CompleteOAuthOnboardingRequest(StrictModel):
    """Set mandatory unique username after first Google sign-in."""

    onboarding_token: str = Field(min_length=20)
    username: str = Field(min_length=3, max_length=30)


def _set_session_cookies(
    *,
    response: Response,
    access_token: str,
    refresh_token: str,
    settings: SettingsDep,
) -> None:
    csrf = generate_csrf_token()
    max_age_access = settings.jwt_access_ttl_minutes * 60
    max_age_refresh = settings.jwt_refresh_ttl_days * 86400
    response.set_cookie(
        key="el_access",
        value=access_token,
        max_age=max_age_access,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    response.set_cookie(
        key="el_refresh",
        value=refresh_token,
        max_age=max_age_refresh,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    response.set_cookie(
        key="el_csrf",
        value=csrf,
        max_age=max_age_refresh,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    response.headers["X-CSRF-Token"] = csrf


@router.get("/csrf")
async def get_csrf_token(
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> dict[str, str]:
    """Return active double-submit CSRF token for cross-origin SPAs (cookie + header)."""
    csrf = request.cookies.get("el_csrf") or generate_csrf_token()
    if not request.cookies.get("el_csrf"):
        response.set_cookie(
            key="el_csrf",
            value=csrf,
            max_age=settings.jwt_refresh_ttl_days * 86400,
            httponly=False,
            secure=settings.cookie_secure,
            samesite=settings.cookie_samesite,
            path="/",
        )
    response.headers["X-CSRF-Token"] = csrf
    return {"csrf_token": csrf}


def _clear_session_cookies(response: Response, settings: SettingsDep) -> None:
    for name in ("el_access", "el_refresh", "el_csrf"):
        response.delete_cookie(
            key=name,
            path="/",
            secure=settings.cookie_secure,
            samesite=settings.cookie_samesite,
        )


def _verify_cookie_csrf(request: Request) -> None:
    csrf_cookie = request.cookies.get("el_csrf") or ""
    csrf_header = request.headers.get("X-CSRF-Token") or ""
    if not csrf_cookie or not csrf_header or not secrets.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token missing or invalid",
        )


async def _issue_session_response(
    *,
    user: UserDocument,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
    response: Response,
) -> AuthTokensResponse:
    raw_refresh = generate_refresh_token()
    expires_at = utc_now() + timedelta(days=settings.jwt_refresh_ttl_days)
    await auth_repo.create_session(
        AuthSessionDocument(
            user_id=user.id,
            token_hash=hash_refresh_token(raw_refresh),
            expires_at=expires_at,
        )
    )
    access_token = create_access_token(
        user_id=user.id,
        role=user.role,
        secret=settings.jwt_secret_key,
        ttl_minutes=settings.jwt_access_ttl_minutes,
    )
    _set_session_cookies(
        response=response,
        access_token=access_token,
        refresh_token=raw_refresh,
        settings=settings,
    )
    return AuthTokensResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in_seconds=settings.jwt_access_ttl_minutes * 60,
        mfa_required=False,
        user=user.to_public(),
    )


@router.get("/capabilities", response_model=AuthCapabilitiesResponse)
async def get_auth_capabilities(settings: SettingsDep) -> AuthCapabilitiesResponse:
    """Expose non-sensitive auth integration readiness to UI components."""
    return AuthCapabilitiesResponse(
        google_oauth_enabled=bool(settings.google_client_id and settings.google_client_secret),
        smtp_configured=bool(settings.smtp_password),
        smtp_from_email=settings.smtp_from_email,
    )


@router.get("/check-username", response_model=UsernameAvailabilityResponse)
async def check_username_availability(
    auth_repo: AuthRepoDep,
    username: str = Query(min_length=1, max_length=40),
) -> UsernameAvailabilityResponse:
    """Validate and check uniqueness of a normalized researcher handle."""
    try:
        normalized = normalize_username(username)
    except ValueError as exc:
        return UsernameAvailabilityResponse(
            available=False,
            normalized=username.strip().lower(),
            reason=str(exc),
        )
    existing = await auth_repo.get_user_by_username(normalized)
    if existing is not None:
        return UsernameAvailabilityResponse(
            available=False,
            normalized=normalized,
            reason="This username is already taken",
        )
    return UsernameAvailabilityResponse(available=True, normalized=normalized)


def _enforce_staging_allowlist(email: str, settings: SettingsDep) -> None:
    """Enforce server-side tester allowlist when STAGING_ALLOWED_EMAILS is configured."""
    if not settings.staging_allowed_emails:
        return
    allowed = {e.strip().lower() for e in settings.staging_allowed_emails if e.strip()}
    if allowed and email.strip().lower() not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Restricted staging access: email is not on the approved tester allowlist.",
        )


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    payload: RegisterRequest,
    request: Request,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> RegisterResponse:
    """Register a researcher account, issue verification token, and deliver via HTTPS/SMTP."""
    _enforce_staging_allowlist(payload.email, settings)
    normalized_username = normalize_username(payload.username)
    first = payload.first_name.strip()
    last = payload.last_name.strip()
    computed_full = f"{first} {last}".strip() or payload.full_name.strip() or normalized_username

    user = UserDocument(
        email=payload.email,
        username=normalized_username,
        first_name=first,
        last_name=last,
        full_name=computed_full,
        role="researcher",
        password_hash=hash_password(payload.password),
        email_verified=False,
    )
    try:
        saved = await auth_repo.create_user(user)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or username already exists",
        ) from exc

    raw_token = generate_refresh_token()
    await auth_repo.create_action_token(
        AuthActionTokenDocument(
            user_id=saved.id,
            purpose="verify_email",
            token_hash=hash_refresh_token(raw_token),
            expires_at=utc_now() + timedelta(hours=24),
        )
    )
    frontend_origin = _resolve_frontend_origin(request, settings)
    delivery = await send_verification_email(
        settings=settings,
        to_email=saved.email,
        username=normalized_username,
        token=raw_token,
        frontend_base=frontend_origin,
    )
    debug_tok = (
        raw_token if (settings.app_env in ("development", "test") and not delivery.sent) else None
    )
    msg = (
        f"Verification email sent to {saved.email} from {settings.smtp_from_email}."
        if delivery.sent
        else "Account created. Complete email verification to enter EvidenceLedger."
    )
    return RegisterResponse(
        id=saved.id,
        email=saved.email,
        username=normalized_username,
        email_verified=False,
        next_step="verify_email",
        message=msg,
        email_delivery_status=delivery.status,
        email_delivery_note=delivery.note,
        debug_verification_token=debug_tok,
    )


@router.post("/verify-email", response_model=UserPublic)
async def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> UserPublic:
    """Consume a single-use email verification token cleanly and start an active session."""
    token_doc = await auth_repo.consume_action_token(
        hash_refresh_token(payload.token), purpose="verify_email"
    )
    if token_doc is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token is invalid or expired",
        )
    updated = await auth_repo.update_user_fields(token_doc.user_id, {"email_verified": True})
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    await _issue_session_response(
        user=updated, auth_repo=auth_repo, settings=settings, response=response
    )
    background_tasks.add_task(
        send_welcome_email,
        settings=settings,
        to_email=updated.email,
        username=updated.username or updated.email.split("@")[0],
        frontend_base=_resolve_frontend_origin(request, settings),
    )
    return updated.to_public()


@router.post("/resend-verification", response_model=RecoverAccountResponse)
async def resend_verification(
    payload: ResendVerificationRequest,
    request: Request,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> RecoverAccountResponse:
    """Issue a fresh email verification token without revealing account existence."""
    cleaned_identifier = payload.email.strip().lstrip("@").lower()
    user = await auth_repo.get_user_by_identifier(cleaned_identifier)
    debug_tok: str | None = None
    msg = (
        "If an unverified account exists for this address, a fresh verification link has been sent."
    )
    if user is not None and not user.email_verified:
        raw_token = generate_refresh_token()
        await auth_repo.create_action_token(
            AuthActionTokenDocument(
                user_id=user.id,
                purpose="verify_email",
                token_hash=hash_refresh_token(raw_token),
                expires_at=utc_now() + timedelta(hours=24),
            )
        )
        delivery = await send_verification_email(
            settings=settings,
            to_email=user.email,
            username=user.username or "researcher",
            token=raw_token,
            frontend_base=_resolve_frontend_origin(request, settings),
        )
        if delivery.sent:
            msg = f"Fresh verification email sent to {user.email} via {settings.smtp_from_email}."
        elif settings.app_env in ("development", "test"):
            debug_tok = raw_token
    return RecoverAccountResponse(
        message=msg,
        debug_reset_token=debug_tok,
    )


@router.post("/login", response_model=AuthTokensResponse)
async def login_user(
    payload: LoginRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> AuthTokensResponse:
    """Authenticate by email or @username, enforce email verification, and gate MFA."""
    raw_identifier = (payload.identifier or payload.email).strip().lstrip("@").lower()
    if not raw_identifier:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Email or username is required",
        )

    client_host = request.client.host if request.client else "unknown"
    rate_key = f"login:{client_host}:{raw_identifier}"
    limit = 30 if settings.app_env in ("development", "test") else 15
    _check_auth_rate_limit(rate_key, max_attempts=limit, window_sec=60)

    user = await auth_repo.get_user_by_identifier(raw_identifier)
    if (
        user is None
        or not user.is_active
        or not user.password_hash
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/username or password",
        )
    _enforce_staging_allowlist(user.email, settings)

    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email address is not verified yet",
        )

    _clear_auth_rate_limit(rate_key)

    if user.totp_enabled:
        challenge = create_scoped_token(
            user_id=user.id,
            role=user.role,
            scope="mfa_challenge",
            secret=settings.jwt_secret_key,
            ttl_minutes=5,
        )
        return AuthTokensResponse(mfa_required=True, challenge_token=challenge)

    tokens = await _issue_session_response(
        user=user, auth_repo=auth_repo, settings=settings, response=response
    )
    device_label, ip_address, signed_in_at = _extract_client_context(request)
    background_tasks.add_task(
        send_signin_alert_email,
        settings=settings,
        to_email=user.email,
        username=user.username or user.email.split("@")[0],
        device_label=device_label,
        ip_address=ip_address,
        signed_in_at=signed_in_at,
        method="Password",
        frontend_base=_resolve_frontend_origin(request, settings),
    )
    return tokens


@router.post("/mfa/setup", response_model=MfaSetupResponse)
async def setup_totp_mfa(
    current_user: CurrentUserDep,
    auth_repo: AuthRepoDep,
) -> MfaSetupResponse:
    """Generate a provisional TOTP secret and `otpauth://` provisioning URI."""
    secret = pyotp.random_base32()
    await auth_repo.update_user_fields(current_user.id, {"totp_pending_secret": secret})
    label = current_user.username or current_user.email
    uri = pyotp.TOTP(secret).provisioning_uri(name=label, issuer_name="EvidenceLedger")
    return MfaSetupResponse(secret=secret, otpauth_uri=uri)


@router.post("/mfa/confirm", response_model=MfaConfirmResponse)
async def confirm_totp_mfa(
    payload: MfaConfirmRequest,
    current_user: CurrentUserDep,
    auth_repo: AuthRepoDep,
) -> MfaConfirmResponse:
    """Confirm 6-digit TOTP code, activate 2FA, and emit backup recovery codes once."""
    pending = current_user.totp_pending_secret
    if not pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending TOTP setup found",
        )
    if not pyotp.TOTP(pending).verify(payload.code.strip().replace(" ", ""), valid_window=1):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid authenticator code",
        )
    plain_codes, hashed_codes = generate_recovery_codes(count=8)
    await auth_repo.update_user_fields(
        current_user.id,
        {
            "totp_enabled": True,
            "totp_secret": pending,
            "totp_pending_secret": None,
            "recovery_code_hashes": hashed_codes,
        },
    )
    return MfaConfirmResponse(totp_enabled=True, backup_codes=plain_codes)


@router.post("/mfa/challenge", response_model=AuthTokensResponse)
async def complete_mfa_challenge(
    payload: MfaChallengeRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> AuthTokensResponse:
    """Complete 2FA challenge using TOTP code or single-use backup code."""
    try:
        claims = decode_scoped_token(
            payload.challenge_token,
            expected_scope="mfa_challenge",
            secret=settings.jwt_secret_key,
        )
    except AuthTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA challenge expired or invalid",
        ) from exc

    client_host = request.client.host if request.client else "unknown"
    rate_key = f"mfa:{client_host}:{claims.sub}"
    _check_auth_rate_limit(rate_key, max_attempts=8, window_sec=60)

    user = await auth_repo.get_user_by_id(claims.sub)
    if user is None or not user.is_active or not user.totp_enabled or not user.totp_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="MFA verification unavailable",
        )

    submitted = payload.code.strip().upper()
    totp_ok = pyotp.TOTP(user.totp_secret).verify(submitted.replace(" ", ""), valid_window=1)
    if not totp_ok:
        digest = hash_refresh_token(submitted)
        if digest in user.recovery_code_hashes:
            remaining = [h for h in user.recovery_code_hashes if h != digest]
            await auth_repo.update_user_fields(user.id, {"recovery_code_hashes": remaining})
            totp_ok = True

    if not totp_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid two-factor authentication or backup code",
        )

    _clear_auth_rate_limit(rate_key)
    tokens = await _issue_session_response(
        user=user, auth_repo=auth_repo, settings=settings, response=response
    )
    device_label, ip_address, signed_in_at = _extract_client_context(request)
    background_tasks.add_task(
        send_signin_alert_email,
        settings=settings,
        to_email=user.email,
        username=user.username or user.email.split("@")[0],
        device_label=device_label,
        ip_address=ip_address,
        signed_in_at=signed_in_at,
        method="Password + 2FA",
        frontend_base=_resolve_frontend_origin(request, settings),
    )
    return tokens


@router.post("/mfa/disable", response_model=UserPublic)
async def disable_totp_mfa(
    payload: MfaDisableRequest,
    current_user: CurrentUserDep,
    auth_repo: AuthRepoDep,
) -> UserPublic:
    """Disable 2FA after confirming password and valid TOTP code."""
    if not current_user.password_hash or not verify_password(
        payload.password, current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect",
        )
    if not current_user.totp_enabled or not current_user.totp_secret:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="2FA is not enabled")
    if not pyotp.TOTP(current_user.totp_secret).verify(payload.code.strip(), valid_window=1):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid authenticator code",
        )
    updated = await auth_repo.update_user_fields(
        current_user.id,
        {
            "totp_enabled": False,
            "totp_secret": None,
            "totp_pending_secret": None,
            "recovery_code_hashes": [],
        },
    )
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    return updated.to_public()


@router.post("/recover-account", response_model=RecoverAccountResponse)
async def recover_account(
    payload: RecoverAccountRequest,
    request: Request,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> RecoverAccountResponse:
    """Initiate password reset without disclosing whether email exists."""
    client_host = request.client.host if request.client else "unknown"
    _check_auth_rate_limit(f"recover:{client_host}", max_attempts=10, window_sec=60)

    user = await auth_repo.get_user_by_email(payload.email)
    debug_tok: str | None = None
    if user is not None and user.is_active:
        raw_token = generate_refresh_token()
        await auth_repo.create_action_token(
            AuthActionTokenDocument(
                user_id=user.id,
                purpose="reset_password",
                token_hash=hash_refresh_token(raw_token),
                expires_at=utc_now() + timedelta(hours=1),
            )
        )
        delivery = await send_recovery_email(
            settings=settings,
            to_email=user.email,
            token=raw_token,
            frontend_base=_resolve_frontend_origin(request, settings),
        )
        if not delivery.sent and settings.app_env in ("development", "test"):
            debug_tok = raw_token

    return RecoverAccountResponse(
        message="If an account matches that email, recovery instructions have been issued.",
        debug_reset_token=debug_tok,
    )


@router.post("/reset-password", response_model=RecoverAccountResponse)
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> RecoverAccountResponse:
    """Verify recovery token, update password hash, and revoke all open sessions."""
    token_doc = await auth_repo.consume_action_token(
        hash_refresh_token(payload.token), purpose="reset_password"
    )
    if token_doc is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reset token is invalid or expired",
        )
    updated_user = await auth_repo.update_user_fields(
        token_doc.user_id,
        {"password_hash": hash_password(payload.new_password), "email_verified": True},
    )
    await auth_repo.revoke_all_user_sessions(token_doc.user_id)
    _clear_session_cookies(response, settings)
    if updated_user is not None:
        device_label, ip_address, updated_at = _extract_client_context(request)
        background_tasks.add_task(
            send_password_updated_email,
            settings=settings,
            to_email=updated_user.email,
            username=updated_user.username or updated_user.email.split("@")[0],
            device_label=device_label,
            ip_address=ip_address,
            updated_at=updated_at,
            frontend_base=_resolve_frontend_origin(request, settings),
        )
    return RecoverAccountResponse(message="Password updated and all sessions signed out.")


@router.post("/refresh", response_model=AuthTokensResponse)
async def refresh_session(
    request: Request,
    response: Response,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
    payload: RefreshRequest | None = None,
) -> AuthTokensResponse:
    """Rotate refresh token cleanly from HttpOnly cookie (CSRF-checked) or JSON body."""
    explicit_refresh = payload.refresh_token if payload else None
    cookie_refresh = request.cookies.get("el_refresh")
    if explicit_refresh is None and cookie_refresh:
        _verify_cookie_csrf(request)
    raw_refresh = explicit_refresh or cookie_refresh
    if not raw_refresh:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing",
        )

    session = await auth_repo.get_active_session_by_hash(hash_refresh_token(raw_refresh))
    if session is None:
        _clear_session_cookies(response, settings)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid or expired",
        )
    await auth_repo.revoke_session(session.id)
    user = await auth_repo.get_user_by_id(session.user_id)
    if user is None or not user.is_active:
        _clear_session_cookies(response, settings)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive",
        )
    return await _issue_session_response(
        user=user, auth_repo=auth_repo, settings=settings, response=response
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout_session(
    request: Request,
    response: Response,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
    payload: RefreshRequest | None = None,
) -> Response:
    """Revoke active session token (when valid) and always clear browser auth cookies."""
    explicit_refresh = payload.refresh_token if payload else None
    cookie_refresh = request.cookies.get("el_refresh")
    raw_refresh = explicit_refresh or cookie_refresh
    if raw_refresh:
        csrf_ok = True
        if explicit_refresh is None and cookie_refresh:
            csrf_cookie = request.cookies.get("el_csrf") or ""
            csrf_header = request.headers.get("X-CSRF-Token") or ""
            csrf_ok = bool(
                csrf_cookie and csrf_header and secrets.compare_digest(csrf_cookie, csrf_header)
            )
        if csrf_ok:
            session = await auth_repo.get_active_session_by_hash(hash_refresh_token(raw_refresh))
            if session is not None:
                await auth_repo.revoke_session(session.id)
    _clear_session_cookies(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all_sessions(
    response: Response,
    current_user: CurrentUserDep,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> Response:
    """Revoke every open session for the authenticated researcher."""
    await auth_repo.revoke_all_user_sessions(current_user.id)
    _clear_session_cookies(response, settings)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UserPublic)
async def get_current_profile(current_user: CurrentUserDep) -> UserPublic:
    """Return authenticated researcher profile."""
    return current_user.to_public()


@router.patch("/profile", response_model=UserPublic)
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: CurrentUserDep,
    auth_repo: AuthRepoDep,
) -> UserPublic:
    """Update researcher first/last name."""
    first = payload.first_name.strip()
    last = payload.last_name.strip()
    updated = await auth_repo.update_user_fields(
        current_user.id,
        {"first_name": first, "last_name": last, "full_name": f"{first} {last}".strip()},
    )
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    return updated.to_public()


@router.post("/change-password", response_model=RecoverAccountResponse)
async def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: CurrentUserDep,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> RecoverAccountResponse:
    """Change authenticated user's password and revoke sibling refresh sessions."""
    if not current_user.password_hash or not verify_password(
        payload.current_password, current_user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect",
        )
    await auth_repo.update_user_fields(
        current_user.id, {"password_hash": hash_password(payload.new_password)}
    )
    await auth_repo.revoke_all_user_sessions(current_user.id)
    device_label, ip_address, updated_at = _extract_client_context(request)
    background_tasks.add_task(
        send_password_updated_email,
        settings=settings,
        to_email=current_user.email,
        username=current_user.username or current_user.email.split("@")[0],
        device_label=device_label,
        ip_address=ip_address,
        updated_at=updated_at,
        frontend_base=_resolve_frontend_origin(request, settings),
    )
    return RecoverAccountResponse(message="Password updated successfully.")


@router.get("/oauth/google/start", response_model=GoogleOAuthStartResponse)
async def start_google_oauth(
    request: Request,
    response: Response,
    settings: SettingsDep,
) -> GoogleOAuthStartResponse:
    """Build backend-controlled Google OAuth 2.0 URL with HttpOnly anti-CSRF state."""
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Google OAuth is not configured on this server yet. "
                "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET."
            ),
        )
    origin = _resolve_frontend_origin(request, settings)
    redirect_uri = (
        f"{origin}/auth/oauth/callback"
        if origin in {o.rstrip("/") for o in settings.app_cors_origins}
        else settings.google_redirect_uri
    )
    state = create_scoped_token(
        user_id=redirect_uri,
        role="researcher",
        scope="oauth_state",
        secret=settings.jwt_secret_key,
        ttl_minutes=10,
    )
    response.set_cookie(
        key="el_oauth_state",
        value=json.dumps({"state": state, "redirect_uri": redirect_uri}),
        max_age=600,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )
    params = urlencode(
        {
            "client_id": settings.google_client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "prompt": "select_account",
        }
    )
    return GoogleOAuthStartResponse(
        authorization_url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}"
    )


@router.post("/oauth/google/callback", response_model=GoogleOAuthCallbackResponse)
async def google_oauth_callback(
    payload: GoogleOAuthCallbackRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    http_client: HttpClientDep,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> GoogleOAuthCallbackResponse:
    """Verify OAuth state, exchange authorization code on backend, and sign in or onboard."""
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google OAuth is not configured",
        )

    raw_cookie = request.cookies.get("el_oauth_state") or ""
    expected_state = raw_cookie
    effective_redirect_uri = settings.google_redirect_uri
    if raw_cookie.startswith("{"):
        try:
            parsed_cookie = json.loads(raw_cookie)
            expected_state = str(parsed_cookie.get("state", ""))
            effective_redirect_uri = str(
                parsed_cookie.get("redirect_uri") or settings.google_redirect_uri
            )
        except ValueError:
            expected_state = ""

    if expected_state:
        if not secrets.compare_digest(expected_state, payload.state):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OAuth state parameter",
            )
    else:
        # Fallback for Safari/iOS ITP blocking third-party cookies across Vercel/Render:
        # verify the HMAC-signed state token directly.
        try:
            state_claims = decode_scoped_token(
                payload.state,
                expected_scope="oauth_state",
                secret=settings.jwt_secret_key,
            )
            effective_redirect_uri = state_claims.sub
        except AuthTokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired OAuth state parameter",
            ) from exc

    response.delete_cookie(
        "el_oauth_state",
        path="/",
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
    )

    token_resp = await http_client.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": payload.code,
            "client_id": settings.google_client_id,
            "client_secret": settings.google_client_secret,
            "redirect_uri": effective_redirect_uri,
            "grant_type": "authorization_code",
        },
    )
    if token_resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google authorization code exchange failed",
        )
    google_access = token_resp.json().get("access_token")
    if not google_access:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Google response missing access token",
        )

    profile_resp = await http_client.get(
        "https://openidconnect.googleapis.com/v1/userinfo",
        headers={"Authorization": f"Bearer {google_access}"},
    )
    if profile_resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Failed to fetch Google account profile",
        )
    info = profile_resp.json()
    google_sub = str(info.get("sub", ""))
    email = str(info.get("email", "")).strip().lower()
    if not google_sub or not email or not info.get("email_verified", False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google account must have a verified email address",
        )

    user = await auth_repo.get_user_by_google_sub(google_sub)
    if user is None:
        existing_by_email = await auth_repo.get_user_by_email(email)
        if existing_by_email is not None:
            user = await auth_repo.update_user_fields(
                existing_by_email.id,
                {"google_sub": google_sub, "email_verified": True},
            )
        else:
            given = str(info.get("given_name", "")).strip()
            family = str(info.get("family_name", "")).strip()
            full_name = f"{given} {family}".strip() or email.split("@", 1)[0]
            user = await auth_repo.create_user(
                UserDocument(
                    email=email,
                    username=None,
                    first_name=given,
                    last_name=family,
                    full_name=full_name,
                    role="researcher",
                    password_hash=None,
                    email_verified=True,
                    google_sub=google_sub,
                    needs_username_onboarding=True,
                )
            )

    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account unavailable")

    if user.needs_username_onboarding or not user.username:
        onboarding_tok = create_scoped_token(
            user_id=user.id,
            role=user.role,
            scope="oauth_onboarding",
            secret=settings.jwt_secret_key,
            ttl_minutes=15,
        )
        suggestion = "".join(c for c in email.split("@", 1)[0].lower() if c.isalnum() or c in "_.-")
        return GoogleOAuthCallbackResponse(
            status="onboarding_required",
            onboarding_token=onboarding_tok,
            suggested_username=suggestion[:24] or None,
        )

    if user.totp_enabled:
        challenge = create_scoped_token(
            user_id=user.id,
            role=user.role,
            scope="mfa_challenge",
            secret=settings.jwt_secret_key,
            ttl_minutes=5,
        )
        return GoogleOAuthCallbackResponse(status="mfa_required", challenge_token=challenge)

    tokens = await _issue_session_response(
        user=user, auth_repo=auth_repo, settings=settings, response=response
    )
    device_label, ip_address, signed_in_at = _extract_client_context(request)
    background_tasks.add_task(
        send_signin_alert_email,
        settings=settings,
        to_email=user.email,
        username=user.username,
        device_label=device_label,
        ip_address=ip_address,
        signed_in_at=signed_in_at,
        method="Google OAuth",
        frontend_base=_resolve_frontend_origin(request, settings),
    )
    return GoogleOAuthCallbackResponse(status="authenticated", user=tokens.user)


@router.post("/oauth/google/complete-onboarding", response_model=AuthTokensResponse)
async def complete_google_onboarding(
    payload: CompleteOAuthOnboardingRequest,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> AuthTokensResponse:
    """Assign unique handle to a newly created Google OAuth researcher and start session."""
    try:
        claims = decode_scoped_token(
            payload.onboarding_token,
            expected_scope="oauth_onboarding",
            secret=settings.jwt_secret_key,
        )
    except AuthTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Onboarding token expired or invalid",
        ) from exc

    normalized = normalize_username(payload.username)
    try:
        updated = await auth_repo.update_user_fields(
            claims.sub,
            {"username": normalized, "needs_username_onboarding": False},
        )
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This username is already taken",
        ) from exc

    if updated is None or not updated.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")

    tokens = await _issue_session_response(
        user=updated, auth_repo=auth_repo, settings=settings, response=response
    )
    background_tasks.add_task(
        send_welcome_email,
        settings=settings,
        to_email=updated.email,
        username=updated.username or updated.email.split("@")[0],
        frontend_base=_resolve_frontend_origin(request, settings),
    )
    return tokens
