import json

import httpx
import pytest

from app.core.config import Settings
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.literature.providers.base import (
    AuthenticationError,
    UnsupportedCapabilityError,
    redact_secrets,
)
from app.literature.providers.crossref import CrossrefProvider
from app.literature.providers.europe_pmc import EuropePMCProvider
from app.literature.providers.openalex import OpenAlexProvider
from app.literature.providers.pmc import PMCProvider
from app.literature.providers.pubmed import PubMedProvider
from app.literature.providers.semantic_scholar import SemanticScholarProvider
from app.literature.providers.unpaywall import UnpaywallProvider
from app.literature.services.access_resolver import AccessResolver
from app.literature.services.deduplication import deduplicate_provider_records
from app.models.paper import PaperIdentifiers


def _make_settings(*, enable_crossref: bool = True, enable_pmc: bool = True) -> Settings:
    return Settings(
        openalex_api_key="test-oa-key-123",
        crossref_mailto="test@example.org",
        ncbi_api_key="test-ncbi-key",
        ncbi_tool_email="test@example.org",
        unpaywall_email="test@example.org",
        semantic_scholar_api_key="test-s2-key",
        literature_max_retries=0,
        enable_crossref=enable_crossref,
        enable_pmc=enable_pmc,
    )


async def test_all_seven_providers_parse_and_redact_secrets() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host == "api.openalex.org":
            assert request.url.params.get("api_key") == "test-oa-key-123"
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": "https://openalex.org/W1234567",
                            "doi": "https://doi.org/10.1001/jama.2024.0001",
                            "ids": {"pmid": "https://pubmed.ncbi.nlm.nih.gov/38000001/"},
                            "title": "Physical Activity and Blood Pressure in Hypertension",
                            "publication_year": 2024,
                            "cited_by_count": 42,
                            "abstract_inverted_index": {"Exercise": [0], "lowers": [1], "BP.": [2]},
                            "authorships": [
                                {"author": {"display_name": "Ada Lovelace"}, "institutions": []}
                            ],
                            "open_access": {
                                "is_oa": True,
                                "oa_url": "https://europepmc.org/articles/PMC111",
                            },
                            "best_oa_location": {
                                "license": "cc-by",
                                "pdf_url": "https://example.org/p.pdf",
                            },
                            "locations": [],
                        }
                    ]
                },
            )
        if host == "api.crossref.org":
            assert "mailto:test@example.org" in request.headers.get("User-Agent", "")
            return httpx.Response(
                200,
                json={
                    "message": {
                        "DOI": "10.1001/jama.2024.0001",
                        "title": ["Physical Activity and Blood Pressure in Hypertension"],
                        "author": [{"given": "Ada", "family": "Lovelace"}],
                        "issued": {"date-parts": [[2024, 5, 1]]},
                        "type": "journal-article",
                        "publisher": "AMA",
                        "is-referenced-by-count": 39,
                    }
                },
            )
        if host == "eutils.ncbi.nlm.nih.gov":
            if request.url.path.endswith("esearch.fcgi"):
                return httpx.Response(
                    200,
                    json={
                        "esearchresult": {"idlist": ["38000001"], "webenv": "W1", "querykey": "1"}
                    },
                )
            xml = b"""<?xml version="1.0"?>
            <PubmedArticleSet>
              <PubmedArticle>
                <MedlineCitation>
                  <PMID>38000001</PMID>
                  <Article>
                    <Journal><JournalIssue><PubDate><Year>2024</Year></PubDate></JournalIssue><Title>JAMA</Title></Journal>
                    <ArticleTitle>Physical Activity and Blood Pressure</ArticleTitle>
                    <Abstract><AbstractText>Randomized study.</AbstractText></Abstract>
                    <AuthorList><Author><LastName>Lovelace</LastName><ForeName>Ada</ForeName></Author></AuthorList>
                  </Article>
                  <MeshHeadingList><MeshHeading><DescriptorName>Hypertension</DescriptorName></MeshHeading></MeshHeadingList>
                </MedlineCitation>
                <PubmedData><ArticleIdList>
                  <ArticleId IdType="doi">10.1001/jama.2024.0001</ArticleId>
                  <ArticleId IdType="pmc">PMC1110001</ArticleId>
                </ArticleIdList></PubmedData>
              </PubmedArticle>
            </PubmedArticleSet>"""
            return httpx.Response(200, content=xml)
        if host == "www.ebi.ac.uk":
            return httpx.Response(
                200,
                json={
                    "resultList": {
                        "result": [
                            {
                                "pmid": "38000001",
                                "pmcid": "PMC1110001",
                                "doi": "10.1001/jama.2024.0001",
                                "title": "Physical Activity and Blood Pressure in Hypertension",
                                "pubYear": "2024",
                                "isOpenAccess": "Y",
                                "inEPMC": "Y",
                                "citedByCount": 40,
                            }
                        ]
                    }
                },
            )
        if host == "pmc.ncbi.nlm.nih.gov":
            return httpx.Response(
                200,
                json={
                    "records": [
                        {"pmcid": "PMC1110001", "pmid": "38000001", "doi": "10.1001/jama.2024.0001"}
                    ]
                },
            )
        if host == "api.unpaywall.org":
            return httpx.Response(
                200,
                json={
                    "doi": "10.1001/jama.2024.0001",
                    "is_oa": True,
                    "best_oa_location": {
                        "url": "https://europepmc.org/articles/PMC1110001",
                        "url_for_pdf": "https://europepmc.org/articles/PMC1110001?pdf=render",
                        "host_type": "repository",
                        "license": "cc-by",
                        "version": "publishedVersion",
                    },
                    "oa_locations": [],
                },
            )
        if host == "api.semanticscholar.org":
            assert request.headers.get("x-api-key") == "test-s2-key"
            return httpx.Response(
                200,
                json={
                    "data": [
                        {
                            "paperId": "s2-abc",
                            "externalIds": {"DOI": "10.1001/jama.2024.0001", "PubMed": "38000001"},
                            "title": "Physical Activity and Blood Pressure in Hypertension",
                            "year": 2024,
                            "citationCount": 45,
                            "referenceCount": 28,
                            "isOpenAccess": True,
                        }
                    ]
                },
            )
        return httpx.Response(404)

    settings = _make_settings()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        oa = OpenAlexProvider(http=client, settings=settings)
        cr = CrossrefProvider(http=client, settings=settings)
        pm = PubMedProvider(http=client, settings=settings)
        epmc = EuropePMCProvider(http=client, settings=settings)
        pmc = PMCProvider(http=client, settings=settings)
        up = UnpaywallProvider(http=client, settings=settings)
        s2 = SemanticScholarProvider(http=client, settings=settings)

        r_oa = await oa.search("hypertension exercise", limit=5)
        r_cr = await cr.fetch_by_identifier("10.1001/jama.2024.0001")
        r_pm = await pm.search("hypertension exercise", limit=5)
        r_epmc = await epmc.search("hypertension exercise", limit=5)
        r_pmc = await pmc.fetch_by_identifier("PMC1110001")
        r_up = await up.fetch_by_identifier("10.1001/jama.2024.0001")
        r_s2 = await s2.search("hypertension exercise", limit=5)

    with pytest.raises(UnsupportedCapabilityError):
        await up.search("retired endpoint")

    clusters = deduplicate_provider_records([*r_oa, r_cr, *r_pm, *r_epmc, r_pmc, r_up, *r_s2])
    assert len(clusters) == 1
    merged = clusters[0].to_paper_document()
    assert merged.identifiers.doi == "10.1001/jama.2024.0001"
    assert merged.identifiers.pmcid == "PMC1110001"
    assert merged.identifiers.pmid == "38000001"
    assert len(merged.sources) == 7

    # Citation counts stay attributed per provider (never conflated!)
    cites = {c.provider: c.citation_count for c in clusters[0].build_citations_by_provider()}
    assert cites["openalex"] == 42
    assert cites["crossref"] == 39
    assert cites["semantic_scholar"] == 45

    assert "[REDACTED]" in redact_secrets("GET https://api.openalex.org/works?api_key=secret123")


async def test_access_resolver_never_defaults_unknown_to_allowed() -> None:
    resolver = AccessResolver()
    from app.models.paper import OpenAccessInfo, PaperDocument

    # Unknown OA & no license -> unknown permissions (never allowed!)
    p_unknown = PaperDocument(
        canonical_key="doi:10.9999/unknown",
        identifiers=PaperIdentifiers(doi="10.9999/unknown"),
        title="Unknown License Study",
    )
    rights_unknown = resolver.resolve(paper=p_unknown, locations=[])
    assert rights_unknown.ai_processing_permitted == "unknown"
    assert rights_unknown.tdm_permitted == "unknown"

    # CC-BY-NC restricts commercial external AI processing cleanly
    p_nc = PaperDocument(
        canonical_key="doi:10.9999/nc",
        identifiers=PaperIdentifiers(doi="10.9999/nc"),
        title="Non-Commercial Study",
        oa_status=OpenAccessInfo(
            is_oa=True, oa_url="https://example.org/nc.pdf", license="cc-by-nc"
        ),
    )
    rights_nc = resolver.resolve(paper=p_nc, locations=[])
    assert rights_nc.tdm_permitted == "allowed"
    assert rights_nc.ai_processing_permitted == "unknown"


async def test_pmc_and_pubmed_reject_xxe_xml() -> None:
    xxe = b"""<?xml version="1.0"?>
    <!DOCTYPE foo [ <!ENTITY xxe SYSTEM "file:///etc/passwd"> ]>
    <PubmedArticleSet><title>&xxe;</title></PubmedArticleSet>"""

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=xxe)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        pm = PubMedProvider(http=client, settings=_make_settings())
        with pytest.raises(Exception) as exc_info:
            await pm.fetch_by_identifier("38000001")
        assert "ParsingFailureError" in type(exc_info.value).__name__


async def test_registry_toggles_and_auth_error_classification() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "invalid key"})

    settings = _make_settings(enable_crossref=False, enable_pmc=False)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        reg = LiteratureProviderRegistry(http=client, settings=settings)
        assert reg.get("crossref") is None
        assert reg.get("pmc") is None
        oa = reg.get("openalex")
        assert oa is not None
        with pytest.raises(AuthenticationError):
            await oa.fetch_by_identifier("W123456")

        statuses = {s.provider_id: s for s in reg.list_statuses()}
        assert statuses["crossref"].status == "disabled"
        assert statuses["openalex"].last_error_type == "authentication_failure"
        serialized = json.dumps([item.model_dump(mode="json") for item in statuses.values()])
        assert "test-oa-key-123" not in serialized


def test_crossref_missing_publication_year_uses_valid_fallback() -> None:
    provider = CrossrefProvider(http=None, settings=_make_settings())
    paper = provider._parse_item(
        {
            "DOI": "10.1234/missing-date",
            "title": ["A paper with incomplete dates"],
            "published-online": {"date-parts": [[None]]},
            "published-print": {"date-parts": [[2025, 6, None]]},
        }
    )
    assert paper.publication_year == 2025
    assert paper.publication_date == "2025-06"
    unknown = provider._parse_item({"title": ["Undated"], "issued": {"date-parts": [[None]]}})
    assert unknown.publication_year is None
