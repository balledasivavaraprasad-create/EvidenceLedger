from app.research.chunk_retriever import RetrievedPassage
from app.research.claim_verifier import verify_claims_and_repair


def test_claim_verifier_supports_repairs_and_removes_ungrounded_numbers() -> None:
    p1 = RetrievedPassage(
        passage_id="p1:0",
        paper_id="p1",
        paper_title="Speculative Decoding Study",
        text="Speculative decoding achieves 2.1x speedup on Llama-3-8B FP8 with H100.",
        evidence_type="full_text",
    )
    p2 = RetrievedPassage(
        passage_id="p2:0",
        paper_id="p2",
        paper_title="Batch Scaling Trade-offs",
        text="However, acceptance rate drops to 0.42 and throughput degrades under batch size 64.",
        evidence_type="full_text",
    )

    claims = [
        ("Speculative decoding achieves 2.1x speedup on Llama-3-8B FP8.", "supporting", ["p1:0"]),
        # Mis-cited to p2:0, but actually supported by p1:0 -> repaired!
        ("Speculative decoding runs on H100 with 2.1x speedup.", "supporting", ["p2:0"]),
        # Fabricated number -> removed!
        ("Speculative decoding achieves 99.9x speedup on INT4.", "supporting", ["p1:0"]),
        # Contradictory claim -> preserved in contradictory_findings!
        ("Acceptance rate drops to 0.42 under batch size 64.", "contradictory", ["p2:0"]),
    ]

    supporting, contradictory, citations, outcomes, repairs = verify_claims_and_repair(
        claims, [p1, p2], max_repairs=2
    )
    assert len(supporting) == 2
    assert len(contradictory) == 1
    assert "0.42" in contradictory[0]
    assert repairs == 1
    assert [o.status for o in outcomes] == ["supported", "repaired", "removed", "supported"]
    assert len(citations) == 2


def test_claim_verifier_rejects_negation_flip_unit_mismatch_and_universal_generalisation() -> None:
    p = RetrievedPassage(
        passage_id="p3:0",
        paper_id="p3",
        paper_title="Quantization Study",
        text="INT4 quantization achieves 2.1x speedup on Llama-3-8B in single-batch settings.",
        evidence_type="full_text",
    )
    bad_claims = [
        # Reversed meaning / negation flip
        ("INT4 quantization does not improve speedup on Llama-3-8B.", "supporting", ["p3:0"]),
        # Unit mismatch (2.1 ms vs 2.1x)
        ("INT4 quantization achieves 2.1 ms latency on Llama-3-8B.", "supporting", ["p3:0"]),
        # Unsupported universal generalisation
        ("INT4 quantization always achieves 2.1x speedup in all models.", "supporting", ["p3:0"]),
    ]
    sup, contra, cites, outcomes, repairs = verify_claims_and_repair(bad_claims, [p], max_repairs=2)
    assert sup == []
    assert contra == []
    assert cites == []
    assert repairs == 0
    assert [o.status for o in outcomes] == ["removed", "removed", "removed"]
