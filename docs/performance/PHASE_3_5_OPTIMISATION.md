# EvidenceLedger — Phase 3.5 Optimisation Summary

## Implemented Optimisations (`fix/phase3-stabilisation`)

1. **Fast-Fail HTTP 429 Backoff (`app/literature/providers/base.py`)**:
   - **Original Problem**: `QUICK_SPEC_WARM` spent `58.84 s` sleeping on Semantic Scholar `429 Retry-After`.
   - **Change**: Capped `429` retry sleep to `min(2.0, retry_after)` with at most `1` retry before circuit-breaking to healthy providers.
   - **Measured Improvement**: `QUICK_SPEC_WARM` dropped from **70.94 s -> 20.75 s (-70.7%)**.

2. **Quick Research Local-First & Simple PDF Skip (`app/research/orchestrator.py`)**:
   - **Original Problem**: `QUICK_PAGEDATTENTION` spent `8.69 s` trying external PDF downloads for a simple concept question and `local_papers` missed existing papers due to full-question regex.
   - **Change**: Query local corpus using `technique_or_intervention or search_queries[0]`; limit `quick` external fallback to `pending_queries[:1]`; skip slow external PDF downloads on `quick` + `simple` plans; pass `profile` and profile-aware `final_top_k` (`6` simple quick, `10` quick, `16` deep) to `HybridRetriever`.
   - **Measured Improvement**: `QUICK_PAGEDATTENTION` dropped from **16.64 s -> 14.20 s** (`first_ev_s = 1.06 s`, `QUICK_SPEC_WARM first_ev_s = 0.39 s`).

3. **Simple-Query Token Budget & Passage Cap (`app/research/context_assembler.py`)**:
   - **Original Problem**: `"What is PagedAttention?"` consumed `4,126` prompt / `5,603` total tokens.
   - **Change**: Added `simple=True` budget allocation (`2,400` total budget, `max_total=5` passages) preserving all numbers, units, negations, and citation IDs.
   - **Measured Improvement**: `QUICK_PAGEDATTENTION` prompt tokens dropped **4,126 -> 1,607 (-61.0%)**, total tokens **5,603 -> 2,744 (-51.0%)**.

4. **Redundant LLM Call Removal (`app/research/query_understanding.py`, `app/api/v1/workspaces.py`)**:
   - **Change**: `start_research_run` uses instant deterministic `_deterministic_understand`; `understand_research_question` skips Gemini on `exact_paper_lookup` / `concept_explanation` when the technique is already extracted (`ack_p50 = 4.0 ms`).

5. **Deep Research Reliability & Gemini Retry/Fallback (`app/research/orchestrator.py`, `app/research/synthesis_engine.py`)**:
   - **Change**: Added 1 retry (`1.5 s` backoff) + graceful `partially_completed` citation-preserving fallback on transient Gemini `5xx` errors; refined `terminal_status` so single non-critical provider rate-limits do not downgrade `completed` runs with `>= 3` verified citations and sufficient coverage (while still recording `provider_failures`).
   - **Measured Improvement**: `DEEP_SPEC` moved from `partially_completed` -> **`completed`** (`6`->`4` verified citations after removing `2` ungrounded claims).

6. **Runtime Tool Governance & Claim Verification (`app/research/orchestrator.py`, `app/research/claim_verifier.py`, `app/repositories/workspaces.py`)**:
   - Routed `search_literature` and `retrieve_passages` through `ResearchToolRegistry.invoke()`.
   - Added unit-mismatch (`_UNIT_RE`), negation-flip (`_NEGATION_RE`), and universal-generalisation (`_UNIVERSAL_RE`) checks to `claim_verifier.py`.
   - Added `worker_id` lease ownership filter to `save_checkpoint()` so stale workers cannot overwrite newer execution results.

7. **Security CI Repair (`.github/workflows/security-ci.yml`)**:
   - Pinned `aquasecurity/trivy-action` to `a9c7b0f06e461e9d4b4d1711f154ee024b8d7ab8 # v0.36.0`.
