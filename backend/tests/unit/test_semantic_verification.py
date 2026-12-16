from typing import Any

import pytest

from app.core.config import Settings
from app.inference.gateway import InferenceResponse
from app.research.chunk_retriever import RetrievedPassage
from app.research.claim_verifier import apply_selective_semantic_verification
from app.research.state import ClaimVerificationOutcome


@pytest.mark.asyncio
async def test_selective_semantic_verification_removes_unentailed_claims_in_single_batch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    p = RetrievedPassage(
        passage_id="p1:0",
        paper_id="p1",
        paper_title="Speculative Decoding",
        text="Speculative decoding accelerates decoding on small batch sizes.",
        evidence_type="full_text",
    )
    outcomes = [
        ClaimVerificationOutcome(
            claim_index=0,
            claim_text="Speculative decoding accelerates decoding on small batch sizes.",
            status="supported",
            cited_passage_ids=["p1:0"],
        ),
        ClaimVerificationOutcome(
            claim_index=1,
            claim_text="Speculative decoding reduces training cost by half.",
            status="supported",
            cited_passage_ids=["p1:0"],
        ),
    ]

    class _FakeGw:
        async def generate_structured(self, req: Any, *, response_schema: Any) -> tuple[Any, Any]:
            del req
            parsed = response_schema.model_validate(
                {
                    "verdicts": [
                        {"claim_index": 0, "verdict": "supported", "reason": "Direct match"},
                        {
                            "claim_index": 1,
                            "verdict": "insufficient_evidence",
                            "reason": "Training cost not mentioned",
                        },
                    ]
                }
            )
            return parsed, InferenceResponse(text="{}", model_used="gemini-2.5-flash-lite")

    monkeypatch.setattr(
        "app.research.claim_verifier.get_inference_gateway", lambda _s: _FakeGw()
    )

    updated, removed = await apply_selective_semantic_verification(
        outcomes=outcomes,
        passages=[p],
        settings=Settings(gemini_api_key="test-key-placeholder"),
    )
    assert removed == 1
    assert updated[0].status == "supported"
    assert updated[1].status == "removed"
