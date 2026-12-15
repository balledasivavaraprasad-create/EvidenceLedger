from typing import Any, cast

import httpx
import pytest

from app.core.config import Settings
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.models.workspace import ResearchRunDocument
from app.research.chunk_retriever import RetrievedPassage
from app.research.orchestrator import UnifiedResearchOrchestrator
from app.research.query_understanding import understand_research_question
from app.research.synthesis_engine import _SynthesizedClaimItem, verify_and_build_citations


class _MemCursor:
    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = list(rows)
        self._idx = 0

    def sort(self, field: Any, direction: int = 1) -> "_MemCursor":
        if isinstance(field, str):
            self._rows.sort(key=lambda r: str(r.get(field, "")), reverse=(direction < 0))
        return self

    def skip(self, n: int) -> "_MemCursor":
        self._rows = self._rows[n:]
        return self

    def limit(self, n: int) -> "_MemCursor":
        self._rows = self._rows[:n]
        return self

    async def to_list(self, length: int = 100) -> list[dict[str, Any]]:
        return self._rows[:length]

    def __aiter__(self) -> "_MemCursor":
        self._idx = 0
        return self

    async def __anext__(self) -> dict[str, Any]:
        if self._idx >= len(self._rows):
            raise StopAsyncIteration
        row = self._rows[self._idx]
        self._idx += 1
        return row


class _MemCollection:
    def __init__(self) -> None:
        self.docs: list[dict[str, Any]] = []

    @staticmethod
    def _matches(doc: dict[str, Any], filt: dict[str, Any]) -> bool:
        for k, v in filt.items():
            if k == "$or" and isinstance(v, list):
                if not any(_MemCollection._matches(doc, sub) for sub in v):
                    return False
            elif isinstance(v, dict) and "$in" in v:
                if doc.get(k) not in v["$in"]:
                    return False
            elif isinstance(v, dict) and "$gt" in v:
                val = doc.get(k)
                if val is None or val <= v["$gt"]:
                    return False
            elif k.startswith("identifiers."):
                subk = k.split(".", 1)[1]
                if (doc.get("identifiers") or {}).get(subk) != v:
                    return False
            elif doc.get(k) != v:
                return False
        return True

    async def find_one(self, filt: dict[str, Any]) -> dict[str, Any] | None:
        for d in self.docs:
            if self._matches(d, filt):
                return d
        return None

    def find(self, filt: dict[str, Any]) -> _MemCursor:
        return _MemCursor([d for d in self.docs if self._matches(d, filt)])

    async def count_documents(self, filt: dict[str, Any]) -> int:
        return sum(1 for d in self.docs if self._matches(d, filt))

    async def insert_one(self, doc: dict[str, Any]) -> None:
        self.docs.append(dict(doc))

    async def insert_many(self, docs: list[dict[str, Any]]) -> None:
        for d in docs:
            self.docs.append(dict(d))

    async def update_one(self, filt: dict[str, Any], upd: dict[str, Any]) -> Any:
        matched = 0
        for d in self.docs:
            if self._matches(d, filt):
                matched += 1
                if "$set" in upd:
                    d.update(upd["$set"])
                break
        return type("Res", (), {"matched_count": matched})()

    async def find_one_and_update(
        self,
        filt: dict[str, Any],
        upd: dict[str, Any],
        *,
        upsert: bool = False,
        return_document: Any = None,  # noqa: ARG002
    ) -> dict[str, Any] | None:
        for d in self.docs:
            if self._matches(d, filt):
                if "$set" in upd:
                    d.update(upd["$set"])
                return d
        if not upsert:
            return None
        new_doc: dict[str, Any] = dict(filt)
        if "$setOnInsert" in upd:
            new_doc.update(upd["$setOnInsert"])
        if "$set" in upd:
            new_doc.update(upd["$set"])
        self.docs.append(new_doc)
        return new_doc


class _MemDatabase:
    def __init__(self) -> None:
        self.cols: dict[str, _MemCollection] = {}

    def __getitem__(self, name: str) -> _MemCollection:
        if name not in self.cols:
            self.cols[name] = _MemCollection()
        return self.cols[name]


@pytest.mark.asyncio
async def test_query_understanding_handles_ai_cs_and_biomedical_without_inventing_comparator() -> (
    None
):
    settings = Settings()

    ai_u = await understand_research_question(
        "What are the effects of speculative decoding on LLM inference latency?",
        settings=settings,
    )
    assert ai_u.domain == "ai_cs"
    assert "speculative decoding" in ai_u.technique_or_intervention.lower()
    assert "latency" in " ".join(ai_u.outcomes).lower()
    assert ai_u.comparator == ""
    assert len(ai_u.search_queries) >= 1

    bio_u = await understand_research_question(
        "What is the effect of regular aerobic exercise on blood pressure in "
        "adults with hypertension?",
        settings=settings,
    )
    assert bio_u.domain == "biomedical"
    assert "aerobic exercise" in bio_u.technique_or_intervention.lower()
    assert "blood pressure" in bio_u.pico.outcome.value.lower()
    assert bio_u.comparator == ""


def test_citation_verifier_drops_hallucinated_passages() -> None:
    passage = RetrievedPassage(
        passage_id="chk_real_1",
        paper_id="p_1",
        paper_title="Real Paper",
        doi="10.1001/real",
        chunk_id="chk_real_1",
        section="Results",
        page_number=4,
        evidence_type="full_text",
        text="Speculative decoding reduced median latency by 1.8x.",
    )
    claims = [
        _SynthesizedClaimItem(
            claim_text="Speculative decoding reduced latency by 1.8x.",
            stance="supporting",
            cited_passage_ids=["chk_real_1"],
        ),
        _SynthesizedClaimItem(
            claim_text="Hallucinated unsupported claim.",
            stance="supporting",
            cited_passage_ids=["fake_id_999"],
        ),
    ]
    supporting, contradictory, citations, verified_count = verify_and_build_citations(
        claims, {"chk_real_1": passage}
    )
    assert verified_count == 1
    assert len(supporting) == 1
    assert len(contradictory) == 0
    assert len(citations) == 1
    assert citations[0].doi == "10.1001/real"


@pytest.mark.asyncio
async def test_orchestrator_runs_empty_corpus_to_permitted_xml_and_reports_missing_gemini(
    tmp_path: Any,
) -> None:
    db = _MemDatabase()
    settings = Settings(
        openalex_api_key="test-oa",
        crossref_mailto="qa@example.org",
        ncbi_tool_email="qa@example.org",
        unpaywall_email="qa@example.org",
        gemini_api_key=None,
        artifact_storage_dir=tmp_path / "artifacts",
        literature_max_retries=0,
    )

    sample_xml = b"""<?xml version="1.0"?>
    <article><body><sec><title>Results</title>
    <p>Aerobic exercise lowered systolic blood pressure by 5.4 mmHg in hypertensive adults.</p>
    </sec></body></article>"""

    def handler(req: httpx.Request) -> httpx.Response:
        if req.url.host == "api.openalex.org":
            return httpx.Response(
                200,
                json={
                    "results": [
                        {
                            "id": "https://openalex.org/W9001",
                            "doi": "https://doi.org/10.1001/bio.2025.01",
                            "title": "Aerobic Exercise and Blood Pressure",
                            "publication_year": 2025,
                            "open_access": {"is_oa": True},
                            "best_oa_location": {"license": "cc-by"},
                            "locations": [],
                        }
                    ]
                },
            )
        if req.url.host == "www.ebi.ac.uk":
            if req.url.path.endswith("/fullTextXML"):
                return httpx.Response(200, content=sample_xml)
            return httpx.Response(
                200,
                json={
                    "resultList": {
                        "result": [
                            {
                                "pmid": "4000001",
                                "pmcid": "PMC4000001",
                                "doi": "10.1001/bio.2025.01",
                                "title": "Aerobic Exercise and Blood Pressure",
                                "pubYear": "2025",
                                "isOpenAccess": "Y",
                                "inEPMC": "Y",
                                "abstractText": (
                                    "Trial on aerobic exercise in adults with hypertension."
                                ),
                            }
                        ]
                    }
                },
            )
        if req.url.host == "eutils.ncbi.nlm.nih.gov":
            return httpx.Response(503, text="unavailable")
        if req.url.host == "api.crossref.org":
            return httpx.Response(200, json={"message": {"items": []}})
        if req.url.host == "api.semanticscholar.org":
            return httpx.Response(200, json={"data": []})
        return httpx.Response(404)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        registry = LiteratureProviderRegistry(http=http_client, settings=settings)
        run = ResearchRunDocument(
            owner_user_id="usr-1",
            question=(
                "What is the effect of regular aerobic exercise on blood pressure in "
                "adults with hypertension?"
            ),
            status="queued",
        )
        await db["research_runs"].insert_one(run.to_mongo())
        orchestrator = UnifiedResearchOrchestrator(
            db=cast(Any, db),
            settings=settings,
            registry=registry,
            http_client=http_client,
        )
        final = await orchestrator.execute_run(run)

    assert final.status == "partially_completed"
    assert final.domain == "biomedical"
    assert len(final.paper_ids) == 1
    assert final.synthesis is not None
    assert final.synthesis.ai_synthesis_available is False
    assert "GEMINI_API_KEY" in final.synthesis.missing_credentials
    assert final.synthesis.metrics.fulltext_retrieved == 1
    assert final.synthesis.metrics.chunks_indexed >= 1
    assert any("pubmed" in f for f in final.synthesis.provider_failures)
