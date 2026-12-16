from typing import Literal

from app.research.chunk_retriever import RetrievedPassage
from app.research.claim_verifier import verify_claims_and_repair
from app.research.coverage import EvidenceCoverageEvaluator
from app.research.planner import build_research_plan
from app.research.query_understanding import StructuredQueryUnderstanding


def _p(
    pid: str, text: str, *, ev_type: Literal["full_text", "abstract"] = "full_text"
) -> RetrievedPassage:
    return RetrievedPassage(
        passage_id=pid,
        paper_id=f"paper-{pid}",
        paper_title=f"Study {pid}",
        text=text,
        evidence_type=ev_type,
        score=0.9,
    )


def test_claim_verification_false_acceptance_and_rejection_rates() -> None:
    passages = [
        _p(
            "p-vllm",
            "PagedAttention achieves 2.2x higher throughput than FasterTransformer on Llama-13B "
            "using A100 GPUs in FP16 without degrading perplexity.",
        ),
        _p(
            "p-accord",
            "In ACCORD of 10,251 type 2 diabetes patients, intensive systolic BP <120 mmHg "
            "did not significantly reduce primary composite MACE vs <140 mmHg.",
        ),
        _p(
            "p-abs",
            "Speculative decoding yielded 1.8x speedup on T5-XXL in this abstract.",
            ev_type="abstract",
        ),
    ]

    # Positive supported cases (should be accepted)
    positives = [
        (
            "PagedAttention achieves 2.2x higher throughput than FasterTransformer on Llama-13B "
            "using A100 in FP16.",
            "supporting",
            ["p-vllm"],
        ),
        (
            "In ACCORD type 2 diabetes patients, systolic BP <120 mmHg did not significantly "
            "reduce primary MACE vs <140 mmHg.",
            "supporting",
            ["p-accord"],
        ),
    ]
    # Adversarial unsupported cases (should be rejected by deterministic verifier)
    negatives = [
        # Incorrect numerical value
        (
            "PagedAttention achieves 4.5x higher throughput on A100 in FP16.",
            "supporting",
            ["p-vllm"],
        ),
        # Incorrect unit (2.2 ms vs 2.2x)
        (
            "PagedAttention achieves 2.2 ms latency on A100 in FP16.",
            "supporting",
            ["p-vllm"],
        ),
        # Negation reversal
        (
            "In ACCORD type 2 diabetes patients, systolic BP <120 mmHg significantly reduced "
            "primary MACE vs <140 mmHg.",
            "supporting",
            ["p-accord"],
        ),
        # Unsupported universal generalisation
        (
            "PagedAttention always eliminates all memory overhead in all models.",
            "supporting",
            ["p-vllm"],
        ),
        # Misrepresented experimental conditions (H100 FP8 vs A100 FP16)
        (
            "PagedAttention achieves 2.2x higher throughput on H100 in FP8.",
            "supporting",
            ["p-vllm"],
        ),
        # Fabricated citation ID
        (
            "PagedAttention achieves 2.2x higher throughput.",
            "supporting",
            ["p-fabricated-999"],
        ),
    ]

    _, _, _, pos_outcomes, _ = verify_claims_and_repair(
        claims=positives, passages=passages, max_repairs=2
    )
    _, _, _, neg_outcomes, _ = verify_claims_and_repair(
        claims=negatives, passages=passages, max_repairs=2
    )

    false_rejections = sum(1 for o in pos_outcomes if o.status != "supported")
    false_acceptances = sum(1 for o in neg_outcomes if o.status == "supported")

    frr = false_rejections / len(positives)
    far = false_acceptances / len(negatives)
    assert frr == 0.0, f"Unexpected false rejections: {pos_outcomes}"
    assert far == 0.0, f"Unexpected false acceptances: {neg_outcomes}"

    # Abstract-only limitation preserved
    _, _, abs_cites, abs_outcomes, _ = verify_claims_and_repair(
        claims=[("Speculative decoding yielded 1.8x speedup on T5-XXL.", "supporting", ["p-abs"])],
        passages=passages,
        max_repairs=1,
    )
    assert abs_outcomes[0].status == "supported"
    assert abs_cites[0].evidence_type == "abstract"


def test_research_loop_multi_iteration_gap_detection_and_early_stop() -> None:
    evaluator = EvidenceCoverageEvaluator()
    understanding = StructuredQueryUnderstanding(
        domain="ai_cs",
        intent="comparative_research",
        concepts=["FP8", "BF16", "TPOT", "throughput", "H100", "Llama-3 8B"],
        search_queries=["FP8 BF16 TPOT H100 Llama-3 8B"],
    )

    # 1. Quick profile with sufficient passages stops in 1 iteration
    quick_plan = build_research_plan(understanding, profile="quick")
    sufficient_passages = [
        _p(
            f"s-{i}",
            f"On H100 Llama-3 8B, FP8 TPOT p50 is {8+i} ms and "
            f"throughput is {900+i*10} tok/s vs BF16 baseline comparison.",
        )
        for i in range(4)
    ]
    question = "Compare FP8 vs BF16 TPOT p50 and throughput on H100 Llama-3 8B"
    cov_quick = evaluator.evaluate(
        question=question,
        understanding=understanding,
        plan=quick_plan,
        passages=sufficient_passages,
        profile="quick",
    )
    assert cov_quick.sufficient is True

    # 2. Deep profile with incomplete initial evidence detects gaps and generates refinement queries
    deep_plan = build_research_plan(understanding, profile="deep")
    sparse_passages = [
        _p("d-1", "FP8 uses 8-bit floating point arithmetic.")
    ]
    cov_iter1 = evaluator.evaluate(
        question=question,
        understanding=understanding,
        plan=deep_plan,
        passages=sparse_passages,
        profile="deep",
    )
    assert cov_iter1.sufficient is False
    assert len(cov_iter1.gaps) >= 1

    refinements = evaluator.generate_refinement_queries(
        question=question,
        understanding=understanding,
        coverage=cov_iter1,
        executed_queries=list(understanding.search_queries),
        max_queries=2,
    )
    assert len(refinements) >= 1

    # After iteration 2 adds richer passages, coverage improves
    enriched = sparse_passages + sufficient_passages
    cov_iter2 = evaluator.evaluate(
        question=question,
        understanding=understanding,
        plan=deep_plan,
        passages=enriched,
        profile="deep",
    )
    assert len(cov_iter2.covered_concepts) > len(cov_iter1.covered_concepts)
    assert cov_iter2.source_diversity > cov_iter1.source_diversity
    assert len(cov_iter2.missing_dimensions) < len(cov_iter1.missing_dimensions)
    assert cov_iter2.quantitative_evidence_count > cov_iter1.quantitative_evidence_count
