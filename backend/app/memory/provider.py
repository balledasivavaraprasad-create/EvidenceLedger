import asyncio
import logging
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from app.core.config import Settings

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class MemorySearchHit:
    """Normalized semantic memory hit returned by a MemoryProvider."""

    memory_id: str | None
    mem0_id: str | None
    content: str
    category: str | None = None
    score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


class MemoryProvider(Protocol):
    """Protocol abstracting external semantic memory providers such as Mem0."""

    @property
    def name(self) -> str: ...

    @property
    def is_enabled(self) -> bool: ...

    async def add_memory(
        self,
        *,
        user_id: str,
        content: str,
        memory_id: str,
        category: str,
        metadata: dict[str, Any] | None = None,
    ) -> str | None: ...

    async def search_memories(
        self,
        *,
        user_id: str,
        query: str,
        limit: int = 5,
        categories: list[str] | None = None,
    ) -> list[MemorySearchHit]: ...

    async def update_memory(self, *, mem0_id: str, content: str) -> bool: ...

    async def delete_memory(self, *, mem0_id: str) -> bool: ...

    async def delete_all_user_memories(self, *, user_id: str) -> bool: ...

    async def warmup(self) -> bool: ...


class NullMemoryProvider:
    """Graceful no-op provider used when Mem0 is disabled or unconfigured."""

    @property
    def name(self) -> str:
        return "disabled"

    @property
    def is_enabled(self) -> bool:
        return False

    async def add_memory(
        self,
        *,
        user_id: str,
        content: str,
        memory_id: str,
        category: str,
        metadata: dict[str, Any] | None = None,
    ) -> str | None:
        return None

    async def search_memories(
        self,
        *,
        user_id: str,
        query: str,
        limit: int = 5,
        categories: list[str] | None = None,
    ) -> list[MemorySearchHit]:
        return []

    async def update_memory(self, *, mem0_id: str, content: str) -> bool:
        return False

    async def delete_memory(self, *, mem0_id: str) -> bool:
        return False

    async def delete_all_user_memories(self, *, user_id: str) -> bool:
        return True

    async def warmup(self) -> bool:
        return False


class Mem0MemoryProvider:
    """Mem0-backed personal memory provider reusing Gemini embeddings and Pinecone."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client: Any | None = None
        self._init_failed = False

    @property
    def name(self) -> str:
        return "mem0"

    @property
    def is_enabled(self) -> bool:
        return bool(
            self._settings.enable_memory
            and self._settings.enable_mem0
            and not self._init_failed
            and self._settings.gemini_api_key
            and self._settings.pinecone_api_key
        )

    def _build_config(self) -> dict[str, Any]:
        history_path = Path(self._settings.mem0_history_db_path)
        history_path.parent.mkdir(parents=True, exist_ok=True)
        embed_model = self._settings.embedding_model
        if not embed_model.startswith("models/"):
            embed_model = f"models/{embed_model}"
        return {
            "version": "v1.1",
            "history_db_path": str(history_path),
            "vector_store": {
                "provider": "pinecone",
                "config": {
                    "collection_name": self._settings.pinecone_dense_index,
                    "embedding_model_dims": self._settings.embedding_dimension,
                    "api_key": self._settings.pinecone_api_key,
                    "namespace": self._settings.mem0_pinecone_namespace,
                },
            },
            "embedder": {
                "provider": "gemini",
                "config": {
                    "model": embed_model,
                    "embedding_dims": self._settings.embedding_dimension,
                    "api_key": self._settings.gemini_api_key,
                },
            },
            "llm": {
                "provider": "gemini",
                "config": {
                    "model": self._settings.gemini_model,
                    "api_key": self._settings.gemini_api_key,
                },
            },
        }

    def _get_client(self) -> Any | None:
        if not self.is_enabled:
            return None
        if self._client is not None:
            return self._client
        try:
            os.environ.setdefault("MEM0_TELEMETRY", "false")
            from mem0 import Memory

            self._client = Memory.from_config(self._build_config())
            return self._client
        except Exception as exc:  # noqa: BLE001
            self._init_failed = True
            _LOGGER.warning("Mem0 initialization failed; falling back to MongoDB: %s", exc)
            return None

    async def warmup(self) -> bool:
        if not self.is_enabled:
            return False
        client = await asyncio.to_thread(self._get_client)
        return client is not None

    async def add_memory(
        self,
        *,
        user_id: str,
        content: str,
        memory_id: str,
        category: str,
        metadata: dict[str, Any] | None = None,
    ) -> str | None:
        client = await asyncio.to_thread(self._get_client)
        if client is None:
            return None
        payload_meta = {
            **(metadata or {}),
            "memory_id": memory_id,
            "category": category,
            "owner_user_id": user_id,
        }
        try:
            res = await asyncio.wait_for(
                asyncio.to_thread(
                    client.add,
                    content,
                    user_id=user_id,
                    metadata=payload_meta,
                    infer=False,
                ),
                timeout=self._settings.memory_write_timeout_sec,
            )
            results = res.get("results", []) if isinstance(res, dict) else []
            if results and isinstance(results[0], dict):
                mem0_id = results[0].get("id")
                return str(mem0_id) if mem0_id else None
        except Exception as exc:  # noqa: BLE001
            _LOGGER.warning("Mem0 add_memory failed cleanly: %s", type(exc).__name__)
        return None

    async def search_memories(
        self,
        *,
        user_id: str,
        query: str,
        limit: int = 5,
        categories: list[str] | None = None,
    ) -> list[MemorySearchHit]:
        client = await asyncio.to_thread(self._get_client)
        if client is None:
            return []
        try:
            res = await asyncio.wait_for(
                asyncio.to_thread(
                    client.search,
                    query,
                    top_k=max(limit * 2, limit),
                    filters={"user_id": user_id},
                ),
                timeout=self._settings.memory_provider_timeout_sec,
            )
        except Exception as exc:  # noqa: BLE001
            _LOGGER.warning("Mem0 search_memories failed cleanly: %s", type(exc).__name__)
            return []

        raw_items = res.get("results", []) if isinstance(res, dict) else []
        hits: list[MemorySearchHit] = []
        allowed_cats = set(categories) if categories else None
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
            owner = meta.get("owner_user_id")
            if owner and owner != user_id:
                continue
            category = meta.get("category")
            if allowed_cats is not None and category not in allowed_cats:
                continue
            text = str(item.get("memory") or item.get("data") or "").strip()
            if not text:
                continue
            hits.append(
                MemorySearchHit(
                    memory_id=str(meta["memory_id"]) if meta.get("memory_id") else None,
                    mem0_id=str(item["id"]) if item.get("id") else None,
                    content=text,
                    category=str(category) if category else None,
                    score=float(item.get("score") or 0.0),
                    metadata=meta,
                )
            )
            if len(hits) >= limit:
                break
        return hits

    async def update_memory(self, *, mem0_id: str, content: str) -> bool:
        client = await asyncio.to_thread(self._get_client)
        if client is None or not mem0_id:
            return False
        try:
            await asyncio.wait_for(
                asyncio.to_thread(client.update, mem0_id, text=content),
                timeout=self._settings.memory_write_timeout_sec,
            )
            return True
        except Exception as exc:  # noqa: BLE001
            _LOGGER.warning("Mem0 update_memory failed cleanly: %s", type(exc).__name__)
            return False

    async def delete_memory(self, *, mem0_id: str) -> bool:
        client = await asyncio.to_thread(self._get_client)
        if client is None or not mem0_id:
            return False
        try:
            await asyncio.wait_for(
                asyncio.to_thread(client.delete, mem0_id),
                timeout=self._settings.memory_write_timeout_sec,
            )
            return True
        except Exception as exc:  # noqa: BLE001
            _LOGGER.warning("Mem0 delete_memory failed cleanly: %s", type(exc).__name__)
            return False

    async def delete_all_user_memories(self, *, user_id: str) -> bool:
        client = await asyncio.to_thread(self._get_client)
        if client is None:
            return True
        try:
            await asyncio.wait_for(
                asyncio.to_thread(client.delete_all, user_id=user_id),
                timeout=self._settings.memory_write_timeout_sec,
            )
            return True
        except Exception as exc:  # noqa: BLE001
            _LOGGER.warning("Mem0 delete_all_user_memories failed cleanly: %s", type(exc).__name__)
            return False


@lru_cache(maxsize=4)
def _cached_mem0_provider(
    pinecone_index: str,
    embedding_model: str,
    embedding_dimension: int,
    gemini_model: str,
    mem0_namespace: str,
    history_db_path: str,
    timeout_sec: float,
    write_timeout_sec: float,
    gemini_api_key: str,
    pinecone_api_key: str,
) -> Mem0MemoryProvider:
    settings = Settings(
        enable_memory=True,
        enable_mem0=True,
        pinecone_dense_index=pinecone_index,
        embedding_model=embedding_model,
        embedding_dimension=embedding_dimension,
        gemini_model=gemini_model,
        mem0_pinecone_namespace=mem0_namespace,
        mem0_history_db_path=history_db_path,
        memory_provider_timeout_sec=timeout_sec,
        memory_write_timeout_sec=write_timeout_sec,
        gemini_api_key=gemini_api_key,
        pinecone_api_key=pinecone_api_key,
    )
    return Mem0MemoryProvider(settings)


def build_memory_provider(settings: Settings) -> MemoryProvider:
    """Construct the configured MemoryProvider, defaulting to graceful disabled fallback."""
    if not settings.enable_memory or not settings.enable_mem0:
        return NullMemoryProvider()
    if not settings.gemini_api_key or not settings.pinecone_api_key:
        return NullMemoryProvider()
    return _cached_mem0_provider(
        settings.pinecone_dense_index,
        settings.embedding_model,
        settings.embedding_dimension,
        settings.gemini_model,
        settings.mem0_pinecone_namespace,
        settings.mem0_history_db_path,
        settings.memory_provider_timeout_sec,
        settings.memory_write_timeout_sec,
        settings.gemini_api_key,
        settings.pinecone_api_key,
    )
