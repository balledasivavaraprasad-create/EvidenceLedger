from datetime import UTC

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.user import AuthSessionDocument, UserDocument


class AuthRepository:
    """Persistence operations for `users` accounts and revocable `auth_sessions`."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._users = db["users"]
        self._sessions = db["auth_sessions"]

    async def create_user(self, user: UserDocument) -> UserDocument:
        """Insert a new user document; raises DuplicateKeyError if email already exists."""
        await self._users.insert_one(user.to_mongo())
        return user

    async def get_user_by_email(self, email: str) -> UserDocument | None:
        """Look up a user by canonical lowercase email."""
        raw = await self._users.find_one({"email": email.strip().lower()})
        return UserDocument.from_mongo(raw) if raw is not None else None

    async def get_user_by_id(self, user_id: str) -> UserDocument | None:
        """Look up a user by document `_id`."""
        raw = await self._users.find_one({"_id": user_id})
        return UserDocument.from_mongo(raw) if raw is not None else None

    async def create_session(self, session: AuthSessionDocument) -> AuthSessionDocument:
        """Persist a hashed refresh token session."""
        await self._sessions.insert_one(session.to_mongo())
        return session

    async def get_active_session_by_hash(self, token_hash: str) -> AuthSessionDocument | None:
        """Fetch an active (non-revoked, non-expired) refresh session by SHA-256 hash."""
        raw = await self._sessions.find_one({"token_hash": token_hash})
        if raw is None:
            return None
        session = AuthSessionDocument.from_mongo(raw)
        expires_at = (
            session.expires_at
            if session.expires_at.tzinfo is not None
            else session.expires_at.replace(tzinfo=UTC)
        )
        if session.revoked_at is not None or expires_at <= utc_now():
            return None
        return session

    async def revoke_session(self, session_id: str) -> None:
        """Mark a refresh session as revoked so its token can no longer be replayed."""
        await self._sessions.update_one(
            {"_id": session_id},
            {"$set": {"revoked_at": utc_now()}},
        )
