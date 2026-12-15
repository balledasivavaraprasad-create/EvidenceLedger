# EvidenceLedger — Credential Exposure Incident & Remediation Report

## 1. Investigation Scope & Tools Used
- **Working Tree & Local Config**: Inspected `.gitignore`, `backend/.dockerignore`, `backend/.env`, and all tracked files across `67` commits and all local/remote branches.
- **Automated Scanners Executed**:
  - Official Gitleaks (`zricethezav/gitleaks:latest git /repo --redact`) across full Git history.
  - Official Trivy (`aquasec/trivy:latest fs --scanners vuln,secret,misconfig`) on the working tree.
  - Exact secret-value presence check against all non-public values in `backend/.env`.

## 2. Findings (Sanitized — Zero Actual Secrets Exposed)

| Finding | File / Commit | Type | Real Credential? | Current `HEAD` Status |
|---|---|---|---|---|
| **Synthetic Phase 2 Test Fixtures** | `backend/tests/unit/test_security_phase2.py` (introduced in `a033446`, also in `test_extraction_grounding_eval.py` / `test_guardrails_workflow.py`) | `AIza...` / `pcsk_...` / `ghp_...` / `mongodb+srv://...` dummy patterns | **No** (synthetic test literals) | **Removed from `HEAD`** in `3d0e47f` (replaced with runtime-concatenated test strings). Remains in historical commit `a033446`. |
| **E2E / Vitest Mock Tokens** | `e2e/app.spec.ts:112` (`2faa0bb`), `src/tests/authFlows.test.tsx:106,160` (`f104e47`) | `generic-api-key` (`e2e-verify-tok-...`, `verify-tok-...`, `mfa-chal-...`) | **No** (mock test tokens) | Present in mock tests; not live credentials. |
| **Real `backend/.env` Secrets** (`OPENALEX_API_KEY`, `GEMINI_API_KEY`, `PINECONE_API_KEY`) | `backend/.env` (untracked, in `.gitignore` & `backend/.dockerignore`) | Live API keys | **Yes** (runtime config only) | **`0` commits in Git history** (`IN_GIT_HISTORY=False` verified for all three). |

## 3. Revocation, Rotation & Manual User Action Required
- **History Rewriting**: Public `main` history was **not** rewritten/force-pushed because no real `.env` secret was found in Git history; commit `a033446` contains only synthetic test strings.
- **Provider-Side Verification**: Provider-side revocation status on GitGuardian / GitHub Secret Scanning cannot be verified programmatically from this workspace.
- **Required Manual User Actions**:
  1. In **GitGuardian / GitHub Security**, verify whether the alert referenced the synthetic test strings in `a033446` (if so, close as *False Positive / Used in tests*).
  2. If **any real API key** (including `OPENALEX_API_KEY`, which was shared in an earlier chat prompt, or any key flagged by GitGuardian) was exposed externally, **manually revoke and rotate it** in the provider console and update `backend/.env`, then recreate `evidenceledger-backend-1`.
