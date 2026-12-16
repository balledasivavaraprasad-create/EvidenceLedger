# EvidenceLedger — Prioritised Release-Blocker Register (Phase 6A)

| ID | Severity | Component | Finding & Evidence | Remediation / Status |
| --- | --- | --- | --- | --- |
| `RB-01` | **P0 (Resolved in 6A)** | Mem0 (`mem0ai==2.2.1`) | `Memory.search()` raised `ValueError` due to deprecated top-level `user_id` parameter, and cold `Memory.from_config` (`2.66s`) + `add()` (`3.82s`) exceeded `2.5s` timeout. | **Resolved in Phase 6A:** Updated `Mem0MemoryProvider` to pass `filters={"user_id": user_id}` and `top_k=...`, added lifespan `warmup()`, and set `memory_provider_timeout_sec=6.0`. Live `provider="mem0"` verified. |
| `RB-02` | **P1 (Open)** | `orjson 3.13.0` | `pip-audit` flags `orjson 3.13.0` advisories (`PYSEC-2026-4403..4406`, transitive via `langgraph` / `langfuse` / `fastembed`). | Audit exact dependency tree, exploitability, and safe upgrade/compensating controls in Phase 6E (`security-ci.yml`). |
| `RB-03` | **P1 (Open)** | Production Config & Secrets | `Settings.jwt_secret_key` defaults to a dev string if `APP_ENV=development`; production `.env.production.example`, trusted-host / security-header middleware, and SMTP/Google OAuth production gates need verification. | Implement & verify strict production startup checks and `.env.production.example` in Phase 6E/6F. |
| `RB-04` | **P2 (Open)** | Scientific & Load Verification | Live multi-iteration research loop, 100+ golden dataset RAGAS evaluation, and concurrent load tests (1/5/10/25 users) have not yet been executed on `8f87ecf`. | Execute in Phases 6B, 6C, and 6D. |
| `RB-05` | **P2 (Open)** | Backup/Restore & Browser QA | MongoDB backup/restore drill and full authenticated browser acceptance checklist not yet recorded for Phase 6. | Execute in Phases 6F and 6G. |
