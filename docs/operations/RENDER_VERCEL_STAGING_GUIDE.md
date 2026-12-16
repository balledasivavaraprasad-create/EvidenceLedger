# EvidenceLedger — Render + Vercel + MongoDB Atlas Private Staging Guide

**Baseline Commit:** `c7b1490` (`main`)
**Architecture:** Frontend on **Vercel** + Backend/Worker (`backend/Dockerfile`) & ClamAV Private Service on **Render** ([render.yaml](../../render.yaml)) + **MongoDB Atlas** + Existing **Pinecone**, **Gemini**, **Mem0**, and **Langfuse**.

---

## 1. Free-Tier Feasibility & Minimum Monthly Cost Estimate

| Service | Free Tier Feasible? | Minimum Reliable Staging Tier | Estimated Monthly Cost |
| --- | --- | --- | --- |
| **Vercel (Frontend)** | **Yes (Hobby `$0`)** for static Vite SPA; **Pro (`$20/mo`)** adds built-in Password/SSO Deployment Protection | Hobby (`$0`) or Pro (`$20/mo`) | `$0 – $20 / mo` |
| **Render Web (`evidenceledger-backend`)** | **No** (Free sleeps after 15m breaking `DurableResearchWorker`/SSE, 512 MB RAM risks OOM with Presidio+PDF, no persistent disk) | `Standard` (`2 GB RAM / 1 CPU`, `$25/mo`) + `10 GB` Persistent Disk (`$2.50/mo`) | `$27.50 / mo` |
| **Render Private Service (`evidenceledger-clamav`)** | **No** (ClamAV uses `~1010 MiB` RAM measured locally; OOMs on 512 MB) | `Standard` (`2 GB RAM / 1 CPU`, `$25/mo`) + `5 GB` Persistent Disk (`$1.25/mo`) | `$26.25 / mo` |
| **MongoDB Atlas** | **Yes for Staging (`M0` 512 MB `$0`)** | `M0` (`$0`, staging) -> upgrade to `M10` (`$57/mo`) before public prod | `$0` (staging) |
| **Pinecone Serverless** | Existing indexes (`evidenceledger-dense-v1`, `evidenceledger-sparse-v1`) | Starter / Standard usage-based | `$0 – $10 / mo` |
| **Gemini API & Langfuse** | Usage-based / Free tier | Staging test volume | `$5 – $20 / mo` |
| **Total Minimum Reliable Staging** | — | — | **`~$59 – $104 / mo`** |

> **Security Posture:** Security controls (`ENABLE_CLAMAV=true`, `NeMo`, `Presidio`, `SecretRedactor`, `MemorySecurityGuard`) are **never** disabled to fit smaller tiers. `RB-02` (`orjson 3.13.0`, `PYSEC-2026-4403..4406` via `pinecone`) remains documented, unsuppressed, and acceptable only for restricted private staging with compensating controls; public production remains blocked until resolved.

---

## 2. Exact Configuration & Security Details

### A. Cross-Origin Cookies, CORS, Auth & SSE (Vercel -> Render)
- Because Vercel (`https://<app>.vercel.app`) and Render (`https://evidenceledger-backend.onrender.com`) are different sites:
  - `COOKIE_SECURE=true`
  - `COOKIE_SAMESITE=none` (required so browser sends HttpOnly access/refresh/CSRF cookies on cross-origin `credentials: "include"` requests)
  - `APP_CORS_ORIGINS=["https://<your-vercel-staging-domain>"]`
  - `FRONTEND_BASE_URL=https://<your-vercel-staging-domain>`
  - On Vercel, set `VITE_API_BASE_URL=https://<your-render-backend-domain>` so SSE (`/api/v1/research/runs/{run_id}/stream`) connects directly to Render without hitting Vercel serverless proxy timeouts.

### B. MongoDB Atlas & Index Migration
1. Create an `M0` cluster in MongoDB Atlas (same region as Render Oregon `us-west-2` for lowest latency).
2. Create a database user (`evidenceledger_app`) with `readWrite` on `evidenceledger_staging`.
3. In Atlas **Network Access**, allow Render's outbound IPs (available in Render service **Connect -> Outbound**) rather than `0.0.0.0/0` where possible.
4. Set `MONGODB_URI` in Render (`mongodb+srv://...`) and `MONGODB_DB_NAME=evidenceledger_staging`.
5. **Migration:** On startup, `create_app()` automatically runs `ensure_indexes(db)` (`backend/app/repositories/indexes.py`), creating all 22 collection indexes and partial unique paper identifier constraints idempotently.

### C. Pinecone Staging Data Isolation
- Keep existing `evidenceledger-dense-v1` (768-dim) and `evidenceledger-sparse-v1` indexes.
- Set `MEM0_PINECONE_NAMESPACE=mem0-personal-memory-staging` in Render so staging Mem0 vectors never mix with local dev or future production vectors.
- Staging user-uploaded PDFs are isolated per `user-{id}` namespace automatically.

### D. ClamAV & Persistent Storage on Render
- `render.yaml` deploys `evidenceledger-clamav` as a Render **Private Service** (`pserv`) on `Standard` (`2 GB RAM`) with a `5 GB` disk at `/var/lib/clamav`, reachable internally at `CLAMAV_HOST=evidenceledger-clamav`, `CLAMAV_PORT=3310`.
- `evidenceledger-backend` mounts a `10 GB` persistent disk at `/app/data/artifacts` for `ARTIFACT_STORAGE_DIR` and `MEM0_HISTORY_DB_PATH`.
- `numInstances: 1` ensures `DurableResearchWorker` runs cleanly with persistent local disk and deterministic recovery.
- **Kubernetes Portability:** `backend/Dockerfile` remains standard OCI-compliant without Render-specific hooks, so migrating to Kubernetes later only requires translating `render.yaml` into Deployment/PVC/Service manifests.

---

## 3. Step-by-Step Manual Deployment Instructions

1. **Provision MongoDB Atlas (`M0`):** Create cluster, DB user, and copy `MONGODB_URI`.
2. **Deploy Render Blueprint:**
   - In Render Dashboard -> **New -> Blueprint**, connect the GitHub repo (`main` branch).
   - Render reads `render.yaml` and creates `evidenceledger-backend` and `evidenceledger-clamav`.
   - Enter all `sync: false` secrets in Render (`MONGODB_URI`, newly generated 32+ char `JWT_SECRET_KEY`, `GEMINI_API_KEY`, `PINECONE_API_KEY`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `OPENALEX_API_KEY`, `CROSSREF_MAILTO`, `UNPAYWALL_EMAIL`, `NCBI_TOOL_EMAIL`, and optional `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY`).
   - Temporarily set `APP_CORS_ORIGINS=["https://placeholder.vercel.app"]` and `FRONTEND_BASE_URL=https://placeholder.vercel.app`.
3. **Deploy Frontend on Vercel:**
   - Import the GitHub repo in Vercel (Framework: Vite, Build: `npm run build`, Output: `dist`).
   - Set `VITE_API_BASE_URL=https://<your-render-backend>.onrender.com`.
   - Enable **Vercel Deployment Protection** (or restrict tester access) so staging is private.
4. **Finalize CORS & Atlas Network Allowlist:**
   - Update `APP_CORS_ORIGINS` and `FRONTEND_BASE_URL` on Render with the exact Vercel `https://` URL.
   - Add Render's outbound IPs to MongoDB Atlas Network Access.
5. **Run Post-Deployment Checklist:** Execute every check in Section 7 of [STAGING_DEPLOYMENT_PLAN.md](./STAGING_DEPLOYMENT_PLAN.md) (`/api/v1/health/ready`, SMTP signup, 2FA, live Quick/Deep Research SSE, Mem0 isolation, ClamAV EICAR rejection, Langfuse traces, and responsive UI).
