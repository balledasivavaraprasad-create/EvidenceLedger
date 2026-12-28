from typing import Any, Literal
from urllib.parse import quote

from app.core.config import Settings
from app.ingestion.providers.base import AsyncRateLimiter
from app.literature.providers.base import (
    InvalidResponseError,
    LiteratureProvider,
    ProviderCapability,
    ProviderNotFoundError,
)
from app.literature.schemas.literature import NormalizedProviderPaper, SearchFilters
from app.models.common import utc_now
from app.models.paper import AuthorInfo, PaperIdentifiers, RetractionStatus, normalize_doi


def _map_crossref_type(
    raw_type: str | None,
) -> Literal["journal", "conference", "preprint", "other"]:
    if raw_type == "journal-article":
        return "journal"
    if raw_type == "proceedings-article":
        return "conference"
    if raw_type == "posted-content":
        return "preprint"
    return "other"


class CrossrefProvider(LiteratureProvider):
    """Crossref REST API adapter (`https://api.crossref.org/works`) for DOI & metadata."""

    provider_id = "crossref"
    name = "Crossref"
    base_url = "https://api.crossref.org/works"
    auth_method = "Polite pool mailto & User-Agent"
    attribution = "Metadata sourced from Crossref REST API"
    capabilities = frozenset(
        {
            ProviderCapability.SEARCH,
            ProviderCapability.DOI_LOOKUP,
            ProviderCapability.CITATIONS_REFERENCES,
        }
    )

    def __init__(self, *, http, settings: Settings, rate_limiter: AsyncRateLimiter | None = None):
        super().__init__(
            http=http,
            settings=settings,
            rate_limiter=rate_limiter or AsyncRateLimiter(0.05),
        )

    @property
    def is_authenticated(self) -> bool:
        return bool(self._settings.crossref_mailto)

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self._settings.crossref_mailto:
            headers["User-Agent"] = f"EvidenceLedger/0.1 (mailto:{self._settings.crossref_mailto})"
        else:
            headers["User-Agent"] = "EvidenceLedger/0.1"
        return headers

    def _parse_item(self, msg: dict[str, Any]) -> NormalizedProviderPaper:
        doi = normalize_doi(msg.get("DOI"))
        titles = msg.get("title") or []
        title = str(titles[0]).strip() if titles else (doi or "Untitled Crossref Work")

        authors: list[AuthorInfo] = []
        for item in msg.get("author") or []:
            full = " ".join(
                part for part in [item.get("given"), item.get("family")] if part
            ).strip()
            if full:
                aff_list = item.get("affiliation") or []
                aff = (
                    aff_list[0].get("name") if aff_list and isinstance(aff_list[0], dict) else None
                )
                authors.append(AuthorInfo(name=full, orcid=item.get("ORCID"), affiliation=aff))

        year: int | None = None
        pub_date: str | None = None
        for key in ("published-online", "published-print", "issued"):
            parts = (msg.get(key) or {}).get("date-parts") or []
            if parts and isinstance(parts[0], list) and parts[0]:
                try:
                    candidate_year = int(parts[0][0])
                except (TypeError, ValueError):
                    continue
                if not 1 <= candidate_year <= 9999:
                    continue
                year = candidate_year
                date_parts = [str(year)]
                for index, value in enumerate(parts[0][1:3]):
                    try:
                        number = int(value)
                    except (TypeError, ValueError):
                        break
                    if not 1 <= number <= (12 if index == 0 else 31):
                        break
                    date_parts.append(str(number).zfill(2))
                pub_date = "-".join(date_parts)
                break

        updates = msg.get("update-to") or []
        retracted = any(
            "retract" in str(u.get("type", "")).lower()
            or "retract" in str(u.get("label", "")).lower()
            for u in updates
        )
        containers = msg.get("container-title") or []
        raw_abstract = msg.get("abstract")
        clean_abstract = (
            str(raw_abstract).replace("<jats:p>", "").replace("</jats:p>", "").strip()
            if raw_abstract
            else None
        )

        return NormalizedProviderPaper(
            provider=self.provider_id,
            external_id=doi or title,
            identifiers=PaperIdentifiers(doi=doi),
            title=title,
            abstract=clean_abstract,
            authors=authors,
            publication_year=year,
            publication_date=pub_date,
            journal=str(containers[0]) if containers else None,
            publisher=msg.get("publisher"),
            publication_type=_map_crossref_type(msg.get("type")),
            canonical_url=msg.get("URL"),
            source_urls=[msg["URL"]] if msg.get("URL") else [],
            retraction=RetractionStatus(
                is_retracted=retracted,
                notice_source="crossref" if retracted else None,
                checked_at=utc_now(),
            ),
            citation_count=msg.get("is-referenced-by-count"),
            reference_count=msg.get("references-count"),
        )

    async def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 20,
    ) -> list[NormalizedProviderPaper]:
        params: dict[str, str | int] = {
            "query": query.strip(),
            "rows": min(max(1, limit), 50),
        }
        if self._settings.crossref_mailto:
            params["mailto"] = self._settings.crossref_mailto
        filter_parts: list[str] = []
        if filters and filters.year_from:
            filter_parts.append(f"from-pub-date:{filters.year_from}")
        if filters and filters.year_to:
            filter_parts.append(f"until-pub-date:{filters.year_to}")
        if filter_parts:
            params["filter"] = ",".join(filter_parts)

        response = await self._request("GET", self.base_url, params=params, headers=self._headers())
        try:
            payload = response.json()
        except ValueError as exc:
            raise InvalidResponseError("Invalid Crossref JSON", provider=self.provider_id) from exc

        items = (payload.get("message") or {}).get("items") or []
        return [self._parse_item(item) for item in items]

    async def fetch_by_identifier(self, identifier: str) -> NormalizedProviderPaper:
        normalized = normalize_doi(identifier)
        if not normalized or "/" not in normalized:
            raise ProviderNotFoundError(
                f"Crossref requires a valid DOI (got {identifier})",
                provider=self.provider_id,
            )
        params: dict[str, str | int] = {}
        if self._settings.crossref_mailto:
            params["mailto"] = self._settings.crossref_mailto
        url = f"{self.base_url}/{quote(normalized, safe='/')}"
        response = await self._request("GET", url, params=params, headers=self._headers())
        try:
            msg = response.json().get("message") or {}
        except ValueError as exc:
            raise InvalidResponseError(
                "Invalid Crossref work JSON", provider=self.provider_id
            ) from exc
        return self._parse_item(msg)

    async def health_check(self) -> bool:
        if self.circuit.is_open():
            return False
        try:
            await self._request("GET", self.base_url, params={"rows": 1}, headers=self._headers())
            return True
        except Exception:
            return False
