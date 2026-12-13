from typing import Any
from urllib.parse import quote

from app.core.config import Settings
from app.ingestion.providers.base import AsyncRateLimiter
from app.literature.models.records import OALocationRecord
from app.literature.providers.base import (
    InvalidResponseError,
    LiteratureProvider,
    PermissionRestrictionError,
    ProviderCapability,
    ProviderNotFoundError,
)
from app.literature.schemas.literature import NormalizedProviderPaper, SearchFilters
from app.models.paper import AuthorInfo, OpenAccessInfo, PaperIdentifiers, normalize_doi


class EuropePMCProvider(LiteratureProvider):
    """Europe PMC REST API adapter (`https://www.ebi.ac.uk/europepmc/webservices/rest`)."""

    provider_id = "europe_pmc"
    name = "Europe PMC"
    base_url = "https://www.ebi.ac.uk/europepmc/webservices/rest"
    auth_method = "Public REST API"
    attribution = "Bibliographic records and OA XML sourced from Europe PMC"
    capabilities = frozenset(
        {
            ProviderCapability.SEARCH,
            ProviderCapability.DOI_LOOKUP,
            ProviderCapability.IDENTIFIER_LOOKUP,
            ProviderCapability.ABSTRACT,
            ProviderCapability.FULLTEXT_XML,
            ProviderCapability.OA_LOOKUP,
            ProviderCapability.CITATIONS_REFERENCES,
        }
    )

    def __init__(self, *, http, settings: Settings, rate_limiter: AsyncRateLimiter | None = None):
        super().__init__(
            http=http,
            settings=settings,
            rate_limiter=rate_limiter or AsyncRateLimiter(0.1),
        )

    def _parse_result(self, row: dict[str, Any]) -> NormalizedProviderPaper:
        pmid = str(row["pmid"]) if row.get("pmid") else None
        pmcid = str(row["pmcid"]).upper() if row.get("pmcid") else None
        doi = normalize_doi(row.get("doi"))
        ext_id = pmcid or pmid or doi or str(row.get("id") or "epmc")
        title = str(row.get("title") or ext_id).strip()

        authors: list[AuthorInfo] = []
        for auth in (row.get("authorList") or {}).get("author") or []:
            full = str(auth.get("fullName") or "").strip()
            if full:
                authors.append(AuthorInfo(name=full))
        if not authors and row.get("authorString"):
            for part in str(row["authorString"]).split(","):
                cleaned = part.strip().rstrip(".")
                if cleaned:
                    authors.append(AuthorInfo(name=cleaned))

        is_oa = str(row.get("isOpenAccess", "N")).upper() == "Y"
        in_epmc = str(row.get("inEPMC", "N")).upper() == "Y"
        xml_url = (
            f"{self.base_url}/{quote(pmcid)}/fullTextXML" if (pmcid and is_oa and in_epmc) else None
        )
        canonical_url = (
            f"https://europepmc.org/article/MED/{pmid}"
            if pmid
            else (f"https://europepmc.org/article/PMC/{pmcid}" if pmcid else None)
        )

        pub_year: int | None = None
        raw_year = row.get("pubYear")
        if raw_year is not None and str(raw_year).isdigit():
            pub_year = int(raw_year)

        oa_locations: list[OALocationRecord] = []
        if xml_url:
            oa_locations.append(
                OALocationRecord(
                    url=canonical_url or xml_url,
                    xml_url=xml_url,
                    host_type="repository",
                    version="publishedVersion",
                    source_provider=self.provider_id,
                )
            )

        keywords = [str(k) for k in (row.get("keywordList") or {}).get("keyword") or [] if k]
        mesh_terms = [
            str(m.get("descriptorName"))
            for m in (row.get("meshHeadingList") or {}).get("meshHeading") or []
            if isinstance(m, dict) and m.get("descriptorName")
        ]

        return NormalizedProviderPaper(
            provider=self.provider_id,
            external_id=ext_id,
            identifiers=PaperIdentifiers(doi=doi, pmid=pmid, pmcid=pmcid),
            title=title,
            abstract=row.get("abstractText"),
            authors=authors,
            publication_year=pub_year,
            publication_date=row.get("firstPublicationDate"),
            journal=(row.get("journalInfo") or {}).get("journal", {}).get("title")
            or row.get("journalTitle"),
            publication_type="journal",
            mesh_terms=mesh_terms[:25],
            keywords=keywords[:20],
            canonical_url=canonical_url,
            source_urls=[u for u in [canonical_url, xml_url] if u],
            oa_status=OpenAccessInfo(is_oa=is_oa, oa_url=xml_url),
            oa_locations=oa_locations,
            citation_count=row.get("citedByCount"),
            is_oa_subset=is_oa,
        )

    async def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 20,
    ) -> list[NormalizedProviderPaper]:
        q_parts = [query.strip()]
        if filters and filters.open_access_only:
            q_parts.append("OPEN_ACCESS:y")
        if filters and (filters.year_from or filters.year_to):
            y0 = filters.year_from or 1900
            y1 = filters.year_to or 2100
            q_parts.append(f"(PUB_YEAR:[{y0} TO {y1}])")

        params: dict[str, str | int] = {
            "query": " AND ".join(q_parts),
            "format": "json",
            "resultType": "core",
            "pageSize": min(max(1, limit), 50),
        }
        response = await self._request("GET", f"{self.base_url}/search", params=params)
        try:
            payload = response.json()
        except ValueError as exc:
            raise InvalidResponseError(
                "Invalid Europe PMC JSON", provider=self.provider_id
            ) from exc

        rows = (payload.get("resultList") or {}).get("result") or []
        return [self._parse_result(r) for r in rows]

    async def fetch_by_identifier(self, identifier: str) -> NormalizedProviderPaper:
        cleaned = identifier.strip()
        upper = cleaned.upper()
        if upper.startswith("PMC"):
            q = f"PMCID:{upper}"
        elif cleaned.isdigit():
            q = f"EXT_ID:{cleaned} AND SRC:MED"
        else:
            doi = normalize_doi(cleaned)
            if not doi:
                raise ProviderNotFoundError(
                    f"Unsupported Europe PMC identifier: {identifier}",
                    provider=self.provider_id,
                )
            q = f'DOI:"{doi}"'

        rows = await self.search(q, limit=1)
        if not rows:
            raise ProviderNotFoundError(
                f"Europe PMC record not found: {identifier}",
                provider=self.provider_id,
            )
        return rows[0]

    async def fetch_permitted_fulltext_xml(self, pmcid: str, *, is_open_access: bool) -> bytes:
        """Retrieve JATS fullTextXML ONLY when the record is confirmed Open Access."""
        if not is_open_access:
            raise PermissionRestrictionError(
                f"Europe PMC {pmcid} is not marked Open Access; fullTextXML blocked",
                provider=self.provider_id,
            )
        normalized = pmcid.strip().upper()
        if not normalized.startswith("PMC"):
            raise ProviderNotFoundError("Invalid PMCID", provider=self.provider_id)
        response = await self._request("GET", f"{self.base_url}/{quote(normalized)}/fullTextXML")
        return response.content

    async def health_check(self) -> bool:
        if self.circuit.is_open():
            return False
        try:
            await self._request(
                "GET",
                f"{self.base_url}/search",
                params={"query": "OPEN_ACCESS:y", "format": "json", "pageSize": 1},
            )
            return True
        except Exception:
            return False
