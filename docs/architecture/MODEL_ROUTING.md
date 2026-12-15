# EvidenceLedger Phase 4 — Adaptive Model Routing

## Live-Verified Gemini Model Inventory
Probed directly against the configured account via `genai.Client.models.list()` and `generate_content`:
- **Working Verified Models**: `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.5-flash`, `gemini-embedding-001`.
- **Retired / Excluded Models**: `gemini-2.5-flash-lite` and `gemini-2.5-flash` returned HTTP `404 NOT_FOUND` (`no longer available to new users`); `gemini-3.6-flash` / `3.7-flash` / `3.8-flash` returned malformed/empty JSON under `response_schema`. Excluded from routing chains.

## Task-to-Model Routing (`_TASK_MODEL_CHAINS`)
| Task Type | Primary Model | Verified Fallback Chain |
|---|---|---|
| `simple_classification` / `query_understanding` / `semantic_verification` | `gemini-3.1-flash-lite` | `gemini-3.5-flash-lite` |
| `structured_extraction` | `gemini-3.5-flash-lite` | `gemini-3.1-flash-lite` |
| `scientific_synthesis` / `contradiction_analysis` | `gemini-3.5-flash-lite` | `gemini-3.1-flash-lite` -> `gemini-3.5-flash` |

## Deterministic Fast Paths
- Exact DOI/arXiv/PMID lookups and simple concept explanations skip Gemini query understanding (`_deterministic_understand`) and skip slow external PDF downloads in `Quick` mode.
