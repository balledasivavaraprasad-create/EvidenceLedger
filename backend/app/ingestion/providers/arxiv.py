import defusedxml.ElementTree as SafeET
import httpx

from app.core.config import Settings
from app.ingestion.providers.base import (
    AsyncRateLimiter,
    PaperNotFoundError,
    ProviderMetadata,
    ProviderUnavailableError,
)
from app.models.paper import AuthorInfo, OpenAccessInfo, PaperIdentifiers, normalize_arxiv_id

_ATOM_NS = "http://www.w3.org/2005/Atom"
_ARXIV_NS = "http://arxiv.org/schemas/atom"


class ArxivClient:
    """Rate-limited async arXiv Atom API client using XXE-safe `defusedxml` parsing."""

    BASE_URL = "https://export.arxiv.org/api/query"

    def __init__(
        self,
        http: httpx.AsyncClient,
        settings: Settings,
        rate_limiter: AsyncRateLimiter,
    ) -> None:
        self._http = http
        self._limiter = rate_limiter
        self._settings = settings

    async def fetch_by_arxiv_id(self, arxiv_id: str) -> ProviderMetadata:
        """Query arXiv Atom feed safely respecting global request spacing."""
        normalized = normalize_arxiv_id(arxiv_id)
        if not normalized:
            raise PaperNotFoundError("Invalid arXiv ID")

        await self._limiter.wait()
        response = await self._http.get(self.BASE_URL, params={"id_list": normalized})
        if response.status_code >= 500 or response.status_code == 429:
            raise ProviderUnavailableError(f"arXiv transient status: {response.status_code}")
        response.raise_for_status()

        root = SafeET.fromstring(response.text)
        entry = root.find(f"{{{_ATOM_NS}}}entry")
        if entry is None:
            raise PaperNotFoundError(f"arXiv entry not found: {normalized}")

        title_el = entry.find(f"{{{_ATOM_NS}}}title")
        if title_el is None or not (title_el.text or "").strip():
            raise PaperNotFoundError(f"arXiv metadata missing title: {normalized}")
        title = " ".join(title_el.text.split())

        summary_el = entry.find(f"{{{_ATOM_NS}}}summary")
        abstract = (
            " ".join(summary_el.text.split())
            if summary_el is not None and summary_el.text
            else None
        )

        published_el = entry.find(f"{{{_ATOM_NS}}}published")
        year = (
            int(published_el.text[:4])
            if published_el is not None and published_el.text and published_el.text[:4].isdigit()
            else None
        )

        authors = [
            AuthorInfo(name=" ".join(name_el.text.split()))
            for author_el in entry.findall(f"{{{_ATOM_NS}}}author")
            if (name_el := author_el.find(f"{{{_ATOM_NS}}}name")) is not None and name_el.text
        ]

        pdf_url: str | None = None
        for link_el in entry.findall(f"{{{_ATOM_NS}}}link"):
            if link_el.attrib.get("title") == "pdf":
                pdf_url = link_el.attrib.get("href")
                break
        if pdf_url is None:
            pdf_url = f"https://arxiv.org/pdf/{normalized}.pdf"

        doi_el = entry.find(f"{{{_ARXIV_NS}}}doi")
        doi = doi_el.text.strip() if doi_el is not None and doi_el.text else None

        return ProviderMetadata(
            identifiers=PaperIdentifiers(doi=doi, arxiv_id=normalized),
            title=title,
            abstract=abstract,
            authors=authors,
            year=year,
            venue="arXiv",
            publication_type="preprint",
            source_urls=[pdf_url],
            oa_status=OpenAccessInfo(is_oa=True, oa_url=pdf_url),
        )
