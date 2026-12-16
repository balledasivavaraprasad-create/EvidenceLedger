# EvidenceLedger — Scientific Golden Evaluation Dataset (Phase 6B)

## 1. Dataset Structure & Splits

- **Artifact:** `backend/tests/evals/golden_dataset_104.json` (generated deterministically by `backend/app/evaluation/golden_dataset.py`).
- **Total Questions:** `104`
  - **Development split (`dev`):** `39` questions (`3` per category)
  - **Held-out split (`held_out`):** `65` questions (`5` per category)
- **Human Review Tracking:**
  - `26` cases marked `reviewed`
  - `78` cases explicitly marked `awaiting_human_review` (never treated as externally peer-reviewed ground truth until domain-expert sign-off).

## 2. Category Coverage (13 Categories × 8 Questions = 104)

1. `computer_science` (systems: PagedAttention, FlashAttention-2/3, Ring Attention, Sarathi, Orca)
2. `artificial_intelligence` (LLM inference: Speculative Decoding, Medusa, Eagle-2, GQA, AWQ, SmoothQuant, H2O, MLA)
3. `biomedical` (clinical ML: SPRINT vs ACCORD, AlphaFold-Multimer, MIMIC-IV, mRNA-1273 vs BNT162b2, sepsis EHR, ESMFold, GLP-1, single-cell FMs)
4. `interdisciplinary` (PINNs, FP8 energy, NequIP, conformal LLM, DP-SGD, carbon accounting, bio RAG, MLPerf reproducibility)
5. `exact_paper_lookup` (specific paper metadata, arXiv IDs, exact abstract claims)
6. `scientific_explanation` (KV-cache scaling, prefill vs decode bottlenecks, rejection sampling, roofline model)
7. `quantitative_comparison` (FP8 vs BF16, AWQ vs SmoothQuant, FA-2 vs FA-3, DistServe vs vLLM)
8. `methodological_comparison` (draft-model vs Medusa, PTQ vs QAT, StreamingLLM vs H2O, TP vs EP)
9. `contradictory_findings` (KV-cache eviction on 128k NIAH, SPRINT vs ACCORD mortality, INT4 on <7B vs 70B, speculative decoding at high batch)
10. `recent_discovery` (Blackwell FP8/FP4, Eagle-2, multi-token prediction, DistServe, MLA vs GQA, KVQuant/KIVI)
11. `insufficient_evidence` (unreleased Rubin R200, undisclosed molecule XYZ-99912, future MLPerf 2027, paywalled table 9)
12. `retracted_paper` (retracted observational/benchmark studies, continuity revalidation, partial retraction aggregation)
13. `ambiguous` (under-specified hardware/precision/batch/workload questions)
