# EvidenceLedger — Credential Exposure Incident & Remediation Report

## Incident 2 — GitGuardian JSON Web Token Alert (`3ab0587` / `e8f36b3`)
- **Flagged File & Location**: `backend/tests/unit/test_security_eval_100.py:121-123` (commits `3ab0587`, `e8f36b3`).
- **Real vs Synthetic**: **100% Synthetic Test Fixture**. The flagged string was the classic jwt.io sample header/payload/signature (`{"alg":"HS256"}` / `{"sub":"u1"}`), concatenated in `PII_AND_SECRET_CASES` solely to verify `SecretRedactor` masks JWT-formatted strings. It cannot sign or authenticate against EvidenceLedger.
- **Root Cause**: Static string concatenation (`"eyJ..." + "eyJ..." + "SflKxw..."`) was still reconstructed/matched by GitGuardian's detector.
- **Remediation Applied**:
  - Replaced all hardcoded JWT and realistic credential-like test strings in `test_security_eval_100.py`, `test_security_phase2.py`, `test_extraction_grounding_eval.py`, and `test_guardrails_workflow.py` with **runtime-generated synthetic tokens** (`jwt.encode({"sub": "synthetic-test-only"}, secrets.token_hex(32), algorithm="HS256")` and `secrets.token_hex` / `secrets.token_urlsafe`).
  - Added `.githooks/pre-commit` (configured via `git config core.hooksPath .githooks`) to block any future staged JWTs, Gemini/Pinecone/GitHub/AWS keys, private keys, or DB URI passwords before commit.
- **HEAD & History Status**:
  - **Removed from `HEAD`**: Yes (`0` JWT/API-key literals remain in `backend/`).
  - **Historical Occurrences**: The synthetic jwt.io string remains in historical commits `3ab0587` and `e8f36b3` (public `main` history was not rewritten).
  - **Rotation / Session Revocation**: **Not necessary** for this synthetic JWT (never signed with `JWT_SECRET_KEY`).
- **Required Manual User Action in GitGuardian**:
  - Resolve the GitGuardian JWT incident on `3ab0587` / `e8f36b3` as **"Used in tests"** (or **False positive — synthetic test fixture**).

---

## Incident 1 — Prior Real-Key & Synthetic-Token Audit (`backend/.env` Verified Clean)
- **Real `backend/.env` Secrets (`OPENALEX_API_KEY`, `GEMINI_API_KEY`, `PINECONE_API_KEY`)**: Verified `IN_GIT_HISTORY=False` (`0` commits across all branches/tags); `backend/.env` is excluded via `.gitignore` and `backend/.dockerignore`.
- **Gitleaks Tracked Working-Tree Scan**: `0` findings in `backend/`. (`3` remaining `generic-api-key` matches in `e2e/app.spec.ts:112` and `src/tests/authFlows.test.tsx:106,160` are mock verification/MFA challenge strings).
- **Manual User Action**: If `OPENALEX_API_KEY` (shared in an earlier chat prompt) or any real key was exposed externally, rotate it in its provider console and update `backend/.env`.
