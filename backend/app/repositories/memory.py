from datetime import timedelta

from pymongo import DESCENDING, ReturnDocument

from app.core.db import MongoDatabaseType
from app.models.common import utc_now
from app.models.memory import (
    MemoryCategory,
    MemoryRecordDocument,
    MemorySettingsDocument,
)


class MemoryRepository:
    """Authoritative MongoDB repository for governed user memory and settings."""

    def __init__(self, db: MongoDatabaseType) -> None:
        self._memories = db["memories"]
        self._settings = db["memory_settings"]

    async def get_settings(
        self, owner_user_id: str, default_ttl_days: int = 180
    ) -> MemorySettingsDocument:
        """Fetch user memory settings or return sensible defaults without forcing a write."""
        raw = await self._settings.find_one({"owner_user_id": owner_user_id})
        if raw is not None:
            return MemorySettingsDocument.from_mongo(raw)
        return MemorySettingsDocument(
            owner_user_id=owner_user_id,
            retention_days=default_ttl_days,
        )

    async def upsert_settings(
        self,
        owner_user_id: str,
        *,
        memory_enabled: bool | None = None,
        allow_research_continuity: bool | None = None,
        allow_preference_memory: bool | None = None,
        allow_saved_notes: bool | None = None,
        retention_days: int | None = None,
        default_ttl_days: int = 180,
    ) -> MemorySettingsDocument:
        """Create or update user memory governance settings."""
        existing = await self.get_settings(owner_user_id, default_ttl_days=default_ttl_days)
        now = utc_now()
        updated = existing.model_copy(
            update={
                "memory_enabled": (
                    memory_enabled if memory_enabled is not None else existing.memory_enabled
                ),
                "allow_research_continuity": (
                    allow_research_continuity
                    if allow_research_continuity is not None
                    else existing.allow_research_continuity
                ),
                "allow_preference_memory": (
                    allow_preference_memory
                    if allow_preference_memory is not None
                    else existing.allow_preference_memory
                ),
                "allow_saved_notes": (
                    allow_saved_notes
                    if allow_saved_notes is not None
                    else existing.allow_saved_notes
                ),
                "retention_days": (
                    retention_days if retention_days is not None else existing.retention_days
                ),
                "updated_at": now,
            }
        )
        await self._settings.update_one(
            {"owner_user_id": owner_user_id},
            {"$set": updated.to_mongo()},
            upsert=True,
        )
        return updated

    async def create_memory(
        self,
        record: MemoryRecordDocument,
        *,
        retention_days: int = 180,
    ) -> tuple[MemoryRecordDocument, list[str]]:
        """Persist a new memory record and deterministically supersede matching active keys.

        Returns `(created_record, superseded_mem0_ids)` so the caller can remove superseded
        vectors from Mem0 without leaving stale conflicting preferences behind.
        """
        now = utc_now()
        expires_at = record.expires_at or (now + timedelta(days=retention_days))
        to_insert = record.model_copy(
            update={
                "created_at": record.created_at or now,
                "updated_at": now,
                "expires_at": expires_at,
            }
        )
        superseded_mem0_ids: list[str] = []
        if to_insert.key:
            cursor = self._memories.find(
                {
                    "owner_user_id": to_insert.owner_user_id,
                    "category": to_insert.category,
                    "key": to_insert.key,
                    "status": "active",
                }
            )
            async for old_raw in cursor:
                old_doc = MemoryRecordDocument.from_mongo(old_raw)
                if old_doc.mem0_id:
                    superseded_mem0_ids.append(old_doc.mem0_id)
            await self._memories.update_many(
                {
                    "owner_user_id": to_insert.owner_user_id,
                    "category": to_insert.category,
                    "key": to_insert.key,
                    "status": "active",
                },
                {
                    "$set": {
                        "status": "superseded",
                        "superseded_by": to_insert.memory_id,
                        "updated_at": now,
                    }
                },
            )
        await self._memories.insert_one(to_insert.to_mongo())
        return to_insert, superseded_mem0_ids

    async def set_mem0_id(self, owner_user_id: str, memory_id: str, mem0_id: str) -> None:
        """Bind the external Mem0 vector ID onto the authoritative MongoDB record."""
        await self._memories.update_one(
            {"owner_user_id": owner_user_id, "memory_id": memory_id},
            {"$set": {"mem0_id": mem0_id, "updated_at": utc_now()}},
        )

    async def get_memory(self, owner_user_id: str, memory_id: str) -> MemoryRecordDocument | None:
        """Fetch a single memory owned by `owner_user_id`."""
        raw = await self._memories.find_one(
            {"owner_user_id": owner_user_id, "memory_id": memory_id}
        )
        if raw is None:
            return None
        return MemoryRecordDocument.from_mongo(raw)

    async def list_memories(
        self,
        owner_user_id: str,
        *,
        category: MemoryCategory | None = None,
        include_superseded: bool = False,
        limit: int = 50,
    ) -> list[MemoryRecordDocument]:
        """List active (or all non-deleted) memories for a user."""
        query: dict[str, object] = {"owner_user_id": owner_user_id}
        if category is not None:
            query["category"] = category
        if not include_superseded:
            query["status"] = "active"
        else:
            query["status"] = {"$ne": "deleted"}
        cursor = self._memories.find(query).sort("updated_at", DESCENDING).limit(limit)
        results: list[MemoryRecordDocument] = []
        async for raw in cursor:
            results.append(MemoryRecordDocument.from_mongo(raw))
        return results

    async def update_memory(
        self,
        owner_user_id: str,
        memory_id: str,
        *,
        content: str,
        sanitized_content: str,
        key: str | None = None,
        pii_redacted: bool = False,
        redaction_count: int = 0,
    ) -> MemoryRecordDocument | None:
        """Update an active memory item owned by `owner_user_id`."""
        update_fields: dict[str, object] = {
            "content": content,
            "sanitized_content": sanitized_content,
            "pii_redacted": pii_redacted,
            "redaction_count": redaction_count,
            "updated_at": utc_now(),
        }
        if key is not None:
            update_fields["key"] = key
        raw = await self._memories.find_one_and_update(
            {"owner_user_id": owner_user_id, "memory_id": memory_id, "status": "active"},
            {"$set": update_fields},
            return_document=ReturnDocument.AFTER,
        )
        if raw is None:
            return None
        return MemoryRecordDocument.from_mongo(raw)

    async def delete_memory(
        self, owner_user_id: str, memory_id: str
    ) -> MemoryRecordDocument | None:
        """Hard-delete a user memory from MongoDB and return the deleted document."""
        raw = await self._memories.find_one_and_delete(
            {"owner_user_id": owner_user_id, "memory_id": memory_id}
        )
        if raw is None:
            return None
        return MemoryRecordDocument.from_mongo(raw)

    async def clear_all_memories(self, owner_user_id: str) -> list[MemoryRecordDocument]:
        """Hard-delete all memories owned by `owner_user_id` and return removed docs."""
        cursor = self._memories.find({"owner_user_id": owner_user_id})
        deleted_docs: list[MemoryRecordDocument] = []
        async for raw in cursor:
            deleted_docs.append(MemoryRecordDocument.from_mongo(raw))
        if deleted_docs:
            await self._memories.delete_many({"owner_user_id": owner_user_id})
        return deleted_docs

    async def find_relevant_fallback(
        self,
        owner_user_id: str,
        *,
        query: str,
        categories: list[MemoryCategory] | None = None,
        limit: int = 5,
    ) -> list[MemoryRecordDocument]:
        """Deterministic MongoDB lexical fallback when Mem0 semantic search is unavailable."""
        mongo_filter: dict[str, object] = {
            "owner_user_id": owner_user_id,
            "status": "active",
        }
        if categories:
            mongo_filter["category"] = {"$in": categories}
        cursor = self._memories.find(mongo_filter).sort("updated_at", DESCENDING).limit(50)
        candidates: list[MemoryRecordDocument] = []
        async for raw in cursor:
            candidates.append(MemoryRecordDocument.from_mongo(raw))

        tokens = {t.lower() for t in query.split() if len(t) >= 3}
        if not tokens:
            return candidates[:limit]

        scored: list[tuple[int, MemoryRecordDocument]] = []
        for doc in candidates:
            haystack = f"{doc.key or ''} {doc.sanitized_content}".lower()
            overlap = sum(1 for tok in tokens if tok in haystack)
            # Always include personal_preferences with a small baseline tie-breaker
            if doc.category == "personal_preferences":
                overlap += 1
            if overlap > 0:
                scored.append((overlap, doc))
        scored.sort(key=lambda pair: (pair[0], pair[1].updated_at), reverse=True)
        return [doc for _, doc in scored[:limit]]
