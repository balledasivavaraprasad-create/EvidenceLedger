from typing import Any
from urllib.parse import quote

from defusedxml import ElementTree as DefusedET

from app.core.config import Settings
from app.ingestion.providers.base import AsyncRateLimiter
from app.literature.models.records import OALocationRecord
from app.literature.providers.base import (
    InvalidResponseError,
    LiteratureProvider,
    ParsingFailureError,
    PermissionRestrictionError,
    ProviderCapability,
    ProviderNotFoundError,
    UnsupportedCapabilityError,
)
from app.literature.schemas.literature import NormalizedProviderPaper, SearchFilters
from app.models.paper import OpenAccessInfo, PaperIdentifiers, normalize_doi


class PMCProvider(LiteratureProvider):
    """PubMed Central (PMC) ID Converter, BioC OA API & OAI-PMH adapter."""

    provider_id = "pmc"
    name = "PubMed Central (PMC)"
    base_url = "https://pmc.ncbi.nlm.nih.gov"
    idconv_url = "https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/"
    oai_url = "https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/"
    bioc_base_url = "https://www.ncbi.nlm.nih.gov/research/bionlp/RESTful/pmcoa.cgi"
    auth_method = "Public developer APIs (OA Subset restricted for full text)"
    attribution = "Full-text OA subset & IDs sourced from PubMed Central (NCBI)"
    capabilities = frozenset(
        {
            ProviderCapability.DOI_LOOKUP,
            ProviderCapability.IDENTIFIER_LOOKUP,
            ProviderCapability.FULLTEXT_XML,
            ProviderCapability.OA_LOOKUP,
            ProviderCapability.BATCH_LOOKUP,
        }
    )

    def __init__(self, *, http, settings: Settings, rate_limiter: AsyncRateLimiter | None = None):
        super().__init__(
            http=http,
            settings=settings,
            rate_limiter=rate_limiter or AsyncRateLimiter(0.35),
        )

    async def search(
        self,
        query: str,
        filters: SearchFilters | None = None,
        limit: int = 20,
    ) -> list[NormalizedProviderPaper]:
        raise UnsupportedCapabilityError(
            "PMC adapter supports ID conversion, OAI-PMH, and BioC OA retrieval; "
            "use Europe PMC or PubMed for query search",
            provider=self.provider_id,
        )

    async def convert_ids(self, identifiers: list[str]) -> list[dict[str, Any]]:
        """Batch-convert DOIs, PMIDs, or PMCIDs via PMC ID Converter API."""
        cleaned = [i.strip() for i in identifiers if i.strip()][:200]
        if not cleaned:
            return []
        params: dict[str, str | int] = {
            "ids": ",".join(cleaned),
            "format": "json",
            "tool": self._settings.ncbi_tool_name,
        }
        if self._settings.ncbi_tool_email:
            params["email"] = self._settings.ncbi_tool_email

        res = await self._request("GET", self.idconv_url, params=params)
        try:
            payload = res.json()
        except ValueError as exc:
            raise InvalidResponseError(
                "Invalid PMC idconv JSON", provider=self.provider_id
            ) from exc
        return list(payload.get("records") or [])

    async def fetch_by_identifier(self, identifier: str) -> NormalizedProviderPaper:
        records = await self.convert_ids([identifier])
        if not records or records[0].get("status") == "error":
            raise ProviderNotFoundError(
                f"PMC ID Converter found no mapping for {identifier}",
                provider=self.provider_id,
            )
        rec = records[0]
        pmcid = str(rec["pmcid"]).upper() if rec.get("pmcid") else None
        pmid = str(rec["pmid"]) if rec.get("pmid") else None
        doi = normalize_doi(rec.get("doi"))
        if not (pmcid or pmid or doi):
            raise ProviderNotFoundError(
                f"PMC ID Converter returned empty identifiers for {identifier}",
                provider=self.provider_id,
            )

        canonical_url = f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/" if pmcid else None
        bioc_url = f"{self.bioc_base_url}/BioC_xml/{quote(pmcid)}/unicode" if pmcid else None
        oa_locations = (
            [
                OALocationRecord(
                    url=canonical_url or bioc_url or "",
                    xml_url=bioc_url,
                    host_type="repository",
                    version="publishedVersion",
                    source_provider=self.provider_id,
                )
            ]
            if bioc_url
            else []
        )

        return NormalizedProviderPaper(
            provider=self.provider_id,
            external_id=pmcid or pmid or doi or identifier,
            identifiers=PaperIdentifiers(doi=doi, pmid=pmid, pmcid=pmcid),
            title=pmcid or doi or identifier,
            canonical_url=canonical_url,
            source_urls=[u for u in [canonical_url, bioc_url] if u],
            oa_status=OpenAccessInfo(is_oa=False, oa_url=bioc_url),
            oa_locations=oa_locations,
        )

    async def fetch_bioc_fulltext_xml(self, pmcid: str, *, verified_oa_subset: bool) -> bytes:
        """Fetch BioC XML ONLY after verifying article belongs to the PMC OA Subset."""
        if not verified_oa_subset:
            raise PermissionRestrictionError(
                f"PMC record {pmcid} is not verified in the PMC Open Access Subset",
                provider=self.provider_id,
            )
        clean_pmcid = pmcid.strip().upper()
        url = f"{self.bioc_base_url}/BioC_xml/{quote(clean_pmcid)}/unicode"
        response = await self._request("GET", url)
        # Validate well-formed XML via defusedxml before returning bytes
        try:
            DefusedET.fromstring(response.content)
        except Exception as exc:
            raise ParsingFailureError(
                f"Invalid BioC XML from PMC: {type(exc).__name__}",
                provider=self.provider_id,
            ) from exc
        return response.content

    async def fetch_oai_record(self, pmcid: str) -> bytes:
        """Fetch an OAI-PMH GetRecord metadata/JATS payload using safe XML parsing."""
        numeric_id = pmcid.strip().upper().removeprefix("PMC")
        params: dict[str, str | int] = {
            "verb": "GetRecord",
            "identifier": f"oai:pubmedcentral.nih.gov:{numeric_id}",
            "metadataPrefix": "pmc",
        }
        res = await self._request("GET", self.oai_url, params=params)
        try:
            DefusedET.fromstring(res.content)
        except Exception as exc:
            raise ParsingFailureError(
                f"Invalid PMC OAI-PMH XML: {type(exc).__name__}",
                provider=self.provider_id,
            ) from exc
        return res.content

    async def health_check(self) -> bool:
        if self.circuit.is_open():
            return False
        try:
            await self._request("GET", self.oai_url, params={"verb": "Identify"})
            return True
        except Exception:
            return False
