from app.models.workspace import ResearchRunDocument
from app.research.state import (
    ExecutionBudgets,
    ResearchExecutionState,
    ToolExecutionRecord,
)


def test_execution_budgets_differentiate_quick_and_deep_profiles() -> None:
    quick = ExecutionBudgets.for_profile("quick")
    deep = ExecutionBudgets.for_profile("deep")
    assert quick.max_iterations == 1
    assert quick.max_context_tokens == 6000
    assert deep.max_iterations == 3
    assert deep.max_context_tokens == 12000
    assert deep.max_model_calls > quick.max_model_calls


def test_research_execution_state_stores_references_only_and_serializes_cleanly() -> None:
    state = ResearchExecutionState(
        run_id="run-123",
        owner_user_id="user-456",
        original_question="How does speculative decoding affect TPOT?",
        sanitized_question="How does speculative decoding affect TPOT?",
        domain="ai_cs",
        intent="quantitative_research",
        execution_profile="deep",
        candidate_paper_ids=["p1", "p2"],
        selected_passage_ids=["p1:0", "p2:1"],
        budgets=ExecutionBudgets.for_profile("deep"),
        tool_records=[
            ToolExecutionRecord(tool_id="literature_search", iteration=1, items_returned=2)
        ],
    )
    dumped = state.model_dump(mode="json")
    restored = ResearchExecutionState.model_validate(dumped)
    assert restored.checkpoint_version == 1
    assert restored.candidate_paper_ids == ["p1", "p2"]
    assert restored.selected_passage_ids == ["p1:0", "p2:1"]

    run_doc = ResearchRunDocument(
        id="run-123",
        owner_user_id="user-456",
        question="How does speculative decoding affect TPOT?",
        execution_profile="deep",
        execution_state=dumped,
    )
    assert run_doc.execution_profile == "deep"
    assert run_doc.execution_state is not None
