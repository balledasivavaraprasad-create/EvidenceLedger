# EvidenceLedger Phase 4 — Semantic Claim Verification

## Two-Tier Verification (`app/research/claim_verifier.py`, `app/research/synthesis_engine.py`)
1. **Deterministic Fast Path (`< 0.2 ms`, all profiles)**:
   - Passage existence & authorization (`cited_passage_ids` in retrieved set).
   - Numerical & unit consistency (`_NUMERIC_VALUE_RE`, `_UNIT_RE` — rejects e.g. `2.1 ms` vs `2.1x`).
   - Experimental condition tokens (`FP8`, `INT4`, `H100`, `A100`, `Llama-3`, `RCT`, etc.).
   - Negation & reversed-meaning consistency (`_NEGATION_RE`).
   - Universal generalisation guard (`_UNIVERSAL_RE` — rejects `"always"` / `"in all models"` unless present in source).
   - Bounded repair (`max_repairs=2`) re-anchoring mis-cited claims to existing retrieved passages.
2. **Selective Batched Semantic Entailment (`profile == "deep"`, 1 batch call max)**:
   - `apply_selective_semantic_verification()` sends up to `6` surviving claims in a **single** batched `InferenceGateway` request (`task_type="semantic_verification"`, `gemini-3.1-flash-lite`, `deadline_sec=8.0`) classifying each as `supported`, `contradicted`, or `insufficient_evidence`.
   - Claims classified as `insufficient_evidence` are removed from `supporting_findings` and `contradictory_findings`.
