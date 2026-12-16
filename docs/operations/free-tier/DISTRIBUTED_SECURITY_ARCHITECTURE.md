# EvidenceLedger — Distributed Security Architecture (Free-Tier)

## 1. Why Single-Service Gateway Eliminates Inter-Service Attack Surface

Because the 1-service architecture (`evidenceledger-backend-free`) runs FastAPI, Research Orchestration, Hybrid Retrieval, Presidio, NeMo Guardrails, and Mem0 in one process, there are **no public internal-service endpoints** to expose, sign, or replay-protect. If a multi-service split is ever needed in the future, internal calls must use HMAC-signed short-lived service tokens with timestamp replay windows and tenant context forwarding.

## 2. Public Boundary & Cross-Origin Security (Vercel Hobby -> Render Free)

- **HTTPS:** Automatic TLS on both `*.vercel.app` and `*.onrender.com`.
- **Cookies & CSRF:** `COOKIE_SECURE=true`, `COOKIE_SAMESITE=none` for cross-origin `credentials: "include"` auth, paired with double-submit `X-CSRF-Token` validation and strict `APP_CORS_ORIGINS=["https://<your-vercel-app>.vercel.app"]`.
- **Browser Third-Party Cookie Note:** Safari ITP / strict Chrome third-party cookie blocking can block `SameSite=None` cookies across `vercel.app` and `onrender.com` unless a custom domain with shared eTLD+1 (`app.<domain>` + `api.<domain>`) or Vercel same-origin `/api` proxy (note: Vercel Hobby limits streaming/proxy execution duration on long SSE) is used.
- **ClamAV Fail-Closed:** `ENABLE_CLAMAV=false` + `REQUIRE_CLAMAV_FOR_UPLOADS=true` blocks untrusted document/PDF uploads (`CLAMAV_UNAVAILABLE_FAIL_CLOSED`) rather than falling back to MIME/extension checks.
- **`RB-02` (`orjson 3.13.0`):** Unresolved upstream (`PYSEC-2026-4403..4406`, transitive via `pinecone`); kept unsuppressed in `security-ci.yml`. Acceptable only for restricted portfolio demo behind invite-only access; public production remains blocked.
