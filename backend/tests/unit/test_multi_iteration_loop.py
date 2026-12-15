from typing import Any, cast

import pytest

from app.core.config import Settings
from app.literature.models.records import PaperAccessRightsDocument
from app.literature.schemas.literature import LiteratureSearchResponse, UnifiedRankedPaper
from app.models.paper import PaperDocument, PaperIdentifiers
from app.models.workspace import ResearchRunDocument
from app.research.orchestrator import UnifiedResearchOrchestrator


class _FakeCol:
    def __init__(self) -> None:
        self.docs: dict[str, dict[str, Any]] = {}

    async def insert_one(self, doc: dict[str, Any]) -> None:
        self.docs[str(doc.get("_id") or len(self.docs) + 1)] = dict(doc)

    async def find_one(self, query: dict[str, Any]) -> dict[str, Any] | None:
        doc_id = str(query.get("_id", ""))
        row = self.docs.get(doc_id)
        return dict(row) if row else None

    async def update_one(self, query: dict[str, Any], update: dict[str, Any]) -> Any:
        doc_id = str(query.get("_id", ""))
        row = self.docs.get(doc_id)
        if not row:
            return type("Res", (), {"matched_count": 0, "modified_count": 0})()
        for k, v in dict(update.get("$set", {})).items():
            row[k] = v
        return type("Res", (), {"matched_count": 1, "modified_count": 1})()

    async def count_documents(self, _query: dict[str, Any]) -> int:
        return 0

    def find(self, *_args: Any, **_kwargs: Any) -> Any:
        class _Cur:
            def sort(self, *_a: Any, **_kw: Any) -> "_Cur":
                return self

            def limit(self, *_a: Any, **_kw: Any) -> "_Cur":
                return self

            async def to_list(self, length: int = 100) -> list[dict[str, Any]]:
                del length
                return []

        return _Cur()


class _FakeDb:
    def __init__(self) -> None:
        self.cols: dict[str, _FakeCol] = {}

    def __getitem__(self, name: str) -> _FakeCol:
        return self.cols.setdefault(name, _FakeCol())


@pytest.mark.asyncio
async def test_deep_research_executes_multiple_iterations_when_evidence_insufficient() -> None:
    db = _FakeDb()
    run = ResearchRunDocument(
        id="run-multi-1",
        owner_user_id="user-1",
        question="Compare speculative decoding versus standard decoding on TTFT and throughput.",
        execution_profile="deep",
    )
    await db["research_runs"].insert_one(run.to_mongo())

    p1 = PaperDocument(
        id="p1",
        canonical_key="doi:10.1000/p1",
        identifiers=PaperIdentifiers(doi="10.1000/p1"),
        title="Speculative Decoding Intro",
        abstract="Speculative decoding uses a draft model for candidate tokens.",
    )
    p2 = PaperDocument(
        id="p2",
        canonical_key="doi:10.1000/p2",
        identifiers=PaperIdentifiers(doi="10.1000/p2"),
        title="TTFT & Throughput Benchmarks",
        abstract=(
            "Compared to standard decoding, speculative decoding improves throughput by 2.1x "
            "and maintains TTFT under batch size 16 on H100."
        ),
    )

    orch = UnifiedResearchOrchestrator(
        db=cast(Any, db),
        settings=Settings(gemini_api_key=None, enable_pinecone=False),
        registry=cast(Any, object()),
        http_client=object(),
    )

    async def _empty_local(**_kwargs: Any) -> tuple[list[PaperDocument], int]:
        return [], 0

    orch._search_repo.search_papers = _empty_local  # type: ignore[method-assign]

    calls = 0

    async def _stepped_search(req: Any, owner_user_id: Any = None) -> LiteratureSearchResponse:
        nonlocal calls
        del owner_user_id
        calls += 1
        # Initial 2 query variants only find p1 (abstract-only intro);
        # refinement query (iteration >= 2, calls >= 3) discovers p2!
        if calls <= 2:
            items = [
                UnifiedRankedPaper(
                    paper=p1,
                    access_rights=PaperAccessRightsDocument(paper_id=p1.id),
                    relevance_score=5.0,
                )
            ]
        else:
            items = [
                UnifiedRankedPaper(
                    paper=p2,
                    access_rights=PaperAccessRightsDocument(paper_id=p2.id),
                    relevance_score=7.0,
                )
            ]
        return LiteratureSearchResponse(
            search_id="s1",
            query=req.query,
            domain="interdisciplinary",
            items=items,
            total_results=len(items),
        )

    orch._lit_search.search = _stepped_search  # type: ignore[method-assign]

    done = await orch.execute_run(run)
    assert done.current_iteration >= 2
    assert done.loop_termination_reason == "coverage_sufficient"
    assert len(done.paper_ids) == 2
