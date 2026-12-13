from typing import Any, Literal
from urllib.parse import quote

from app.core.config import Settings
from app.ingestion.providers.base import AsyncRateLimiter
from app.literature.models.records import OALocationRecord
from app.literature.providers.base import (
    AuthenticationError,
    InvalidResponseError,
    LiteratureProvider,
    ProviderCapability,
    ProviderNotFoundError,
    UnsupportedCapabilityError,
)
from app.literature.schemas.literature import NormalizedProviderPaper, SearchFilters
from app.models.paper import AuthorInfo, OpenAccessInfo, PaperIdentifiers, normalize_doi


class UnpaywallProvider(LiteratureProvider):
    """Unpaywall `/v2/{doi}` OA location resolver (search endpoint permanently retired)."""

    provider_id = "unpaywall"
    name = "Unpaywall"
    base_url = "https://api.unpaywall.org/v2"
    auth_method = "Registered email query parameter (required)"
    attribution = "Open-access availability & license metadata from Unpaywall"
    capabilities = frozenset({ProviderCapability.DOI_LOOKUP, ProviderCapability.OA_LOOKUP})

    def __init__(self, *, http, settings: Settings, rate_limiter: AsyncRateLimiter | None = None):
        super().__init__(
            http=http,
            settings=settings,
            rate_limiter=rate_limiter or AsyncRateLimiter(0.05),
        )

    @property
    def is_authenticated(self) -> bool:
        return bool(self._settings.unpaywall_email)

    async def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 20,
    ) -> list[NormalizedProviderPaper]:
        raise UnsupportedCapabilityError(
            "Unpaywall `/v2/search` was retired; use OpenAlex for discovery and "
            "Unpaywall for DOI OA resolution",
            provider=self.provider_id,
        )

    def _parse_response(self, data: dict[str, Any]) -> NormalizedProviderPaper:
        doi = normalize_doi(data.get("doi")) or "unknown"
        best = data.get("best_oa_location") or {}
        oa_locations: list[OALocationRecord] = []

        for loc in data.get("oa_locations") or []:
            loc_url = loc.get("url") or loc.get("url_for_pdf")
            if not loc_url:
                continue
            raw_host = str(loc.get("host_type") or "unknown").lower()
            host_type: Literal["publisher", "repository", "unknown"] = (
                "repository"
                if raw_host == "repository"
                else ("publisher" if raw_host == "publisher" else "unknown")
            )
            oa_locations.append(
                OALocationRecord(
                    url=str(loc_url),
                    pdf_url=loc.get("url_for_pdf"),
                    host_type=host_type,
                    version=loc.get("version"),
                    license=loc.get("license"),
                    source_provider=self.provider_id,
                )
            )

        best_url = best.get("url_for_pdf") or best.get("url")
        authors = [
            AuthorInfo(name=" ".join(p for p in [a.get("given"), a.get("family")] if p).strip())
            for a in (data.get("z_authors") or [])
            if isinstance(a, dict) and (a.get("given") or a.get("family"))
        ]

        return NormalizedProviderPaper(
            provider=self.provider_id,
            external_id=doi,
            identifiers=PaperIdentifiers(doi=doi),
            title=str(data.get("title") or doi).strip(),
            authors=authors,
            publication_year=data.get("year"),
            publication_date=data.get("published_date"),
            journal=data.get("journal_name"),
            publisher=data.get("publisher"),
            canonical_url=data.get("doi_url"),
            source_urls=[u for u in [data.get("doi_url"), best_url] if u],
            oa_status=OpenAccessInfo(
                is_oa=bool(data.get("is_oa", False)),
                oa_url=best_url,
                license=best.get("license"),
            ),
            oa_locations=oa_locations,
        )

    async def fetch_by_identifier(self, identifier: str) -> NormalizedProviderPaper:
        if not self._settings.unpaywall_email:
            raise AuthenticationError(
                "UNPAYWALL_EMAIL is not configured",
                provider=self.provider_id,
            )
        doi = normalize_doi(identifier)
        if not doi or "/" not in doi:
            raise ProviderNotFoundError(
                f"Unpaywall requires a valid DOI (got {identifier})",
                provider=self.provider_id,
            )
        url = f"{self.base_url}/{quote(doi, safe='/')}"
        res = await self._request("GET", url, params={"email": self._settings.unpaywall_email})
        try:
            data = res.json()
        except ValueError as exc:
            raise InvalidResponseError("Invalid Unpaywall JSON", provider=self.provider_id) from exc
        return self._parse_response(data)
