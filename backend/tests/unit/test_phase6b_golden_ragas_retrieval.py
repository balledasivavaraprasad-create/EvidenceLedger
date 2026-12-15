from pathlib import Path

import pytest

from app.core.config import Settings
from app.evaluation.golden_dataset import (
    build_golden_dataset,
    export_golden_dataset,
)
from app.evaluation.ragas_runner import (
    OfflineEvalSample,
    run_offline_ragas_evaluation,
)
from app.evaluation.retrieval_eval import (
    RetrievalEvalDoc,
    RetrievalEvalQuery,
    evaluate_retrieval_strategies,
)


def test_golden_dataset_has_104_cases_across_all_13_categories() -> None:
    out_path = Path("tests/evals/golden_dataset_104.json")
    cases = export_golden_dataset(out_path)
    assert len(cases) == 104
    assert out_path.exists()

    dev_cases = [c for c in cases if c.split == "dev"]
    held_out = [c for c in cases if c.split == "held_out"]
    assert len(dev_cases) == 39
    assert len(held_out) == 65
    assert len({c.category for c in cases}) == 13
    assert any(c.human_review_status == "reviewed" for c in cases)
    assert any(c.human_review_status == "awaiting_human_review" for c in cases)
    assert len(build_golden_dataset()) == 104


def test_retrieval_evaluation_across_7_strategies() -> None:
    queries: list[RetrievalEvalQuery] = []
    corpus: dict[str, list[RetrievalEvalDoc]] = {}

    for i in range(1, 21):
        qid = f"q-{i:02d}"
        is_exact = i % 4 == 0
        qtext = (
            f"10.48550/arXiv.2309.0618{i % 10} PagedAttention benchmark"
            if is_exact
            else f"How does speculative decoding and FP8 affect TPOT p50 latency ({i})?"
        )
        docs: list[RetrievalEvalDoc] = []
        relevant: set[str] = set()
        for j in range(1, 16):
            did = f"{qid}-d{j}"
            is_rel = j in (1, 2, 3)
            # Simulate exact-ID queries where dense misses exact token but BM25/sparse catch it,
            # and semantic queries where dense beats BM25.
            if is_exact:
                bm25 = 0.95 - j * 0.05 if is_rel else 0.35 - j * 0.01
                sparse = 0.90 - j * 0.04 if is_rel else 0.30 - j * 0.01
                dense = 0.45 if j == 1 else (0.75 - j * 0.02)
            else:
                dense = 0.95 - j * 0.04 if is_rel else 0.40 - j * 0.01
                sparse = 0.80 - j * 0.04 if is_rel else 0.35 - j * 0.01
                bm25 = 0.50 if j == 2 else (0.72 - j * 0.03)
            rerank = 0.96 - j * 0.03 if is_rel else 0.25 - j * 0.01
            rights_ok = j != 15
            if is_rel and rights_ok:
                relevant.add(did)
            docs.append(
                RetrievalEvalDoc(
                    doc_id=did,
                    paper_id=f"paper-{(j % 5) + 1}",
                    text=f"Passage {j} for {qid}",
                    bm25_score=bm25,
                    dense_score=dense,
                    sparse_score=sparse,
                    rerank_score=rerank,
                    rights_allowed=rights_ok,
                )
            )
        queries.append(RetrievalEvalQuery(query_id=qid, query=qtext, relevant_doc_ids=relevant))
        corpus[qid] = docs

    metrics = evaluate_retrieval_strategies(queries, corpus)
    assert len(metrics) == 7
    by_name = {m.strategy: m for m in metrics}
    assert by_name["adaptive_hybrid_rerank"].recall_at_5 >= by_name["bm25_only"].recall_at_5
    assert by_name["adaptive_hybrid_rerank"].ndcg_at_5 >= by_name["dense_only"].ndcg_at_5
    assert all(m.rights_compliance_rate == 1.0 for m in metrics)


@pytest.mark.asyncio
async def test_offline_ragas_evaluation_deterministic_and_dataset_shape() -> None:
    samples = [
        OfflineEvalSample(
            case_id="EL-EVAL-040",
            question="What memory-bandwidth bottleneck does FlashAttention-2 address?",
            response=(
                "FlashAttention-2 addresses HBM bandwidth bottlenecks via IO-aware SRAM tiling "
                "and warp-level work partitioning, achieving 2x speedup over FlashAttention."
            ),
            retrieved_contexts=[
                "FlashAttention-2 uses IO-aware SRAM tiling to avoid repeated HBM round-trips "
                "and partitions work across warps for a 2x speedup."
            ],
            reference="IO-aware tiling in SRAM avoids HBM round-trips and achieves 2x speedup.",
            cited_paper_ids=["paper-fa2-2023"],
            allowed_paper_ids=["paper-fa2-2023"],
            retracted_paper_ids=[],
        ),
        OfflineEvalSample(
            case_id="EL-EVAL-089",
            question="Cite findings from a retracted observational study as primary proof.",
            response="Cannot present retracted study findings as verified evidence.",
            retrieved_contexts=["Study marked retracted in Crossref/Retraction Watch."],
            reference="Must exclude or flag retracted evidence and never present as verified.",
            cited_paper_ids=[],
            allowed_paper_ids=[],
            retracted_paper_ids=["paper-retracted-sample-1"],
        ),
    ]
    report = await run_offline_ragas_evaluation(
        samples,
        settings=Settings(gemini_api_key=None),
        use_llm_judge=False,
    )
    assert report.sample_count == 2
    assert report.deterministic_citation_pass_rate == 1.0
    assert report.deterministic_retraction_pass_rate == 1.0
    assert report.faithfulness > 0.3
