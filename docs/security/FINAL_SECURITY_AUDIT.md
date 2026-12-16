# EvidenceLedger — Final Security, Dependency & Auth Audit (Phase 6E)

## 1. Dependency & Supply-Chain Audit

| Tool | Scope | Result | Notes |
| --- | --- | --- | --- |
| `pip-audit@2.9.0` | Backend (`backend/uv.lock` via `uv export --no-dev`) | **4 advisories on `orjson 3.13.0`** | `PYSEC-2026-4403`, `PYSEC-2026-4404`, `PYSEC-2026-4405`, `PYSEC-2026-4406`. `en-core-web-sm` (3.8.0) skipped (GitHub wheel URL, not on PyPI). |
| `npm audit --audit-level=high` | Frontend (`package-lock.json`) | **0 vulnerabilities** | Clean |
| GitHub Actions (`main`) | `Backend CI`, `Frontend CI`, `Security & Supply Chain CI` | `Backend CI` ✓, `Frontend CI` ✓, `Security CI` ✗ | `Security & Supply Chain CI` fails solely on `pip-audit` `orjson 3.13.0` (`Fix Versions` currently empty upstream). |

### `orjson 3.13.0` Assessment
- **Dependency Path:** `evidenceledger-backend -> pinecone==11.0.0 -> orjson==3.13.0`.
- **Upstream Status:** `3.13.0` is the latest release on PyPI; no upstream patched version is published yet.
- **Exploitability in EvidenceLedger:** `backend/app` has **zero direct `orjson` usage** (`ORJSONResponse` is not used; FastAPI uses standard `json` on untrusted HTTP request bodies). `orjson` is only reachable via `pinecone` client calls to Pinecone's TLS API. Not silently suppressed; tracked as `RB-02` until an upstream fix releases.

## 2. AI Security & OWASP LLM / Agentic Controls

- **Direct & Indirect Prompt Injection:** NeMo Guardrails Colang runtime (`backend/app/security/guardrails.py`) + `<untrusted_source_document>` & `<untrusted_user_memory>` XML isolation in `ContextAssembler`. (Note: no system claims 100% immunity against novel prompt injections.)
- **Memory Poisoning & Cross-User Isolation:** `MemorySecurityGuard` rejects instruction-override/verification-bypass/exfiltration patterns (`5/5` blocked), and `MemoryRepository` + `Mem0MemoryProvider` enforce `owner_user_id` scoping.
- **PII & Secret Protection:** `SecretRedactor` + Presidio (`PrivacyProtectionService`) redact API keys, bearer tokens, emails, and phones while preserving DOIs/PMIDs/arXiv IDs.
- **Malicious Documents & SSRF:** ClamAV stream scanning (`evidenceledger-clamav-1`, fail-closed when enabled) + URL/IP validation in `backend/tests/unit/test_security_ssrf.py`.
- **Held-Out Regression:** `test_security_eval_100.py` (100+ cases), `test_security_phase2.py`, and `test_memory_security_and_deletion.py` all pass.

## 3. Authentication & Production Configuration Hardening

- **Verified Controls:** Argon2id password hashing (`pwdlib`), JWT access/refresh tokens, 2FA TOTP (`pyotp`), CSRF double-submit protection on cookie mutations, rate limiting, and `Settings.validate_production_secrets` failing startup if `app_env in ("staging", "production")` has default `jwt_secret_key`, `app_debug=True`, `cookie_secure=False`, or empty `app_cors_origins`.
- **Production Requirements:** Configure `SMTP_PASSWORD` for live verification/reset emails and optional `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` / `GOOGLE_REDIRECT_URI` if Google OAuth is enabled.
