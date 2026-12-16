from datetime import datetime
from typing import Any, cast

import pytest

from app.core.config import Settings
from app.memory.provider import Mem0MemoryProvider, NullMemoryProvider, build_memory_provider
from app.models.memory import MemoryRecordDocument
from app.repositories.memory import MemoryRepository


class _FakeCursor:
    def __init__(self, docs: list[dict[str, Any]]) -> None:
        self._docs = list(docs)
        self._idx = 0

    def sort(self, key: str, direction: int) -> "_FakeCursor":
        reverse = direction < 0
        self._docs.sort(key=lambda d: d.get(key) or datetime.min, reverse=reverse)
        return self

    def limit(self, n: int) -> "_FakeCursor":
        self._docs = self._docs[:n]
        return self

    def __aiter__(self) -> "_FakeCursor":
        self._idx = 0
        return self

    async def __anext__(self) -> dict[str, Any]:
        if self._idx >= len(self._docs):
            raise StopAsyncIteration
        item = self._docs[self._idx]
        self._idx += 1
        return item


class _FakeCollection:
    def __init__(self) -> None:
        self.docs: list[dict[str, Any]] = []

    @staticmethod
    def _matches(doc: dict[str, Any], filt: dict[str, Any]) -> bool:
        for k, v in filt.items():
            val = doc.get(k)
            if isinstance(v, dict):
                if "$in" in v and val not in v["$in"]:
                    return False
                if "$ne" in v and val == v["$ne"]:
                    return False
            elif val != v:
                return False
        return True

    async def find_one(self, filt: dict[str, Any]) -> dict[str, Any] | None:
        for doc in self.docs:
            if self._matches(doc, filt):
                return dict(doc)
        return None

    def find(self, filt: dict[str, Any]) -> _FakeCursor:
        matched = [dict(d) for d in self.docs if self._matches(d, filt)]
        return _FakeCursor(matched)

    async def insert_one(self, doc: dict[str, Any]) -> None:
        self.docs.append(dict(doc))

    async def update_one(
        self, filt: dict[str, Any], update: dict[str, Any], upsert: bool = False
    ) -> None:
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, filt):
                if "$set" in update:
                    self.docs[idx] = {**doc, **update["$set"]}
                return
        if upsert:
            new_doc = dict(filt)
            if "$set" in update:
                new_doc.update(update["$set"])
            self.docs.append(new_doc)

    async def update_many(self, filt: dict[str, Any], update: dict[str, Any]) -> None:
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, filt) and "$set" in update:
                self.docs[idx] = {**doc, **update["$set"]}

    async def find_one_and_update(
        self, filt: dict[str, Any], update: dict[str, Any], return_document: Any = None
    ) -> dict[str, Any] | None:
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, filt):
                if "$set" in update:
                    self.docs[idx] = {**doc, **update["$set"]}
                return dict(self.docs[idx])
        return None

    async def find_one_and_delete(self, filt: dict[str, Any]) -> dict[str, Any] | None:
        for idx, doc in enumerate(self.docs):
            if self._matches(doc, filt):
                return self.docs.pop(idx)
        return None

    async def delete_many(self, filt: dict[str, Any]) -> None:
        self.docs = [d for d in self.docs if not self._matches(d, filt)]


class _FakeDB:
    def __init__(self) -> None:
        self.cols: dict[str, _FakeCollection] = {
            "memories": _FakeCollection(),
            "memory_settings": _FakeCollection(),
        }

    def __getitem__(self, name: str) -> _FakeCollection:
        return self.cols.setdefault(name, _FakeCollection())


def test_build_memory_provider_respects_flags_and_gemini_pinecone_config() -> None:
    disabled_settings = Settings(enable_memory=False)
    assert isinstance(build_memory_provider(disabled_settings), NullMemoryProvider)

    missing_keys = Settings(enable_memory=True, enable_mem0=True, gemini_api_key=None)
    assert isinstance(build_memory_provider(missing_keys), NullMemoryProvider)

    enabled = Settings(
        enable_memory=True,
        enable_mem0=True,
        gemini_api_key="synthetic-gemini-key",
        pinecone_api_key="synthetic-pinecone-key",
    )
    provider = build_memory_provider(enabled)
    assert isinstance(provider, Mem0MemoryProvider)
    cfg = provider._build_config()
    assert cfg["vector_store"]["provider"] == "pinecone"
    assert cfg["vector_store"]["config"]["namespace"] == "mem0-personal-memory"
    assert cfg["vector_store"]["config"]["embedding_model_dims"] == 768
    assert cfg["embedder"]["provider"] == "gemini"
    assert cfg["llm"]["provider"] == "gemini"


@pytest.mark.asyncio
async def test_mem0_provider_degrades_gracefully_on_backend_failure() -> None:
    settings = Settings(
        enable_memory=True,
        enable_mem0=True,
        gemini_api_key="synthetic-gemini-key",
        pinecone_api_key="synthetic-pinecone-key",
    )
    provider = Mem0MemoryProvider(settings)

    class _BrokenClient:
        def search(self, *args: Any, **kwargs: Any) -> Any:
            raise RuntimeError("pinecone unreachable")

        def add(self, *args: Any, **kwargs: Any) -> Any:
            raise RuntimeError("gemini timeout")

    provider._client = _BrokenClient()
    hits = await provider.search_memories(user_id="user-1", query="FP8 throughput")
    assert hits == []
    added = await provider.add_memory(
        user_id="user-1",
        content="Prefer TPOT p50",
        memory_id="mem-1",
        category="personal_preferences",
    )
    assert added is None


@pytest.mark.asyncio
async def test_mem0_provider_uses_v2_filters_and_top_k() -> None:
    settings = Settings(
        enable_memory=True,
        enable_mem0=True,
        gemini_api_key="synthetic-gemini-key",
        pinecone_api_key="synthetic-pinecone-key",
    )
    provider = Mem0MemoryProvider(settings)
    recorded_calls: list[dict[str, Any]] = []

    class _FakeMem0Client:
        def search(self, query: str, **kwargs: Any) -> dict[str, Any]:
            recorded_calls.append({"query": query, **kwargs})
            return {
                "results": [
                    {
                        "id": "m0-1",
                        "memory": "Prefer TPOT p50",
                        "score": 0.91,
                        "metadata": {
                            "memory_id": "mem-1",
                            "category": "personal_preferences",
                            "owner_user_id": "user-1",
                        },
                    }
                ]
            }

    provider._client = _FakeMem0Client()
    hits = await provider.search_memories(user_id="user-1", query="preferred metric", limit=3)
    assert len(hits) == 1
    assert hits[0].memory_id == "mem-1"
    assert recorded_calls[0]["filters"] == {"user_id": "user-1"}
    assert recorded_calls[0]["top_k"] == 6
    assert "user_id" not in recorded_calls[0]


@pytest.mark.asyncio
async def test_memory_repository_supersession_and_user_isolation() -> None:
    db = _FakeDB()
    repo = MemoryRepository(cast(Any, db))

    m1 = MemoryRecordDocument(
        memory_id="mem-1",
        owner_user_id="user-a",
        category="personal_preferences",
        key="preferred_metric",
        content="Prefer TTFT p95",
        sanitized_content="Prefer TTFT p95",
        mem0_id="vec-1",
    )
    created1, superseded1 = await repo.create_memory(m1)
    assert created1.status == "active"
    assert superseded1 == []

    m2 = MemoryRecordDocument(
        memory_id="mem-2",
        owner_user_id="user-a",
        category="personal_preferences",
        key="preferred_metric",
        content="Prefer TPOT p50",
        sanitized_content="Prefer TPOT p50",
    )
    created2, superseded2 = await repo.create_memory(m2)
    assert created2.status == "active"
    assert superseded2 == ["vec-1"]

    active_a = await repo.list_memories("user-a")
    assert [m.memory_id for m in active_a] == ["mem-2"]
    all_a = await repo.list_memories("user-a", include_superseded=True)
    assert len(all_a) == 2
    old_doc = await repo.get_memory("user-a", "mem-1")
    assert old_doc is not None and old_doc.status == "superseded"
    assert old_doc.superseded_by == "mem-2"

    # Cross-user isolation: user-b cannot read or delete user-a's memory
    assert await repo.get_memory("user-b", "mem-2") is None
    assert await repo.delete_memory("user-b", "mem-2") is None
    assert await repo.get_memory("user-a", "mem-2") is not None
