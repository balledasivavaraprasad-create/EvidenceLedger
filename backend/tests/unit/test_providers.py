import json
from typing import Any

import httpx
import pytest

from app.core.config import Settings
from app.ingestion.providers.arxiv import ArxivClient
from app.ingestion.providers.base import AsyncRateLimiter, PaperNotFoundError
from app.ingestion.providers.crossref import CrossrefClient
from app.ingestion.providers.openalex import OpenAlexClient, reconstruct_openalex_abstract
from app.ingestion.providers.unpaywall import UnpaywallClient


def test_reconstruct_openalex_abstract_handles_duplicate_positions() -> None:
    inverted = {
        "Speculative": [0],
        "decoding": [1],
        "reduces": [2, 2],
        "latency": [3],
    }
    assert reconstruct_openalex_abstract(inverted) == "Speculative decoding reduces reduces latency"


@pytest.mark.asyncio
async def test_arxiv_client_parses_atom_xml_and_rejects_xxe() -> None:
    atom_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
      <entry>
        <id>http://arxiv.org/abs/2401.12345v1</id>
        <published>2024-01-22T18:00:00Z</published>
        <title>Fast Speculative Decoding</title>
        <summary>We measure median decode latency across batch sizes.</summary>
        <author><name>Ada Lovelace</name></author>
        <link title="pdf" href="https://arxiv.org/pdf/2401.12345v1"
              rel="related" type="application/pdf"/>
        <arxiv:doi>10.48550/arXiv.2401.12345</arxiv:doi>
      </entry>
    </feed>"""

    def handler(request: httpx.Request) -> httpx.Response:
        assert "id_list=2401.12345v1" in str(request.url)
        return httpx.Response(200, text=atom_xml)

    settings = Settings(_env_file=None, arxiv_min_interval_sec=0.0)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = ArxivClient(http, settings, AsyncRateLimiter(0.0))
        meta = await client.fetch_by_arxiv_id("arXiv:2401.12345v1")

    assert meta.title == "Fast Speculative Decoding"
    assert meta.identifiers.arxiv_id == "2401.12345v1"
    assert meta.identifiers.doi == "10.48550/arxiv.2401.12345"
    assert meta.year == 2024
    assert meta.authors[0].name == "Ada Lovelace"
    assert meta.oa_status.is_oa is True
    assert meta.oa_status.oa_url == "https://arxiv.org/pdf/2401.12345v1"


@pytest.mark.asyncio
async def test_crossref_and_openalex_extract_metadata_and_retraction() -> None:
    crossref_payload: dict[str, Any] = {
        "message": {
            "DOI": "10.1000/test-doi",
            "title": ["Quantized Serving Study"],
            "author": [
                {"given": "Grace", "family": "Hopper", "ORCID": "https://orcid.org/0000-0001"}
            ],
            "container-title": ["NeurIPS"],
            "type": "proceedings-article",
            "published-online": {"date-parts": [[2025, 5, 1]]},
            "update-to": [{"type": "retraction", "label": "Retraction notice"}],
        }
    }
    openalex_payload: dict[str, Any] = {
        "id": "https://openalex.org/W4399999999",
        "doi": "https://doi.org/10.1000/test-doi",
        "title": "Quantized Serving Study",
        "publication_year": 2025,
        "is_retracted": True,
        "open_access": {"is_oa": True, "oa_url": "https://example.org/paper.pdf"},
        "abstract_inverted_index": {"Quantized": [0], "KV": [1], "serving.": [2]},
    }
    unpaywall_payload: dict[str, Any] = {
        "is_oa": True,
        "best_oa_location": {
            "url_for_pdf": "https://example.org/best.pdf",
            "license": "cc-by",
        },
    }

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "api.crossref.org" in url:
            return httpx.Response(200, content=json.dumps(crossref_payload))
        if "api.openalex.org" in url:
            return httpx.Response(200, content=json.dumps(openalex_payload))
        if "api.unpaywall.org" in url:
            return httpx.Response(200, content=json.dumps(unpaywall_payload))
        return httpx.Response(404)

    settings = Settings(
        _env_file=None,
        crossref_mailto="research@example.org",
        unpaywall_email="research@example.org",
    )
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        cr = CrossrefClient(http, settings)
        oa = OpenAlexClient(http, settings)
        upw = UnpaywallClient(http, settings)

        cr_meta = await cr.fetch_by_doi("10.1000/test-doi")
        oa_meta = await oa.fetch_by_doi("10.1000/test-doi")
        oa_info = await upw.lookup_oa("10.1000/test-doi")

    assert cr_meta.retraction.is_retracted is True
    assert cr_meta.authors[0].name == "Grace Hopper"
    assert oa_meta.abstract == "Quantized KV serving."
    assert oa_meta.identifiers.openalex_id == "W4399999999"
    assert oa_info is not None
    assert oa_info.oa_url == "https://example.org/best.pdf"
    assert oa_info.license == "cc-by"


@pytest.mark.asyncio
async def test_crossref_raises_not_found_on_404() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(404)

    settings = Settings(_env_file=None)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        cr = CrossrefClient(http, settings)
        with pytest.raises(PaperNotFoundError):
            await cr.fetch_by_doi("10.1000/missing")
