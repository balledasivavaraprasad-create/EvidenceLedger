import asyncio
import builtins
import hashlib
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from app.models.common import StrictModel

T = TypeVar("T")


class CacheStats(StrictModel):
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    invalidations: int = 0
    stampede_coalesced: int = 0
    size: int = 0


class _CacheEntry:
    __slots__ = ("value", "expires_at", "paper_ids", "owner_scope")

    def __init__(
        self,
        *,
        value: Any,
        expires_at: float,
        paper_ids: set[str],
        owner_scope: str,
    ) -> None:
        self.value = value
        self.expires_at = expires_at
        self.paper_ids = paper_ids
        self.owner_scope = owner_scope


class VersionedResearchCache:
    """Bounded, owner-scoped, versioned LRU cache with stampede coalescing & invalidation."""

    def __init__(
        self,
        *,
        max_size: int = 256,
        default_ttl_sec: float = 300.0,
        schema_version: str = "v1",
        policy_version: str = "2.0.0",
    ) -> None:
        self._max_size = max_size
        self._default_ttl_sec = default_ttl_sec
        self._schema_version = schema_version
        self._policy_version = policy_version
        self._store: OrderedDict[str, _CacheEntry] = OrderedDict()
        self._inflight: dict[str, asyncio.Future[Any]] = {}
        self.stats = CacheStats()

    def make_key(
        self,
        *,
        layer: str,
        owner_scope: str,
        parts: list[str],
        model_version: str = "default",
    ) -> str:
        raw = "|".join(
            [
                layer,
                owner_scope,
                self._schema_version,
                self._policy_version,
                model_version,
                *parts,
            ]
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, key: str, *, owner_scope: str) -> Any | None:
        entry = self._store.get(key)
        if entry is None:
            self.stats.misses += 1
            return None
        if entry.owner_scope != owner_scope:
            self.stats.misses += 1
            return None
        if time.monotonic() >= entry.expires_at:
            self._store.pop(key, None)
            self.stats.size = len(self._store)
            self.stats.misses += 1
            return None
        self._store.move_to_end(key)
        self.stats.hits += 1
        return entry.value

    def set(
        self,
        key: str,
        value: Any,
        *,
        owner_scope: str,
        paper_ids: builtins.set[str] | None = None,
        ttl_sec: float | None = None,
    ) -> None:
        if key in self._store:
            self._store.move_to_end(key)
        self._store[key] = _CacheEntry(
            value=value,
            expires_at=time.monotonic() + (ttl_sec or self._default_ttl_sec),
            paper_ids=set(paper_ids or ()),
            owner_scope=owner_scope,
        )
        while len(self._store) > self._max_size:
            self._store.popitem(last=False)
            self.stats.evictions += 1
        self.stats.size = len(self._store)

    async def get_or_compute(
        self,
        *,
        key: str,
        owner_scope: str,
        paper_ids: builtins.set[str] | None = None,
        ttl_sec: float | None = None,
        compute: Callable[[], Awaitable[T]],
    ) -> tuple[T, bool]:
        """Singleflight-protected cache lookup; returns `(value, cache_hit)`."""
        cached = self.get(key, owner_scope=owner_scope)
        if cached is not None:
            return cached, True

        inflight = self._inflight.get(key)
        if inflight is not None:
            self.stats.stampede_coalesced += 1
            val = await asyncio.shield(inflight)
            return val, True

        loop = asyncio.get_running_loop()
        fut: asyncio.Future[Any] = loop.create_future()
        self._inflight[key] = fut
        try:
            val = await compute()
            self.set(
                key,
                val,
                owner_scope=owner_scope,
                paper_ids=paper_ids,
                ttl_sec=ttl_sec,
            )
            if not fut.done():
                fut.set_result(val)
            return val, False
        except Exception as exc:
            if not fut.done():
                fut.set_exception(exc)
            raise
        finally:
            self._inflight.pop(key, None)

    def invalidate_paper(self, paper_id: str) -> int:
        """Invalidate all cached entries referencing a retracted, deleted, or updated paper."""
        victims = [k for k, v in self._store.items() if paper_id in v.paper_ids]
        for k in victims:
            self._store.pop(k, None)
        self.stats.invalidations += len(victims)
        self.stats.size = len(self._store)
        return len(victims)

    def invalidate_all(self) -> int:
        """Flush cache on security policy or embedding model version changes."""
        count = len(self._store)
        self._store.clear()
        self.stats.invalidations += count
        self.stats.size = 0
        return count


_RETRIEVAL_CACHE = VersionedResearchCache(max_size=256, default_ttl_sec=300.0)


def get_retrieval_cache() -> VersionedResearchCache:
    """Return shared bounded versioned retrieval cache."""
    return _RETRIEVAL_CACHE
