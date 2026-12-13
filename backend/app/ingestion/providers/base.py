import asyncio
import time
from typing import Literal

from pydantic import Field

from app.models.common import StrictModel
from app.models.paper import AuthorInfo, OpenAccessInfo, PaperIdentifiers, RetractionStatus


class PaperNotFoundError(Exception):
    """Raised when no scholarly provider can resolve the given identifier."""


class ProviderUnavailableError(Exception):
    """Raised when an upstream scholarly API times out or returns 5xx/429."""


class AsyncRateLimiter:
    """Coroutine-safe minimum-interval rate limiter using monotonic wall time."""

    def __init__(self, min_interval_sec: float) -> None:
        self._min_interval = max(0.0, min_interval_sec)
        self._lock = asyncio.Lock()
        self._last_call = 0.0

    async def wait(self) -> None:
        """Sleep until `min_interval_sec` has elapsed since the previous acquisition."""
        if self._min_interval <= 0.0:
            return
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_call
            if self._last_call > 0.0 and elapsed < self._min_interval:
                await asyncio.sleep(self._min_interval - elapsed)
            self._last_call = time.monotonic()


class ProviderMetadata(StrictModel):
    """Normalized metadata snapshot returned by an academic registry provider."""

    identifiers: PaperIdentifiers
    title: str = Field(min_length=1)
    abstract: str | None = None
    authors: list[AuthorInfo] = Field(default_factory=list)
    year: int | None = None
    venue: str | None = None
    publication_type: Literal["journal", "conference", "preprint", "other"] = "other"
    source_urls: list[str] = Field(default_factory=list)
    retraction: RetractionStatus = Field(default_factory=RetractionStatus)
    oa_status: OpenAccessInfo = Field(default_factory=OpenAccessInfo)
