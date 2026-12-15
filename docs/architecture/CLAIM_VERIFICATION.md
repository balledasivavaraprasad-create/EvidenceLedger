# EvidenceLedger Phase 3 — Claim Verification & Bounded Repair

## Verification Pipeline (`app/research/claim_verifier.py`, `app/research/synthesis_engine.py`)
- **Beyond Identifier Existence**: `verify_claims_and_repair()` checks every synthesized claim against retrieved passages:
  1. **Passage Existence & Authorization**: `cited_passage_ids` must exist in the permitted `RetrievedPassage` set.
  2. **Numerical Consistency**: Significant numbers/units in the claim (excluding common publication years and single-digit section refs) must appear in the supporting passage.
  3. **Experimental Condition Preservation**: Named hardware/precision/model/design tokens (`FP8`, `INT4`, `H100`, `A100`, `Llama-3`, `RCT`, etc.) must appear in the supporting passage.
  4. **Lexical Support**: Non-stopword token overlap `>= 0.20`.
- **Bounded Critic & Repair (`max_repairs = 2`)**:
  - If a claim cites a passage lacking support, the verifier searches existing retrieved passages for a matching passage (`status="repaired"`).
  - If no retrieved passage supports the claim's numbers/conditions, the claim is removed (`status="removed"`) and disclosed in `limitations` rather than hallucinating or running expensive per-citation LLM calls.
  - Supported `contradictory` claims are preserved in `contradictory_findings`.
