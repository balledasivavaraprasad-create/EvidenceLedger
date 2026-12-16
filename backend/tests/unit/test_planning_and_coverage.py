from app.research.chunk_retriever import RetrievedPassage
from app.research.coverage import EvidenceCoverageEvaluator
from app.research.planner import build_research_plan
from app.research.query_understanding import _deterministic_understand


def test_query_understanding_classifies_intents_and_constraints_without_inventing() -> None:
    u_quant = _deterministic_understand(
        "How does speculative decoding affect TTFT and TPOT throughput on LLM serving since 2023?"
    )
    assert u_quant.domain == "ai_cs"
    assert u_quant.intent == "quantitative_research"
    assert u_quant.constraints.publication_year_from == 2023
    assert "TTFT" in u_quant.constraints.evaluation_metrics
    assert "TPOT" in u_quant.constraints.evaluation_metrics
    assert u_quant.comparator == ""

    u_lookup = _deterministic_understand("Explain DOI 10.48550/arxiv.2302.01318")
    assert u_lookup.intent == "exact_paper_lookup"

    u_contra = _deterministic_understand("What contradictory evidence exists on FP8 quantization?")
    assert u_contra.intent == "contradictory_evidence"


def test_planner_keeps_simple_queries_compact_and_expands_deep_multi_dimension() -> None:
    simple_u = _deterministic_understand("What is PagedAttention?")
    simple_plan = build_research_plan(simple_u, profile="quick")
    assert simple_plan.complexity == "simple"
    assert simple_plan.requires_multi_iteration is False
    assert len(simple_plan.dimensions) == 1

    deep_u = _deterministic_understand(
        "Compare speculative decoding versus standard decoding on TTFT and throughput."
    )
    deep_plan = build_research_plan(deep_u, profile="deep")
    assert deep_plan.complexity == "multi_dimension"
    assert deep_plan.requires_multi_iteration is True
    assert len(deep_plan.dimensions) >= 3


def test_coverage_evaluator_detects_gaps_and_prevents_duplicate_refinement_queries() -> None:
    u = _deterministic_understand(
        "Compare speculative decoding versus standard decoding on TTFT and throughput."
    )
    plan = build_research_plan(u, profile="deep")
    evaluator = EvidenceCoverageEvaluator()

    partial_passages = [
        RetrievedPassage(
            passage_id="p1:0",
            paper_id="p1",
            paper_title="Draft Models Overview",
            text="Speculative decoding uses a smaller draft model to propose candidate tokens.",
            evidence_type="abstract",
        )
    ]
    cov = evaluator.evaluate(
        question="Compare speculative decoding versus standard decoding on TTFT and throughput.",
        understanding=u,
        plan=plan,
        passages=partial_passages,
        profile="deep",
    )
    assert cov.sufficient is False
    assert len(cov.missing_dimensions) >= 1
    assert any("Abstract-only" in g for g in cov.gaps)

    executed = ["speculative decoding TTFT throughput", "speculative decoding"]
    refinements = evaluator.generate_refinement_queries(
        question="Compare speculative decoding versus standard decoding on TTFT and throughput.",
        understanding=u,
        coverage=cov,
        executed_queries=executed,
        max_queries=2,
    )
    assert len(refinements) >= 1
    assert all(q not in executed for q in refinements)
