from datetime import timedelta

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import Field
from pymongo.errors import DuplicateKeyError

from app.api.deps import AuthRepoDep, CurrentUserDep, SettingsDep
from app.core.auth import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.common import StrictModel, utc_now
from app.models.user import AuthSessionDocument, UserDocument, UserPublic

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(StrictModel):
    """Account registration payload (self-registration always creates `researcher` role)."""

    email: str = Field(min_length=5, max_length=320)
    full_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=10, max_length=128)


class LoginRequest(StrictModel):
    """Email + password authentication request."""

    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(StrictModel):
    """Refresh/logout token payload."""

    refresh_token: str = Field(min_length=20, max_length=512)


class AuthTokensResponse(StrictModel):
    """Issued short-lived JWT access token paired with rotatable refresh token."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in_seconds: int
    user: UserPublic


async def _issue_session_tokens(
    *,
    user: UserDocument,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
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
    return AuthTokensResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in_seconds=settings.jwt_access_ttl_minutes * 60,
        user=user.to_public(),
    )


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register_user(
    payload: RegisterRequest,
    auth_repo: AuthRepoDep,
) -> UserPublic:
    """Register a new researcher account cleanly without privilege escalation."""
    user = UserDocument(
        email=payload.email,
        full_name=payload.full_name.strip(),
        role="researcher",
        password_hash=hash_password(payload.password),
    )
    try:
        saved = await auth_repo.create_user(user)
    except DuplicateKeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        ) from exc
    return saved.to_public()


@router.post("/login", response_model=AuthTokensResponse)
async def login_user(
    payload: LoginRequest,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> AuthTokensResponse:
    """Authenticate an active user and issue access + refresh tokens."""
    user = await auth_repo.get_user_by_email(payload.email)
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    return await _issue_session_tokens(user=user, auth_repo=auth_repo, settings=settings)


@router.post("/refresh", response_model=AuthTokensResponse)
async def refresh_session(
    payload: RefreshRequest,
    auth_repo: AuthRepoDep,
    settings: SettingsDep,
) -> AuthTokensResponse:
    """Rotate an active refresh token, revoking the presented session single-use."""
    session = await auth_repo.get_active_session_by_hash(hash_refresh_token(payload.refresh_token))
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid or expired",
        )
    await auth_repo.revoke_session(session.id)
    user = await auth_repo.get_user_by_id(session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive",
        )
    return await _issue_session_tokens(user=user, auth_repo=auth_repo, settings=settings)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout_session(
    payload: RefreshRequest,
    auth_repo: AuthRepoDep,
) -> Response:
    """Revoke the supplied refresh session idempotently."""
    session = await auth_repo.get_active_session_by_hash(hash_refresh_token(payload.refresh_token))
    if session is not None:
        await auth_repo.revoke_session(session.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserPublic)
async def get_current_profile(current_user: CurrentUserDep) -> UserPublic:
    """Return the authenticated caller's public user profile."""
    return current_user.to_public()
