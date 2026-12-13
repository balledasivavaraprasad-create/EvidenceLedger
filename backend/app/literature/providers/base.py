import asyncio
import random
import re
import time
from abc import ABC, abstractmethod
from enum import StrEnum

import httpx

from app.core.config import Settings
from app.ingestion.providers.base import AsyncRateLimiter
from app.literature.schemas.literature import NormalizedProviderPaper, SearchFilters

_SENSITIVE_PARAM_RE = re.compile(r"([?&](?:api_key|key|token)=)([^&\s]+)", re.IGNORECASE)


def redact_secrets(text: str) -> str:
    """Scrub API key query parameters from exception strings before logging or returning."""
    return _SENSITIVE_PARAM_RE.sub(r"\1[REDACTED]", text)


class ProviderCapability(StrEnum):
    """Explicit capabilities advertised by a scholarly literature adapter."""

    SEARCH = "search"
    DOI_LOOKUP = "doi_lookup"
    IDENTIFIER_LOOKUP = "identifier_lookup"
    ABSTRACT = "abstract"
    FULLTEXT_XML = "fulltext_xml"
    OA_LOOKUP = "oa_lookup"
    CITATIONS_REFERENCES = "citations_references"
    BATCH_LOOKUP = "batch_lookup"


class ProviderError(Exception):
    """Base error with explicit failure classification for literature providers."""

    error_type: str = "provider_error"
    retryable: bool = False

    def __init__(self, message: str, *, provider: str = "unknown") -> None:
        self.provider = provider
        super().__init__(redact_secrets(message))


class AuthenticationError(ProviderError):
    error_type = "authentication_failure"


class RateLimitError(ProviderError):
    error_type = "rate_limiting"
    retryable = True


class ProviderTimeoutError(ProviderError):
    error_type = "network_timeout"
    retryable = True


class InvalidResponseError(ProviderError):
    error_type = "invalid_response"


class ProviderNotFoundError(ProviderError):
    error_type = "not_found"


class ProviderOutageError(ProviderError):
    error_type = "provider_outage"
    retryable = True


class PermissionRestrictionError(ProviderError):
    error_type = "permission_restriction"


class UnsupportedCapabilityError(ProviderError):
    error_type = "unsupported_capability"


class ParsingFailureError(ProviderError):
    error_type = "parsing_failure"


class CircuitBreaker:
    """Lightweight per-provider circuit breaker preventing repeated timeout cascades."""

    def __init__(self, *, failure_threshold: int = 5, reset_after_sec: float = 45.0) -> None:
        self.failure_threshold = failure_threshold
        self.reset_after_sec = reset_after_sec
        self.consecutive_failures = 0
        self.opened_until = 0.0
        self.last_error_type: str | None = None
        self.last_latency_ms: float | None = None

    def is_open(self) -> bool:
        if self.opened_until <= 0.0:
            return False
        if time.monotonic() >= self.opened_until:
            self.opened_until = 0.0
            self.consecutive_failures = 0
            return False
        return True

    def record_success(self, latency_ms: float) -> None:
        self.consecutive_failures = 0
        self.opened_until = 0.0
        self.last_error_type = None
        self.last_latency_ms = round(latency_ms, 2)

    def record_failure(self, error_type: str, latency_ms: float | None = None) -> None:
        self.consecutive_failures += 1
        self.last_error_type = error_type
        if latency_ms is not None:
            self.last_latency_ms = round(latency_ms, 2)
        if self.consecutive_failures >= self.failure_threshold:
            self.opened_until = time.monotonic() + self.reset_after_sec


class LiteratureProvider(ABC):
    """Shared async contract for all 7 scientific literature providers."""

    provider_id: str
    name: str
    base_url: str
    auth_method: str
    attribution: str
    capabilities: frozenset[ProviderCapability]

    def __init__(
        self,
        *,
        http: httpx.AsyncClient,
        settings: Settings,
        rate_limiter: AsyncRateLimiter | None = None,
    ) -> None:
        self._http = http
        self._settings = settings
        self._rate_limiter = rate_limiter or AsyncRateLimiter(0.0)
        self.circuit = CircuitBreaker()

    @property
    def is_authenticated(self) -> bool:
        return False

    @property
    def timeout_sec(self) -> float:
        return self._settings.literature_request_timeout

    async def _request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, str | int] | None = None,
        headers: dict[str, str] | None = None,
        json_body: dict[str, object] | None = None,
    ) -> httpx.Response:
        """Execute HTTP request with rate limiting, Retry-After, backoff & error mapping."""
        if self.circuit.is_open():
            raise ProviderOutageError(
                f"{self.name} circuit breaker is open due to repeated upstream failures",
                provider=self.provider_id,
            )

        max_retries = self._settings.literature_max_retries
        start = time.monotonic()

        for attempt in range(max_retries + 1):
            await self._rate_limiter.wait()
            try:
                response = await self._http.request(
                    method,
                    url,
                    params=params,
                    headers=headers,
                    json=json_body,
                    timeout=self.timeout_sec,
                    follow_redirects=False,
                )
            except httpx.TimeoutException as exc:
                if attempt < max_retries:
                    await asyncio.sleep((0.4 * (2**attempt)) + random.uniform(0.05, 0.25))  # noqa: S311
                    continue
                latency = (time.monotonic() - start) * 1000.0
                self.circuit.record_failure(ProviderTimeoutError.error_type, latency)
                raise ProviderTimeoutError(
                    f"{self.name} timed out after {self.timeout_sec}s",
                    provider=self.provider_id,
                ) from exc
            except httpx.HTTPError as exc:
                if attempt < max_retries:
                    await asyncio.sleep((0.4 * (2**attempt)) + random.uniform(0.05, 0.25))  # noqa: S311
                    continue
                latency = (time.monotonic() - start) * 1000.0
                self.circuit.record_failure(ProviderOutageError.error_type, latency)
                raise ProviderOutageError(
                    f"{self.name} transport failure: {type(exc).__name__}",
                    provider=self.provider_id,
                ) from exc

            latency = (time.monotonic() - start) * 1000.0

            if response.status_code in {401, 403}:
                self.circuit.record_failure(AuthenticationError.error_type, latency)
                raise AuthenticationError(
                    f"{self.name} rejected credentials ({response.status_code})",
                    provider=self.provider_id,
                )
            if response.status_code == 404:
                self.circuit.record_success(latency)
                raise ProviderNotFoundError(
                    f"Record not found in {self.name}",
                    provider=self.provider_id,
                )
            if response.status_code == 429:
                if attempt < max_retries:
                    retry_after = response.headers.get("retry-after")
                    try:
                        wait_s = (
                            min(10.0, float(retry_after)) if retry_after else 0.75 * (2**attempt)
                        )
                    except ValueError:
                        wait_s = 0.75 * (2**attempt)
                    await asyncio.sleep(wait_s + random.uniform(0.05, 0.3))  # noqa: S311
                    continue
                self.circuit.record_failure(RateLimitError.error_type, latency)
                raise RateLimitError(
                    f"{self.name} rate limit exceeded (429)",
                    provider=self.provider_id,
                )
            if response.status_code >= 500:
                if attempt < max_retries:
                    await asyncio.sleep((0.5 * (2**attempt)) + random.uniform(0.05, 0.25))  # noqa: S311
                    continue
                self.circuit.record_failure(ProviderOutageError.error_type, latency)
                raise ProviderOutageError(
                    f"{self.name} upstream outage ({response.status_code})",
                    provider=self.provider_id,
                )
            if response.status_code >= 400:
                raise InvalidResponseError(
                    f"{self.name} returned HTTP {response.status_code}",
                    provider=self.provider_id,
                )

            self.circuit.record_success(latency)
            return response

        raise ProviderOutageError(f"{self.name} exhausted retries", provider=self.provider_id)

    @abstractmethod
    async def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 20,
    ) -> list[NormalizedProviderPaper]:
        """Search scholarly records matching `query` and structured `filters`."""

    @abstractmethod
    async def fetch_by_identifier(self, identifier: str) -> NormalizedProviderPaper:
        """Fetch a single normalized paper record by provider-supported identifier."""

    async def health_check(self) -> bool:
        """Verify provider reachability without modifying state."""
        return not self.circuit.is_open()

    async def close(self) -> None:
        """Release any adapter-local resources (shared HTTP client closed by app lifespan)."""
        return None
