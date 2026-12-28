import secrets
from datetime import UTC, timedelta
from typing import Any

from pymongo.errors import DuplicateKeyError

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.user import AuthSessionDocument, UserDocument


def _as_utc(value: Any) -> Any:
    if hasattr(value, "tzinfo") and value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


class AuthRepository:
    """Persistence for `users`, revocable `auth_sessions`, and `auth_action_tokens`."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._users = db["users"]
        self._sessions = db["auth_sessions"]
        self._action_tokens = db["auth_action_tokens"]

    async def create_user(self, user: UserDocument) -> UserDocument:
        """Insert a new user document; raises DuplicateKeyError on duplicate email/username."""
        payload = user.to_mongo()
        # Omit unset optional fields so MongoDB sparse unique indexes never collide on `null`.
        if payload.get("username") is None:
            payload.pop("username", None)
        if payload.get("google_sub") is None:
            payload.pop("google_sub", None)
        await self._users.insert_one(payload)
        return user

    async def get_user_by_email(self, email: str) -> UserDocument | None:
        """Look up a user by canonical lowercase email."""
        raw = await self._users.find_one({"email": email.strip().lower()})
        return UserDocument.from_mongo(raw) if raw is not None else None

    async def get_user_by_username(self, username: str) -> UserDocument | None:
        """Look up a user by canonical lowercase username."""
        raw = await self._users.find_one({"username": username.strip().lstrip("@").lower()})
        return UserDocument.from_mongo(raw) if raw is not None else None

    async def get_user_by_identifier(self, identifier: str) -> UserDocument | None:
        """Look up a user by either canonical email or normalized username."""
        cleaned = identifier.strip().lstrip("@").lower()
        if "@" in cleaned:
            return await self.get_user_by_email(cleaned)
        return await self.get_user_by_username(cleaned)

    async def get_user_by_google_sub(self, google_sub: str) -> UserDocument | None:
        """Look up a user linked to a verified Google OpenID subject identifier."""
        raw = await self._users.find_one({"google_sub": google_sub})
        return UserDocument.from_mongo(raw) if raw is not None else None

    async def get_user_by_id(self, user_id: str) -> UserDocument | None:
        """Look up a user by document `_id`."""
        raw = await self._users.find_one({"_id": user_id})
        return UserDocument.from_mongo(raw) if raw is not None else None

    async def update_user_fields(self, user_id: str, fields: dict[str, Any]) -> UserDocument | None:
        """Atomically update explicit user profile/security fields and return updated doc."""
        payload = {**fields, "updated_at": utc_now()}
        await self._users.update_one({"_id": user_id}, {"$set": payload})
        return await self.get_user_by_id(user_id)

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
        if session.revoked_at is not None or _as_utc(session.expires_at) <= utc_now():
            return None
        return session

    async def revoke_session(self, session_id: str) -> None:
        """Mark a refresh session as revoked so its token can no longer be replayed."""
        await self._sessions.update_one(
            {"_id": session_id},
            {"$set": {"revoked_at": utc_now()}},
        )

    async def revoke_all_user_sessions(self, user_id: str) -> None:
        """Revoke all open refresh sessions for a user (used on password reset & logout-all)."""
        await self._sessions.update_many(
            {"user_id": user_id, "revoked_at": None},
            {"$set": {"revoked_at": utc_now()}},
        )

    async def issue_reset_code(self, user_id: str, digest: str) -> bool:
        """One live challenge per account. A concurrent upsert loses on the unique _id."""
        now = utc_now()
        try:
            await self._action_tokens.update_one(
                {"_id": f"reset:{user_id}", "created_at": {"$lte": now - timedelta(minutes=1)}},
                {
                    "$set": {
                        "created_at": now,
                        "expires_at": now + timedelta(minutes=10),
                        "token_hash": digest,
                        "attempts_left": 5,
                    }
                },
                upsert=True,
            )
        except DuplicateKeyError:
            return False
        return True

    async def discard_reset_code(self, user_id: str, digest: str) -> bool:
        result = await self._action_tokens.delete_one(
            {"_id": f"reset:{user_id}", "token_hash": digest}
        )
        return result.deleted_count == 1

    async def consume_reset_code(self, user_id: str, digest: str) -> bool:
        """Reserve an attempt atomically, then allow exactly one successful redemption."""
        doc = await self._action_tokens.find_one_and_update(
            {
                "_id": f"reset:{user_id}",
                "expires_at": {"$gt": utc_now()},
                "attempts_left": {"$gt": 0},
            },
            {"$inc": {"attempts_left": -1}},
        )
        if not doc or not secrets.compare_digest(doc["token_hash"], digest):
            return False
        return await self.discard_reset_code(user_id, digest)
