from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pymupdf
import pytest

from app.core.config import Settings
from app.core.security import SsrfBlockedError
from app.ingestion.acquisition import ArtifactAcquisitionService
from app.ingestion.parser import parse_jats_xml_to_chunks, parse_pdf_to_chunks
from app.models.paper import OpenAccessInfo, PaperDocument, PaperIdentifiers
from app.repositories.artifacts import ArtifactRepository


def _build_real_test_pdf_bytes() -> bytes:
    """Create a genuine multi-element vector PDF with DOI text and a ruled table."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text(
        (72, 72),
        "Speculative Decoding Benchmark (DOI: 10.48550/arXiv.2401.12345)",
        fontsize=12,
    )
    page.insert_text(
        (72, 105),
        "Section 4.2 reports 18.4 ms/tok TPOT on 8x H100 SXM in BF16.",
        fontsize=10,
    )
    # Draw crisp ruled grid so pdfplumber detects structured rows & cell coordinates
    x_cols = [72, 220, 340, 480]
    y_rows = [160, 190, 220]
    for y in y_rows:
        page.draw_line((x_cols[0], y), (x_cols[-1], y))
    for x in x_cols:
        page.draw_line((x, y_rows[0]), (x, y_rows[-1]))
    page.insert_text((80, 180), "System", fontsize=9)
    page.insert_text((228, 180), "Precision", fontsize=9)
    page.insert_text((348, 180), "TPOT p50", fontsize=9)
    page.insert_text((80, 210), "SpecDec 70B", fontsize=9)
    page.insert_text((228, 210), "BF16", fontsize=9)
    page.insert_text((348, 210), "18.4 ms/tok", fontsize=9)

    data = doc.tobytes()
    doc.close()
    return data


def test_parse_pdf_and_jats_preserve_tables_and_coordinates() -> None:
    pdf_bytes = _build_real_test_pdf_bytes()
    page_count, chunks = parse_pdf_to_chunks("paper-1", "art-1", pdf_bytes)

    assert page_count == 1
    assert any(chunk.kind == "section_text" and chunk.bbox is not None for chunk in chunks)
    table_chunks = [chunk for chunk in chunks if chunk.kind == "table"]
    assert len(table_chunks) == 1
    assert table_chunks[0].table_data is not None
    assert "SpecDec 70B" in table_chunks[0].text
    assert "18.4 ms/tok" in table_chunks[0].text

    jats_xml = b"""<article>
      <body>
        <sec>
          <title>4 Latency Results</title>
          <p>Median decode latency reached <inline-formula>18.4</inline-formula> ms/tok.</p>
          <table-wrap id="tab2">
            <label>Table 2</label>
            <caption><p>BF16 continuous batching runs.</p></caption>
            <table>
              <thead><tr><th>System</th><th>TPOT</th></tr></thead>
              <tbody><tr><td>Engine A</td><td>18.4 ms/tok</td></tr></tbody>
            </table>
          </table-wrap>
        </sec>
      </body>
    </article>"""
    jats_chunks = parse_jats_xml_to_chunks("paper-1", "art-2", jats_xml)
    assert any(c.kind == "section_text" and "18.4 ms/tok" in c.text for c in jats_chunks)
    assert any(c.kind == "table" and "Engine A" in c.text for c in jats_chunks)


@pytest.mark.asyncio
async def test_acquisition_downloads_verifies_and_deduplicates(tmp_path: Path) -> None:
    pdf_bytes = _build_real_test_pdf_bytes()
    stored: list[dict[str, Any]] = []

    art_col = MagicMock()
    chunk_col = MagicMock()

    async def find_one_fn(query: dict[str, Any]) -> dict[str, Any] | None:
        return next(
            (
                d
                for d in stored
                if d["paper_id"] == query.get("paper_id") and d["sha256"] == query.get("sha256")
            ),
            None,
        )

    art_col.find_one = AsyncMock(side_effect=find_one_fn)
    art_col.insert_one = AsyncMock(side_effect=lambda doc: stored.append(doc))
    art_col.update_one = AsyncMock()
    chunk_col.insert_many = AsyncMock()

    db = MagicMock()
    db.__getitem__.side_effect = lambda name: art_col if name == "source_artifacts" else chunk_col

    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == "https://arxiv.org/pdf/2401.12345.pdf":
            return httpx.Response(
                200,
                content=pdf_bytes,
                headers={"content-type": "application/pdf"},
            )
        if str(request.url) == "https://evil.redirect.test/start":
            return httpx.Response(302, headers={"location": "http://169.254.169.254/latest"})
        return httpx.Response(404)

    async def public_resolver(_host: str, _port: int) -> list[str]:
        return ["128.84.21.199"]

    settings = Settings(_env_file=None, artifact_storage_dir=tmp_path)
    paper = PaperDocument(
        canonical_key="doi:10.48550/arxiv.2401.12345",
        identifiers=PaperIdentifiers(
            doi="10.48550/arXiv.2401.12345",
            arxiv_id="2401.12345",
        ),
        title="Speculative Decoding Benchmark",
        oa_status=OpenAccessInfo(is_oa=True, oa_url="https://arxiv.org/pdf/2401.12345.pdf"),
    )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        service = ArtifactAcquisitionService(
            http=http,
            settings=settings,
            repo=ArtifactRepository(db),
            url_resolver=public_resolver,
        )
        artifact, created = await service.acquire_for_paper(paper)
        assert created is True
        assert artifact.match_verification.verified_by_doi is True
        assert artifact.match_verification.method == "doi_exact"

        with pytest.raises(SsrfBlockedError):
            await service.download_verified_bytes("https://evil.redirect.test/start")
