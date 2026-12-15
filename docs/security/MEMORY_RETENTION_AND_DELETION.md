# EvidenceLedger — Memory Retention and Deletion

## 1. Retention Controls

- Each user's `MemorySettingsDocument` defines `retention_days` (configurable `1` to `3650` days; default `180` days via `settings.memory_default_ttl_days`).
- Every persisted `MemoryRecordDocument` sets `expires_at = created_at + timedelta(days=retention_days)`, backed by a MongoDB TTL index (`IndexModel([("expires_at", ASCENDING)], expireAfterSeconds=0)`).

## 2. Cascade Deletion

- **Single Item Deletion (`DELETE /api/v1/memories/{memory_id}`):**
  1. `MemoryRepository.delete_memory(owner_user_id, memory_id)` hard-deletes the record from MongoDB (`find_one_and_delete`).
  2. If `mem0_id` is present, `MemoryOrchestrator` invokes `Mem0MemoryProvider.delete_memory(mem0_id=...)` to remove the corresponding Pinecone vector.
- **Full Memory Wipe (`DELETE /api/v1/memories`):**
  1. `MemoryRepository.clear_all_memories(owner_user_id)` hard-deletes all `memories` documents owned by the user.
  2. `MemoryOrchestrator` invokes `Mem0MemoryProvider.delete_all_user_memories(user_id=owner_user_id)` to clear all Mem0 vectors for that user.
- **Preference Supersession Cleanup:** When a preference with a matching `key` is superseded, its prior `mem0_id` is deleted from Mem0 so stale conflicting preferences do not reappear in semantic search.
