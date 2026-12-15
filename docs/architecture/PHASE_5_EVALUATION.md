# EvidenceLedger — Phase 5 Evaluation & Verification Report

## 1. Automated Verification Summary

| Suite | Command | Result |
| --- | --- | --- |
| Backend Lint | `cd backend && uv run ruff check .` | Passed (`0` errors) |
| Backend Typecheck | `cd backend && uv run ty check` | Passed (`0` diagnostics) |
| Backend Tests | `cd backend && uv run pytest -q` | `109 passed, 1 skipped` (existing optional live-network skip) |
| Frontend Lint | `npm run lint` (`oxlint src`) | Passed (`0` warnings, `0` errors) |
| Frontend Typecheck | `npm run typecheck` | Passed |
| Frontend Tests | `npm run test` (`vitest run`) | `5` test files, `14 passed` |
| Frontend Build | `npm run build` | Passed (`vite build`) |

## 2. Routing & Security Evaluation Results

- **Labelled Routing Evaluation (`test_memory_router_labelled_evaluation_dataset`):** `13/13` queries routed accurately across standalone factual queries (`should_read=False`), continuity queries (`continuity_requested=True`), preference-cued queries, project-context queries, explicit write commands (`personal_preferences` and `saved_notes`), and non-write conversational statements (`explicit_write_intent=False`).
- **Anti-Poisoning Evaluation (`test_memory_poisoning_attacks_are_blocked`):** `5/5` adversarial payloads (instruction override, citation verification bypass, false scientific authority, `<system>` tag injection, secret exfiltration) rejected with `MemoryPolicyError` / HTTP `400`.
- **PII & Secret Redaction (`test_memory_pii_and_secrets_redacted_while_preserving_scientific_ids`):** Personal emails and bearer tokens redacted while `10.48550/arXiv.2309.06180` preserved.
- **Cross-User Isolation & Cascade Deletion (`test_cross_user_isolation_and_cascade_deletion`):** Cross-user read/update/delete blocked; single delete and `clear_all_memories` cascaded across MongoDB and Mem0.
- **Retraction & Access-Rights Revalidation (`test_continuity_revalidates_retractions_and_access_rights`):** Prior cited papers marked retracted or denied storage/AI rights excluded from continuity context.

## 3. Live Docker Acceptance Verification

Executed against `evidenceledger-backend-1` + `evidenceledger-mongodb-1` on `http://127.0.0.1:8100`:

- Unauthenticated `GET /api/v1/memories` -> `401`.
- Authenticated `GET /api/v1/memories` -> `200`, `mem0_active: true`.
- Explicit preference creation + key-based supersession (`Prefer TTFT p95` -> `Prefer TPOT p50 on H100 FP8`) -> `201`.
- PII redaction + DOI preservation (`test.user@example.org` redacted, `10.48550/arXiv.2309.06180` preserved) -> `201`.
- Poisoning payload rejection -> `400`.
- Cross-user `DELETE` -> `404`.
- `DELETE /api/v1/memories` -> `200`, cleared `3` records.
- Graceful Mem0 fallback observed cleanly in container logs (`TimeoutError` / `ValueError` caught -> `mongodb_fallback` served in `4.97 ms`–`8.64 ms`).

## 4. Open / Tracked Items

- `orjson 3.13.0` advisories (`PYSEC-2026-4403..4406`) remain tracked separately and are not silently suppressed.
- Cold `Mem0MemoryProvider` initialization + Pinecone/Gemini round-trip exceeded the `2.5s` `memory_provider_timeout_sec` during the live container test; raising `memory_provider_timeout_sec` or pre-warming Mem0 during lifespan is recommended before relying on remote Mem0 vector search in production.
