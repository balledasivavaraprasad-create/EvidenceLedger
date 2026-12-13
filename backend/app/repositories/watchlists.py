from pymongo import ASCENDING, DESCENDING

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.watchlist import WatchlistDocument, WatchlistEventDocument


class WatchlistRepository:
    """Owner-scoped CRUD and idempotent event persistence for `watchlists`."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._watchlists = db["watchlists"]
        self._events = db["watchlist_events"]

    async def create_watchlist(self, watchlist: WatchlistDocument) -> WatchlistDocument:
        """Persist a new researcher watchlist subscription."""
        await self._watchlists.insert_one(watchlist.to_mongo())
        return watchlist

    async def list_for_owner(self, owner_user_id: str) -> list[WatchlistDocument]:
        """List watchlists owned by a specific authenticated user."""
        cursor = self._watchlists.find({"owner_user_id": owner_user_id}).sort(
            "created_at", DESCENDING
        )
        rows = await cursor.to_list(length=100)
        return [WatchlistDocument.from_mongo(row) for row in rows]

    async def get_for_owner(
        self, watchlist_id: str, owner_user_id: str
    ) -> WatchlistDocument | None:
        """Retrieve a watchlist only if owned by `owner_user_id`."""
        raw = await self._watchlists.find_one({"_id": watchlist_id, "owner_user_id": owner_user_id})
        return WatchlistDocument.from_mongo(raw) if raw is not None else None

    async def mark_evaluated(self, watchlist_id: str, owner_user_id: str) -> None:
        """Update `last_evaluated_at` timestamp after a monitoring pass."""
        await self._watchlists.update_one(
            {"_id": watchlist_id, "owner_user_id": owner_user_id},
            {"$set": {"last_evaluated_at": utc_now()}},
        )

    async def delete_for_owner(self, watchlist_id: str, owner_user_id: str) -> bool:
        """Delete a watchlist owned by `owner_user_id`."""
        result = await self._watchlists.delete_one(
            {"_id": watchlist_id, "owner_user_id": owner_user_id}
        )
        return bool(result.deleted_count > 0)

    async def insert_events_idempotent(self, events: list[WatchlistEventDocument]) -> int:
        """Insert alerts skipping any `(watchlist_id, dedupe_key)` already emitted."""
        inserted = 0
        for event in events:
            existing = await self._events.find_one(
                {"watchlist_id": event.watchlist_id, "dedupe_key": event.dedupe_key}
            )
            if existing is None:
                await self._events.insert_one(event.to_mongo())
                inserted += 1
        return inserted

    async def list_events_for_owner(
        self, watchlist_id: str, owner_user_id: str
    ) -> list[WatchlistEventDocument]:
        """List emitted alerts for an owner's watchlist newest first."""
        cursor = self._events.find(
            {"watchlist_id": watchlist_id, "owner_user_id": owner_user_id}
        ).sort([("created_at", DESCENDING), ("dedupe_key", ASCENDING)])
        rows = await cursor.to_list(length=200)
        return [WatchlistEventDocument.from_mongo(row) for row in rows]

    async def acknowledge_event(self, event_id: str, owner_user_id: str) -> bool:
        """Mark a watchlist event as acknowledged by its owner."""
        result = await self._events.update_one(
            {"_id": event_id, "owner_user_id": owner_user_id},
            {"$set": {"acknowledged": True}},
        )
        return bool(result.matched_count > 0)
