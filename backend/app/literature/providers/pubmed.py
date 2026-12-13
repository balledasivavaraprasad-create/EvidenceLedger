from typing import Any
from urllib.parse import quote

from defusedxml import ElementTree as DefusedET

from app.core.config import Settings
from app.ingestion.providers.base import AsyncRateLimiter
from app.literature.providers.base import (
    LiteratureProvider,
    ParsingFailureError,
    ProviderCapability,
    ProviderNotFoundError,
)
from app.literature.schemas.literature import NormalizedProviderPaper, SearchFilters
from app.models.paper import AuthorInfo, PaperIdentifiers, normalize_doi


def _xml_text(elem: Any) -> str:
    return "".join(elem.itertext()).strip() if elem is not None else ""


class PubMedProvider(LiteratureProvider):
    """NCBI PubMed E-utilities adapter (bibliographic, abstract & MeSH discovery only)."""

    provider_id = "pubmed"
    name = "PubMed / NCBI E-utilities"
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    auth_method = "Optional NCBI api_key + tool/email parameters"
    attribution = "Metadata & abstracts sourced from NCBI PubMed"
    capabilities = frozenset(
        {
            ProviderCapability.SEARCH,
            ProviderCapability.IDENTIFIER_LOOKUP,
            ProviderCapability.ABSTRACT,
            ProviderCapability.BATCH_LOOKUP,
        }
    )

    def __init__(self, *, http, settings: Settings, rate_limiter: AsyncRateLimiter | None = None):
        interval = (
            settings.ncbi_min_interval_with_key_sec
            if settings.ncbi_api_key
            else settings.ncbi_min_interval_without_key_sec
        )
        super().__init__(
            http=http,
            settings=settings,
            rate_limiter=rate_limiter or AsyncRateLimiter(interval),
        )

    @property
    def is_authenticated(self) -> bool:
        return bool(self._settings.ncbi_api_key)

    def _base_params(self) -> dict[str, str | int]:
        params: dict[str, str | int] = {"tool": self._settings.ncbi_tool_name}
        if self._settings.ncbi_tool_email:
            params["email"] = self._settings.ncbi_tool_email
        if self._settings.ncbi_api_key:
            params["api_key"] = self._settings.ncbi_api_key
        return params

    def _parse_pubmed_xml(self, xml_bytes: bytes) -> list[NormalizedProviderPaper]:
        try:
            root = DefusedET.fromstring(xml_bytes)
        except Exception as exc:
            raise ParsingFailureError(
                f"Malformed PubMed XML: {type(exc).__name__}",
                provider=self.provider_id,
            ) from exc

        results: list[NormalizedProviderPaper] = []
        for article in root.findall(".//PubmedArticle"):
            medline = article.find("MedlineCitation")
            if medline is None:
                continue
            pmid = _xml_text(medline.find("PMID"))
            art = medline.find("Article")
            if art is None or not pmid:
                continue

            title = _xml_text(art.find("ArticleTitle")) or f"PMID:{pmid}"
            abstract_parts = [_xml_text(p) for p in art.findall(".//Abstract/AbstractText")]
            abstract = " ".join(part for part in abstract_parts if part) or None

            authors: list[AuthorInfo] = []
            for author in art.findall(".//AuthorList/Author"):
                last = _xml_text(author.find("LastName"))
                fore = _xml_text(author.find("ForeName"))
                coll = _xml_text(author.find("CollectiveName"))
                name = " ".join(p for p in [fore, last] if p).strip() or coll
                if not name:
                    continue
                aff = _xml_text(author.find("AffiliationInfo/Affiliation")) or None
                authors.append(AuthorInfo(name=name, affiliation=aff))

            pub_year: int | None = None
            year_txt = _xml_text(art.find(".//Journal/JournalIssue/PubDate/Year"))
            if year_txt.isdigit():
                pub_year = int(year_txt)

            journal = _xml_text(art.find(".//Journal/Title")) or None
            doi: str | None = None
            pmcid: str | None = None
            for aid in article.findall(".//PubmedData/ArticleIdList/ArticleId"):
                id_type = aid.attrib.get("IdType", "").lower()
                val = _xml_text(aid)
                if id_type == "doi" and not doi:
                    doi = normalize_doi(val)
                elif id_type == "pmc" and not pmcid:
                    pmcid = val.upper()

            mesh_terms = [
                _xml_text(mh.find("DescriptorName"))
                for mh in medline.findall(".//MeshHeadingList/MeshHeading")
                if _xml_text(mh.find("DescriptorName"))
            ]
            pub_types = [
                _xml_text(pt) for pt in art.findall(".//PublicationTypeList/PublicationType")
            ]

            results.append(
                NormalizedProviderPaper(
                    provider=self.provider_id,
                    external_id=pmid,
                    identifiers=PaperIdentifiers(doi=doi, pmid=pmid, pmcid=pmcid),
                    title=title,
                    abstract=abstract,
                    authors=authors,
                    publication_year=pub_year,
                    journal=journal,
                    publication_type="journal",
                    study_type=pub_types[0] if pub_types else None,
                    mesh_terms=mesh_terms[:25],
                    canonical_url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    source_urls=[f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"],
                )
            )
        return results

    async def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 20,
    ) -> list[NormalizedProviderPaper]:
        params = self._base_params()
        params.update(
            {
                "db": "pubmed",
                "term": query.strip(),
                "retmax": min(max(1, limit), 50),
                "retmode": "json",
                "usehistory": "y",
            }
        )
        if filters and filters.year_from:
            params["mindate"] = str(filters.year_from)
            params["datetype"] = "pdat"
        if filters and filters.year_to:
            params["maxdate"] = str(filters.year_to)
            params["datetype"] = "pdat"

        esearch_res = await self._request("GET", f"{self.base_url}/esearch.fcgi", params=params)
        esearch = esearch_res.json().get("esearchresult") or {}
        id_list: list[str] = esearch.get("idlist") or []
        if not id_list:
            return []

        fetch_params = self._base_params()
        if esearch.get("webenv") and esearch.get("querykey"):
            fetch_params.update(
                {
                    "db": "pubmed",
                    "WebEnv": str(esearch["webenv"]),
                    "query_key": str(esearch["querykey"]),
                    "retmax": min(len(id_list), limit),
                    "retmode": "xml",
                }
            )
        else:
            fetch_params.update(
                {
                    "db": "pubmed",
                    "id": ",".join(id_list[:limit]),
                    "retmode": "xml",
                }
            )

        efetch_res = await self._request("GET", f"{self.base_url}/efetch.fcgi", params=fetch_params)
        return self._parse_pubmed_xml(efetch_res.content)

    async def fetch_by_identifier(self, identifier: str) -> NormalizedProviderPaper:
        cleaned = identifier.strip()
        pmid = cleaned.removeprefix("PMID:").removeprefix("pmid:").strip()
        if not pmid.isdigit():
            raise ProviderNotFoundError(
                f"PubMed lookup expects numeric PMID (got {quote(cleaned)})",
                provider=self.provider_id,
            )

        params = self._base_params()
        params.update({"db": "pubmed", "id": pmid, "retmode": "xml"})
        res = await self._request("GET", f"{self.base_url}/efetch.fcgi", params=params)
        parsed = self._parse_pubmed_xml(res.content)
        if not parsed:
            raise ProviderNotFoundError(f"PMID not found: {pmid}", provider=self.provider_id)
        return parsed[0]

    async def health_check(self) -> bool:
        if self.circuit.is_open():
            return False
        try:
            params = self._base_params()
            params.update({"db": "pubmed", "term": "telemetry", "retmax": 1, "retmode": "json"})
            await self._request("GET", f"{self.base_url}/esearch.fcgi", params=params)
            return True
        except Exception:
            return False
