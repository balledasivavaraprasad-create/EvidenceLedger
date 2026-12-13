from typing import Any
from urllib.parse import quote

import httpx

from app.core.config import Settings
from app.ingestion.providers.base import (
    PaperNotFoundError,
    ProviderMetadata,
    ProviderUnavailableError,
)
from app.models.common import utc_now
from app.models.paper import (
    AuthorInfo,
    OpenAccessInfo,
    PaperIdentifiers,
    RetractionStatus,
    normalize_doi,
)


def reconstruct_openalex_abstract(inverted_index: dict[str, list[int]] | None) -> str | None:
    """Reconstruct OpenAlex inverted-index abstract preserving duplicate-position tokens."""
    if not inverted_index:
        return None
    pairs: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        for pos in positions:
            pairs.append((pos, word))
    if not pairs:
        return None
    pairs.sort(key=lambda item: item[0])
    return " ".join(word for _, word in pairs)


class OpenAlexClient:
    """Async client for OpenAlex Works metadata, OA URLs, and retraction flags."""

    BASE_URL = "https://api.openalex.org/works"

    def __init__(self, http: httpx.AsyncClient, settings: Settings) -> None:
        self._http = http
        self._api_key = settings.openalex_api_key

    async def fetch_by_doi(self, doi: str) -> ProviderMetadata:
        """Fetch an OpenAlex work using canonical DOI."""
        normalized = normalize_doi(doi)
        if not normalized:
            raise PaperNotFoundError("Invalid DOI")
        return await self._fetch_work(f"https://doi.org/{normalized}")

    async def fetch_by_openalex_id(self, openalex_id: str) -> ProviderMetadata:
        """Fetch an OpenAlex work by `W...` work identifier."""
        cleaned = openalex_id.strip().split("/")[-1].upper()
        return await self._fetch_work(cleaned)

    async def _fetch_work(self, work_ref: str) -> ProviderMetadata:
        params: dict[str, str] = {}
        if self._api_key:
            params["api_key"] = self._api_key

        url = f"{self.BASE_URL}/{quote(work_ref, safe=':/')}"
        response = await self._http.get(url, params=params)
        if response.status_code == 404:
            raise PaperNotFoundError(f"OpenAlex work not found: {work_ref}")
        if response.status_code >= 500 or response.status_code == 429:
            raise ProviderUnavailableError(f"OpenAlex transient status: {response.status_code}")
        response.raise_for_status()

        data: dict[str, Any] = response.json()
        title = str(data.get("title") or work_ref).strip()
        authors = [
            AuthorInfo(name=str(auth["author"]["display_name"]))
            for auth in data.get("authorships", [])
            if auth.get("author", {}).get("display_name")
        ]

        oa_raw = data.get("open_access") or {}
        best_loc = data.get("best_oa_location") or {}
        oa_url = best_loc.get("pdf_url") or oa_raw.get("oa_url")
        retracted = bool(data.get("is_retracted", False))

        primary_source = (data.get("primary_location") or {}).get("source") or {}
        ids_raw = data.get("ids") or {}

        return ProviderMetadata(
            identifiers=PaperIdentifiers(
                doi=data.get("doi"),
                openalex_id=data.get("id"),
                pmid=ids_raw.get("pmid"),
                pmcid=ids_raw.get("pmcid"),
            ),
            title=title,
            abstract=reconstruct_openalex_abstract(data.get("abstract_inverted_index")),
            authors=authors,
            year=data.get("publication_year"),
            venue=primary_source.get("display_name"),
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
        )
