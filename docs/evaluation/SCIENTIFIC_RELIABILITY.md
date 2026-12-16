# EvidenceLedger — Scientific Reliability, Claim Verification & Loop Evaluation (Phase 6C)

## 1. Claim Verification Evaluation (`claim_verifier.py`)

Evaluated `verify_claims_and_repair()` across supported claims, abstract-only claims, and 6 adversarial unsupported claim categories (`backend/tests/unit/test_phase6c_claim_and_loop_eval.py`):

| Check Category | Sample Outcome | Notes |
| --- | --- | --- |
| Supported claims (PagedAttention 2.2x A100 FP16; ACCORD negative MACE finding) | **Accepted (`0.0` FRR)** | `2/2` supported claims verified |
| Incorrect numerical value (`4.5x` vs `2.2x`) | **Rejected** | Exact number check |
| Incorrect unit (`2.2 ms` vs `2.2x`) | **Rejected** | Unit consistency check |
| Negation reversal (`significantly reduced` vs `did not significantly reduce`) | **Rejected** | Negation polarity check |
| Unsupported universal generalisation (`always eliminates all ... in all models`) | **Rejected** | Universal quantifier guard |
| Misrepresented experimental conditions (`H100 FP8` vs `A100 FP16`) | **Rejected** | Hardware/precision token check |
| Fabricated citation (`p-fabricated-999`) | **Rejected** | Citation existence check |
| Abstract-only evidence (`evidence_type="abstract"`) | **Preserved** | Explicit `evidence_type="abstract"` retained on citation |

- **Measured Deterministic FAR / FRR:** `FAR = 0.0` (`0/6` adversarial claims accepted), `FRR = 0.0` (`0/2` valid claims rejected).
- **Known Boundary:** Subtler errors such as unstated population mismatches (e.g., pediatric vs elderly cohorts) or subtle comparison-group swaps without explicit condition tokens require `apply_selective_semantic_verification()` (Gemini semantic judge) rather than deterministic token matching alone.

## 2. Multi-Iteration Research Loop Evaluation

Evaluated `EvidenceCoverageEvaluator` (`backend/app/research/coverage.py`) and `build_research_plan`:

- **Quick Profile (Sufficient Initial Evidence):** `4` passages covering concepts and baseline comparison -> `sufficient=True` on iteration 1; loop terminates immediately without wasted iterations.
- **Deep Profile (Deliberately Incomplete Iteration 1):**
  - Iteration 1 (`1` sparse passage): `sufficient=False`, `covered_concepts=1`, `missing_dimensions=3`, `source_diversity=1`, `quantitative_evidence_count=0`.
  - `generate_refinement_queries()` generated targeted novel refinement queries.
  - Iteration 2 (after adding retrieved passages): `covered_concepts=6`, `missing_dimensions=1`, `source_diversity=5`, `quantitative_evidence_count=4`.
