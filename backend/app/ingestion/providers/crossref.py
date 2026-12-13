from typing import Any, Literal
from urllib.parse import quote

import httpx

from app.core.config import Settings
from app.ingestion.providers.base import (
    PaperNotFoundError,
    ProviderMetadata,
    ProviderUnavailableError,
)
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


class CrossrefClient:
    """Async HTTP client for Crossref Works API with retraction check."""

    BASE_URL = "https://api.crossref.org/works"

    def __init__(self, http: httpx.AsyncClient, settings: Settings) -> None:
        self._http = http
        self._mailto = settings.crossref_mailto

    async def fetch_by_doi(self, doi: str) -> ProviderMetadata:
        """Fetch Crossref bibliographic metadata and Retraction Watch updates by DOI."""
        normalized = normalize_doi(doi)
        if not normalized:
            raise PaperNotFoundError("Invalid DOI")

        headers: dict[str, str] = {"Accept": "application/json"}
        if self._mailto:
            headers["User-Agent"] = f"EvidenceLedger/0.1 (mailto:{self._mailto})"

        url = f"{self.BASE_URL}/{quote(normalized, safe='/')}"
        response = await self._http.get(url, headers=headers)
        if response.status_code == 404:
            raise PaperNotFoundError(f"Crossref DOI not found: {normalized}")
        if response.status_code >= 500 or response.status_code == 429:
            raise ProviderUnavailableError(f"Crossref transient status: {response.status_code}")
        response.raise_for_status()

        msg: dict[str, Any] = response.json().get("message", {})
        titles = msg.get("title") or []
        title = str(titles[0]).strip() if titles else normalized

        authors: list[AuthorInfo] = []
        for item in msg.get("author", []):
            full = " ".join(
                part for part in [item.get("given"), item.get("family")] if part
            ).strip()
            if full:
                authors.append(AuthorInfo(name=full, orcid=item.get("ORCID")))

        year = None
        for key in ("published-online", "published-print", "issued"):
            parts = msg.get(key, {}).get("date-parts", [])
            if parts and parts[0]:
                year = int(parts[0][0])
                break

        updates = msg.get("update-to", [])
        retracted = any(
            "retract" in str(u.get("type", "")).lower()
            or "retract" in str(u.get("label", "")).lower()
            for u in updates
        )
        containers = msg.get("container-title") or []

        return ProviderMetadata(
            identifiers=PaperIdentifiers(doi=normalized),
            title=title,
            authors=authors,
            year=year,
            venue=str(containers[0]) if containers else None,
            publication_type=_map_crossref_type(msg.get("type")),
            source_urls=[msg["URL"]] if msg.get("URL") else [],
            retraction=RetractionStatus(
                is_retracted=retracted,
                notice_source="crossref" if retracted else None,
                checked_at=utc_now(),
            ),
        )
