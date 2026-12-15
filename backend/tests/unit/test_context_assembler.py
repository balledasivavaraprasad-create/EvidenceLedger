from app.research.chunk_retriever import RetrievedPassage
from app.research.context_assembler import (
    ContextAssembler,
    TokenBudgetManager,
    _compress_passage_text,
)
from app.research.state import ResearchDimension, ResearchPlan


def test_compression_preserves_numbers_units_and_negations() -> None:
    long_text = (
        "Background text about general transformer serving architectures and deployment. "
        "We evaluated Llama-3-8B on an H100 GPU with batch size 16. "
        "Speculative decoding reduced TPOT from 28.5 ms/tok to 17.8 ms/tok (1.6x speedup). "
        "However, there was no significant improvement when batch size exceeded 64 (n=120)."
    )
    compressed = _compress_passage_text(long_text, max_tokens=45)
    assert "17.8 ms/tok" in compressed or "28.5 ms/tok" in compressed
    assert "no significant" in compressed or "1.6x" in compressed


def test_context_assembler_deduplicates_and_enforces_token_budget() -> None:
    assembler = ContextAssembler()
    budget = TokenBudgetManager(max_context_tokens=3000)

    p1 = RetrievedPassage(
        passage_id="p1:0",
        paper_id="p1",
        paper_title="Paper One",
        section="Results",
        evidence_type="full_text",
        text="Speculative decoding achieves 2.1x speedup on Llama-3-8B FP8.",
        score=0.95,
    )
    p1_dup = RetrievedPassage(
        passage_id="p1:1",
        paper_id="p1",
        paper_title="Paper One",
        section="Abstract",
        evidence_type="abstract",
        text="Speculative decoding achieves 2.1x speedup on Llama-3-8B FP8!",
        score=0.80,
    )
    p2 = RetrievedPassage(
        passage_id="p2:0",
        paper_id="p2",
        paper_title="Paper Two",
        section="Evaluation",
        evidence_type="full_text",
        text="Draft acceptance rate drops under high temperature sampling (0.42 vs 0.78).",
        score=0.88,
    )
    plan = ResearchPlan(
        complexity="multi_dimension",
        dimensions=[ResearchDimension(name="Throughput & latency", required=True)],
    )
    ctx = assembler.assemble(
        question="How does speculative decoding affect latency?",
        plan=plan,
        passages=[p1, p1_dup, p2],
        budget_manager=budget,
        profile="deep",
    )
    assert ctx.dropped_duplicates == 1
    assert len(ctx.selected_passages) == 2
    assert "<untrusted_source_document" in ctx.prompt
    assert ctx.context_tokens_estimated <= budget.allocate(profile="deep").total_budget_tokens

    budget.record_call(
        prompt_text=ctx.prompt,
        output_text='{"research_summary": "ok"}',
        measured_prompt_tokens=420,
        measured_output_tokens=85,
    )
    assert budget.usage.model_calls == 1
    assert budget.usage.measured is True
    assert budget.usage.total_tokens == 505
