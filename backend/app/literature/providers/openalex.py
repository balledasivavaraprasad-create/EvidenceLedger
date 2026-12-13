from typing import Any, Literal
from urllib.parse import quote

from app.core.config import Settings
from app.ingestion.providers.base import AsyncRateLimiter
from app.ingestion.providers.openalex import reconstruct_openalex_abstract
from app.literature.models.records import OALocationRecord
from app.literature.providers.base import (
    InvalidResponseError,
    LiteratureProvider,
    ProviderCapability,
    ProviderNotFoundError,
)
from app.literature.schemas.literature import NormalizedProviderPaper, SearchFilters
from app.models.common import utc_now
from app.models.paper import (
    AuthorInfo,
    OpenAccessInfo,
    PaperIdentifiers,
    RetractionStatus,
    normalize_doi,
)

_OPENALEX_SELECT = (
    "id,doi,ids,title,publication_year,publication_date,type,is_retracted,"
    "cited_by_count,referenced_works_count,abstract_inverted_index,"
    "authorships,primary_location,open_access,best_oa_location,locations,keywords"
)


def _map_openalex_type(
    raw_type: str | None,
) -> Literal["journal", "conference", "preprint", "other"]:
    if raw_type in {"article", "review"}:
        return "journal"
    if raw_type == "preprint":
        return "preprint"
    if raw_type in {"proceedings-article", "conference-paper"}:
        return "conference"
    return "other"


class OpenAlexProvider(LiteratureProvider):
    """OpenAlex Works API adapter (`https://api.openalex.org`)."""

    provider_id = "openalex"
    name = "OpenAlex"
    base_url = "https://api.openalex.org"
    auth_method = "api_key query parameter (recommended; free)"
    attribution = "Data sourced from OpenAlex (CC0)"
    capabilities = frozenset(
        {
            ProviderCapability.SEARCH,
            ProviderCapability.DOI_LOOKUP,
            ProviderCapability.IDENTIFIER_LOOKUP,
            ProviderCapability.ABSTRACT,
            ProviderCapability.OA_LOOKUP,
            ProviderCapability.CITATIONS_REFERENCES,
        }
    )

    def __init__(self, *, http, settings: Settings, rate_limiter: AsyncRateLimiter | None = None):
        super().__init__(
            http=http,
            settings=settings,
            rate_limiter=rate_limiter or AsyncRateLimiter(0.08),
        )

    @property
    def is_authenticated(self) -> bool:
        return bool(self._settings.openalex_api_key)

    def _auth_params(self) -> dict[str, str | int]:
        params: dict[str, str | int] = {"select": _OPENALEX_SELECT}
        if self._settings.openalex_api_key:
            params["api_key"] = self._settings.openalex_api_key
        return params

    def _parse_work(self, data: dict[str, Any]) -> NormalizedProviderPaper:
        raw_id = str(data.get("id") or "")
        ext_id = raw_id.split("/")[-1].upper() if raw_id else str(data.get("doi") or "unknown")
        title = str(data.get("title") or ext_id).strip()

        authors: list[AuthorInfo] = []
        for auth in data.get("authorships") or []:
            author_obj = auth.get("author") or {}
            name = author_obj.get("display_name")
            if not name:
                continue
            insts = auth.get("institutions") or []
            aff = insts[0].get("display_name") if insts else None
            authors.append(
                AuthorInfo(name=str(name), orcid=author_obj.get("orcid"), affiliation=aff)
            )

        oa_raw = data.get("open_access") or {}
        best_loc = data.get("best_oa_location") or {}
        oa_url = best_loc.get("pdf_url") or best_loc.get("landing_page_url") or oa_raw.get("oa_url")
        oa_locations: list[OALocationRecord] = []
        for loc in data.get("locations") or []:
            if not loc.get("is_oa"):
                continue
            loc_url = loc.get("pdf_url") or loc.get("landing_page_url")
            if not loc_url:
                continue
            source_obj = loc.get("source") or {}
            src_type = source_obj.get("type")
            host_type: Literal["publisher", "repository", "unknown"] = (
                "repository"
                if src_type == "repository"
                else ("publisher" if src_type in {"journal", "conference"} else "unknown")
            )
            oa_locations.append(
                OALocationRecord(
                    url=str(loc.get("landing_page_url") or loc_url),
                    pdf_url=loc.get("pdf_url"),
                    host_type=host_type,
                    version=loc.get("version"),
                    license=loc.get("license"),
                    source_provider=self.provider_id,
                )
            )

        primary_loc = data.get("primary_location") or {}
        primary_src = primary_loc.get("source") or {}
        ids_raw = data.get("ids") or {}
        keywords = [
            str(k.get("display_name"))
            for k in (data.get("keywords") or [])
            if isinstance(k, dict) and k.get("display_name")
        ]
        retracted = bool(data.get("is_retracted", False))

        raw_pmid = ids_raw.get("pmid")
        clean_pmid = str(raw_pmid).rstrip("/").split("/")[-1] if raw_pmid else None
        raw_pmcid = ids_raw.get("pmcid")
        clean_pmcid = str(raw_pmcid).rstrip("/").split("/")[-1].upper() if raw_pmcid else None

        return NormalizedProviderPaper(
            provider=self.provider_id,
            external_id=ext_id,
            identifiers=PaperIdentifiers(
                doi=data.get("doi"),
                openalex_id=raw_id or None,
                pmid=clean_pmid,
                pmcid=clean_pmcid,
            ),
            title=title,
            abstract=reconstruct_openalex_abstract(data.get("abstract_inverted_index")),
            authors=authors,
            publication_year=data.get("publication_year"),
            publication_date=data.get("publication_date"),
            journal=primary_src.get("display_name"),
            publisher=primary_src.get("host_organization_name"),
            publication_type=_map_openalex_type(data.get("type")),
            keywords=keywords[:20],
            canonical_url=primary_loc.get("landing_page_url") or raw_id or None,
            source_urls=[u for u in [raw_id, oa_url] if u],
            retraction=RetractionStatus(
                is_retracted=retracted,
                notice_source="openalex" if retracted else None,
                checked_at=utc_now(),
            ),
            oa_status=OpenAccessInfo(
                is_oa=bool(oa_raw.get("is_oa", False)),
                oa_url=oa_url,
                license=best_loc.get("license"),
            ),
            oa_locations=oa_locations,
            citation_count=data.get("cited_by_count"),
            reference_count=data.get("referenced_works_count"),
        )

    async def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 20,
    ) -> list[NormalizedProviderPaper]:
        params = self._auth_params()
        params["search"] = query.strip()
        params["per-page"] = min(max(1, limit), 50)

        filter_parts: list[str] = []
        if filters:
            if filters.year_from and filters.year_to:
                filter_parts.append(f"publication_year:{filters.year_from}-{filters.year_to}")
            elif filters.year_from:
                filter_parts.append(f"publication_year:>{filters.year_from - 1}")
            elif filters.year_to:
                filter_parts.append(f"publication_year:<{filters.year_to + 1}")
            if filters.open_access_only:
                filter_parts.append("is_oa:true")
        if filter_parts:
            params["filter"] = ",".join(filter_parts)

        response = await self._request("GET", f"{self.base_url}/works", params=params)
        try:
            payload = response.json()
        except ValueError as exc:
            raise InvalidResponseError(
                "Invalid OpenAlex JSON payload", provider=self.provider_id
            ) from exc

        return [self._parse_work(w) for w in payload.get("results", [])]

    async def fetch_by_identifier(self, identifier: str) -> NormalizedProviderPaper:
        cleaned = identifier.strip()
        doi = normalize_doi(cleaned)
        if doi and doi.startswith("10.") and "/" in doi:
            work_ref = f"https://doi.org/{doi}"
        elif cleaned.upper().startswith("W") or "openalex.org/" in cleaned.lower():
            work_ref = cleaned.split("/")[-1].upper()
        else:
            raise ProviderNotFoundError(
                f"Unsupported OpenAlex identifier: {identifier}",
                provider=self.provider_id,
            )

        params = self._auth_params()
        url = f"{self.base_url}/works/{quote(work_ref, safe=':/')}"
        response = await self._request("GET", url, params=params)
        try:
            data = response.json()
        except ValueError as exc:
            raise InvalidResponseError(
                "Invalid OpenAlex work JSON", provider=self.provider_id
            ) from exc
        return self._parse_work(data)

    async def health_check(self) -> bool:
        if self.circuit.is_open():
            return False
        try:
            params: dict[str, str | int] = {"per-page": 1, "select": "id"}
            if self._settings.openalex_api_key:
                params["api_key"] = self._settings.openalex_api_key
            await self._request("GET", f"{self.base_url}/works", params=params)
            return True
        except Exception:
            return False
