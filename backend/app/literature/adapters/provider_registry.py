from typing import Literal

import httpx

from app.core.config import Settings
from app.literature.providers.base import LiteratureProvider, ProviderCapability
from app.literature.providers.crossref import CrossrefProvider
from app.literature.providers.europe_pmc import EuropePMCProvider
from app.literature.providers.openalex import OpenAlexProvider
from app.literature.providers.pmc import PMCProvider
from app.literature.providers.pubmed import PubMedProvider
from app.literature.providers.semantic_scholar import SemanticScholarProvider
from app.literature.providers.unpaywall import UnpaywallProvider
from app.literature.schemas.literature import ProviderStatusItem


class LiteratureProviderRegistry:
    """Central registry of all 7 scientific literature source adapters."""

    def __init__(self, *, http: httpx.AsyncClient, settings: Settings) -> None:
        self._settings = settings
        self._enabled_flags: dict[str, bool] = {
            "openalex": settings.enable_openalex,
            "crossref": settings.enable_crossref,
            "pubmed": settings.enable_pubmed,
            "europe_pmc": settings.enable_europe_pmc,
            "pmc": settings.enable_pmc,
            "unpaywall": settings.enable_unpaywall,
            "semantic_scholar": settings.enable_semantic_scholar,
        }
        self._providers: dict[str, LiteratureProvider] = {
            "openalex": OpenAlexProvider(http=http, settings=settings),
            "crossref": CrossrefProvider(http=http, settings=settings),
            "pubmed": PubMedProvider(http=http, settings=settings),
            "europe_pmc": EuropePMCProvider(http=http, settings=settings),
            "pmc": PMCProvider(http=http, settings=settings),
            "unpaywall": UnpaywallProvider(http=http, settings=settings),
            "semantic_scholar": SemanticScholarProvider(http=http, settings=settings),
        }

    def is_enabled(self, provider_id: str) -> bool:
        return self._enabled_flags.get(provider_id, False)

    def get(self, provider_id: str) -> LiteratureProvider | None:
        if not self.is_enabled(provider_id):
            return None
        return self._providers.get(provider_id)

    def list_enabled(
        self,
        *,
        capability: ProviderCapability | None = None,
        names: list[str] | None = None,
    ) -> list[LiteratureProvider]:
        requested = {n.strip().lower() for n in names if n.strip()} if names else None
        selected: list[LiteratureProvider] = []
        for pid, provider in self._providers.items():
            if not self.is_enabled(pid):
                continue
            if requested is not None and pid not in requested:
                continue
            if capability is not None and capability not in provider.capabilities:
                continue
            selected.append(provider)
        return selected

    def list_statuses(self) -> list[ProviderStatusItem]:
        """Return operational metadata and circuit health without leaking credentials."""
        items: list[ProviderStatusItem] = []
        for pid, provider in self._providers.items():
            enabled = self.is_enabled(pid)
            status_val: Literal["healthy", "degraded", "unhealthy", "disabled", "circuit_open"]
            if not enabled:
                status_val = "disabled"
            elif provider.circuit.is_open():
                status_val = "circuit_open"
            elif provider.circuit.consecutive_failures > 0:
                status_val = "degraded"
            else:
                status_val = "healthy"

            items.append(
                ProviderStatusItem(
                    provider_id=pid,
                    name=provider.name,
                    base_url=provider.base_url,
                    enabled=enabled,
                    authenticated=provider.is_authenticated,
                    auth_method=provider.auth_method,
                    capabilities=sorted(str(c) for c in provider.capabilities),
                    attribution=provider.attribution,
                    status=status_val,
                    consecutive_failures=provider.circuit.consecutive_failures,
                    last_latency_ms=provider.circuit.last_latency_ms,
                    last_error_type=provider.circuit.last_error_type,
                )
            )
        return items

    async def close_all(self) -> None:
        for provider in self._providers.values():
            await provider.close()
