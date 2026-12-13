from typing import Any
from urllib.parse import quote

from app.core.config import Settings
from app.ingestion.providers.base import AsyncRateLimiter
from app.literature.models.records import OALocationRecord
from app.literature.providers.base import (
    InvalidResponseError,
    LiteratureProvider,
    ProviderCapability,
    ProviderNotFoundError,
)
from app.literature.schemas.literature import NormalizedProviderPaper, SearchFilters
from app.models.paper import AuthorInfo, OpenAccessInfo, PaperIdentifiers, normalize_doi

_S2_FIELDS = (
    "paperId,externalIds,url,title,abstract,venue,publicationVenue,year,"
    "publicationDate,citationCount,referenceCount,isOpenAccess,openAccessPdf,"
    "publicationTypes,authors"
)


class SemanticScholarProvider(LiteratureProvider):
    """Semantic Scholar Academic Graph API adapter (`https://api.semanticscholar.org/graph/v1`)."""

    provider_id = "semantic_scholar"
    name = "Semantic Scholar"
    base_url = "https://api.semanticscholar.org/graph/v1"
    auth_method = "Optional x-api-key header (supports unauthenticated public tier)"
    attribution = "Citation graph & metadata sourced from Semantic Scholar"
    capabilities = frozenset(
        {
            ProviderCapability.SEARCH,
            ProviderCapability.DOI_LOOKUP,
            ProviderCapability.IDENTIFIER_LOOKUP,
            ProviderCapability.ABSTRACT,
            ProviderCapability.OA_LOOKUP,
            ProviderCapability.CITATIONS_REFERENCES,
            ProviderCapability.BATCH_LOOKUP,
        }
    )

    def __init__(self, *, http, settings: Settings, rate_limiter: AsyncRateLimiter | None = None):
        interval = 0.12 if settings.semantic_scholar_api_key else 1.1
        super().__init__(
            http=http,
            settings=settings,
            rate_limiter=rate_limiter or AsyncRateLimiter(interval),
        )

    @property
    def is_authenticated(self) -> bool:
        return bool(self._settings.semantic_scholar_api_key)

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self._settings.semantic_scholar_api_key:
            headers["x-api-key"] = self._settings.semantic_scholar_api_key
        return headers

    def _parse_paper(self, row: dict[str, Any]) -> NormalizedProviderPaper:
        s2_id = str(row.get("paperId") or "unknown")
        ext_ids = row.get("externalIds") or {}
        doi = normalize_doi(ext_ids.get("DOI"))
        pmid = str(ext_ids["PubMed"]) if ext_ids.get("PubMed") else None
        pmcid = (
            f"PMC{str(ext_ids['PubMedCentral']).upper().removeprefix('PMC')}"
            if ext_ids.get("PubMedCentral")
            else None
        )
        arxiv_id = str(ext_ids["ArXiv"]) if ext_ids.get("ArXiv") else None

        oa_pdf = row.get("openAccessPdf") or {}
        pdf_url = oa_pdf.get("url")
        oa_locations = (
            [
                OALocationRecord(
                    url=str(pdf_url),
                    pdf_url=str(pdf_url),
                    license=oa_pdf.get("license"),
                    source_provider=self.provider_id,
                )
            ]
            if pdf_url
            else []
        )

        authors = [
            AuthorInfo(name=str(a["name"]))
            for a in (row.get("authors") or [])
            if isinstance(a, dict) and a.get("name")
        ]
        pub_types = row.get("publicationTypes") or []

        return NormalizedProviderPaper(
            provider=self.provider_id,
            external_id=s2_id,
            identifiers=PaperIdentifiers(
                doi=doi,
                pmid=pmid,
                pmcid=pmcid,
                arxiv_id=arxiv_id,
                semantic_scholar_id=s2_id,
            ),
            title=str(row.get("title") or s2_id).strip(),
            abstract=row.get("abstract"),
            authors=authors,
            publication_year=row.get("year"),
            publication_date=row.get("publicationDate"),
            journal=row.get("venue") or (row.get("publicationVenue") or {}).get("name"),
            study_type=str(pub_types[0]) if pub_types else None,
            canonical_url=row.get("url"),
            source_urls=[u for u in [row.get("url"), pdf_url] if u],
            oa_status=OpenAccessInfo(
                is_oa=bool(row.get("isOpenAccess", False)),
                oa_url=pdf_url,
                license=oa_pdf.get("license"),
            ),
            oa_locations=oa_locations,
            citation_count=row.get("citationCount"),
            reference_count=row.get("referenceCount"),
        )

    async def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 20,
    ) -> list[NormalizedProviderPaper]:
        params: dict[str, str | int] = {
            "query": query.strip(),
            "limit": min(max(1, limit), 50),
            "fields": _S2_FIELDS,
        }
        if filters and (filters.year_from or filters.year_to):
            y0 = filters.year_from or ""
            y1 = filters.year_to or ""
            params["year"] = f"{y0}-{y1}"
        if filters and filters.open_access_only:
            params["openAccessPdf"] = ""

        res = await self._request(
            "GET", f"{self.base_url}/paper/search", params=params, headers=self._headers()
        )
        try:
            payload = res.json()
        except ValueError as exc:
            raise InvalidResponseError(
                "Invalid Semantic Scholar JSON", provider=self.provider_id
            ) from exc

        return [self._parse_paper(row) for row in (payload.get("data") or [])]

    async def fetch_by_identifier(self, identifier: str) -> NormalizedProviderPaper:
        cleaned = identifier.strip()
        doi = normalize_doi(cleaned)
        if doi and doi.startswith("10.") and "/" in doi:
            lookup = f"DOI:{doi}"
        elif cleaned.upper().startswith("PMID:"):
            lookup = cleaned.upper()
        elif cleaned.isdigit():
            lookup = f"PMID:{cleaned}"
        else:
            lookup = cleaned

        url = f"{self.base_url}/paper/{quote(lookup, safe=':')}"
        res = await self._request(
            "GET", url, params={"fields": _S2_FIELDS}, headers=self._headers()
        )
        try:
            data = res.json()
        except ValueError as exc:
            raise InvalidResponseError(
                "Invalid Semantic Scholar paper JSON", provider=self.provider_id
            ) from exc
        if not data or not data.get("paperId"):
            raise ProviderNotFoundError(
                f"Semantic Scholar paper not found: {identifier}",
                provider=self.provider_id,
            )
        return self._parse_paper(data)

    async def fetch_batch(self, identifiers: list[str]) -> list[NormalizedProviderPaper]:
        """Batch-enrich up to 100 Semantic Scholar identifiers in a single request."""
        ids = [i.strip() for i in identifiers if i.strip()][:100]
        if not ids:
            return []
        res = await self._request(
            "POST",
            f"{self.base_url}/paper/batch",
            params={"fields": _S2_FIELDS},
            headers=self._headers(),
            json_body={"ids": ids},
        )
        rows = res.json()
        if not isinstance(rows, list):
            return []
        return [self._parse_paper(r) for r in rows if isinstance(r, dict) and r.get("paperId")]
