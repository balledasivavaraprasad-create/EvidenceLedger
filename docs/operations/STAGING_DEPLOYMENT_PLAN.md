# EvidenceLedger — Private Staging Deployment Plan

**Baseline Commit:** `aee38c8` (`main`)
**Scope:** Restricted private staging deployment for authorized testers only (no public production launch).

---

## 1. Recommended Staging Infrastructure & Hosting Options

### Footprint Observed in Local Verification (`docker stats --no-stream`)
- `evidenceledger-clamav-1`: `~1010 MiB` RAM (signature database + `clamd` daemon)
- `evidenceledger-backend-1` (FastAPI + DurableResearchWorker + Presidio + NeMo + Mem0): `~419 MiB` RAM (peaks higher during PDF parsing / concurrent runs)
- `evidenceledger-mongodb-1`: `~167 MiB` RAM (grows with working set)
- **Minimum Backend Stack RAM:** `~1.6 GiB` steady-state; **recommended staging host:** **`4 vCPU / 8 GiB RAM`** (or minimum `2 vCPU / 4 GiB RAM` with `1–2 GiB` swap) + **`40 GB` SSD** persistent storage. Free container tiers (`512 MiB` RAM, ephemeral disk, or sleep-on-idle) cannot run ClamAV + DurableResearchWorker + SSE reliably.

### Recommended Split Topology (Simplest Viable)
| Layer | Recommended Hosting | Alternative Options | Notes |
| --- | --- | --- | --- |
| **Frontend (React + Vite)** | **Vercel** (Pro or Team/Preview Protection) | Cloudflare Pages (with Access) | `vercel.json` already configured; supports Password / Vercel Auth / IP restriction for private staging. |
| **Backend API + Worker + ClamAV + MongoDB** | **Single Persistent Container VM** (Hetzner CPX31 `4 vCPU / 8 GB`, DigitalOcean `4 GB / 8 GB` Droplet, or AWS Lightsail) with **Caddy** TLS reverse proxy + `compose.yaml` + `compose.staging.yaml` | Railway / Render / Fly.io (3 separate paid services) + MongoDB Atlas `M10` | Single-VM Docker Compose avoids multi-service VPC/private-networking overhead and keeps ClamAV (`1.5 GiB` limit) on localhost Docker bridge. |
| **Vector Index** | **Existing Pinecone Serverless** (`evidenceledger-dense-v1`, `evidenceledger-sparse-v1`, `mem0-personal-memory` namespace) | — | Already provisioned; derived from MongoDB. |
| **LLM & Embeddings** | **Gemini API** (`gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `gemini-3.5-flash`, `gemini-embedding-001`) | — | Already configured. |
| **Observability** | **Langfuse Cloud** (Hobby/Core) | Self-hosted Langfuse (deferred) | Privacy-redacted traces via `TelemetryManager`. |

---

## 2. Estimated Monthly Operating Costs (Staging)

> **Note:** Estimates below reflect typical published pricing for staging workloads; confirm vendor rates before provisioning.

| Component | Recommended Staging Choice | Estimated Monthly Cost |
| --- | --- | --- |
| Frontend Hosting | Vercel (Hobby/Pro with Deployment Protection for private staging) | `$0 – $20 / mo` |
| Backend + Worker + ClamAV + MongoDB VM | `4 vCPU / 8 GiB RAM / 80 GB SSD` VPS (e.g., Hetzner CPX31 / DO Droplet) | `$15 – $48 / mo` |
| Managed MongoDB (optional upgrade from local container) | Atlas `M0` (dev only) or `M10` (if off-VM managed DB desired) | `$0` (on-VM) or `$57 / mo` (`M10`) |
| Pinecone Serverless | Existing Starter/Standard indexes | `$0 – $10 / mo` |
| Gemini API | Staging test runs + RAGAS offline checks | `$5 – $20 / mo` |
| Langfuse Cloud | Free/Core tier for staging trace volume | `$0 / mo` |
| **Total Estimated Staging Cost** | **Vercel + Single 8 GiB VM + Serverless APIs** | **`$20 – $98 / mo`** |

---

## 3. Required Accounts & Credentials

1. **GitHub** (repo access for CI/CD & Vercel deploy)
2. **Vercel** (frontend hosting + staging access protection)
3. **Cloud VM Provider** (SSH key, static IP, firewall allowing `80/443` only, `22` restricted)
4. **Domain / DNS Registrar** (A/AAAA record for `api-staging.<domain>`, CNAME for `staging.<domain>`)
5. **Gemini API** (`GEMINI_API_KEY`) & **Pinecone** (`PINECONE_API_KEY`)
6. **SMTP Provider** (Gmail App Password or transactional SMTP like Postmark/SES for `SMTP_PASSWORD`)
7. **Langfuse** (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`) — recommended for staging trace verification
8. **Google Cloud OAuth** — *Optional* until staging domain/callback URL is finalized

---

## 4. Environment Variable Classification Checklist

### A. Already Configured in Local `backend/.env`
`CROSSREF_MAILTO`, `EMBEDDING_DIMENSION` (`768`), `EMBEDDING_MODEL` (`gemini-embedding-001`), `ENABLE_CLAMAV` (`true`), `ENABLE_PINECONE` (`true`), `GEMINI_API_KEY`, `NCBI_TOOL_EMAIL`, `NCBI_TOOL_NAME`, `OPENALEX_API_KEY`, `PINECONE_API_KEY`, `PINECONE_CLOUD`, `PINECONE_DENSE_INDEX`, `PINECONE_REGION`, `PINECONE_SPARSE_INDEX`, `SMTP_FROM_EMAIL`, `SMTP_USERNAME`, `UNPAYWALL_EMAIL`.

### B. Required Before Private Staging
- `APP_ENV=staging`
- `APP_DEBUG=false`
- `JWT_SECRET_KEY` (newly generated `>= 32`-char random secret; startup fails if default)
- `COOKIE_SECURE=true`
- `COOKIE_SAMESITE=none` (if frontend `staging.<domain>` and backend `api-staging.<domain>` are cross-origin) or `lax` (if same-site)
- `APP_CORS_ORIGINS=["https://staging.<domain>"]`
- `FRONTEND_BASE_URL=https://staging.<domain>`
- `SMTP_PASSWORD` (real SMTP app password so registration verification & password reset work end-to-end)
- `VITE_API_BASE_URL=https://api-staging.<domain>` (in Vercel staging env vars for direct SSE + API calls)

### C. Required Before Public Production
- Dedicated production `JWT_SECRET_KEY`, `PINECONE` production indexes or isolated prod namespace, managed MongoDB Atlas URI with TLS + SCRAM auth + automated snapshots, production `APP_CORS_ORIGINS`, `APP_ENV=production`, and resolution/acceptance of `RB-02` (`orjson 3.13.0`).

### D. Optional
- `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL`
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` (keep disabled/unset until staging HTTPS domain is active)
- `UNPAYWALL_EMAIL` / `SEMANTIC_SCHOLAR_API_KEY` / `NCBI_API_KEY`

### E. Deferred
- Kubernetes / Helm manifests, multi-region MongoDB replica sets, and dedicated external Redis/Celery brokers (not needed for staging).

---

## 5. Step-by-Step Private Staging Deployment Instructions

1. **DNS & TLS Setup:**
   - Point `staging.<domain>` to Vercel and `api-staging.<domain>` to the staging VM public IP.
   - Restrict VM firewall (`ufw`/`iptables`) to ports `80`, `443`, and SSH (`22` from admin IP only). Keep `27017`, `3310`, and `8000` bound to `127.0.0.1` only.
2. **Backend VM Provisioning:**
   - Install Docker Engine + Compose plugin + Caddy (`apt install caddy`).
   - Configure `/etc/caddy/Caddyfile` for `api-staging.<domain>`:
     - `reverse_proxy 127.0.0.1:8000` (Caddy automatically provisions Let's Encrypt HTTPS and streams SSE without buffering).
     - Optional Basic Auth / IP allowlist on Caddy for extra private-staging protection.
3. **Configure Staging Secrets:**
   - Copy `backend/.env.production.example` to `backend/.env.staging` on the VM (`chmod 600`) and populate real `JWT_SECRET_KEY`, `SMTP_PASSWORD`, `GEMINI_API_KEY`, `PINECONE_API_KEY`, `APP_CORS_ORIGINS`, `FRONTEND_BASE_URL`, and optional `LANGFUSE_*`.
4. **Launch Backend Stack:**
   ```bash
   docker compose -f compose.yaml -f compose.staging.yaml up -d --build
   curl -fsS https://api-staging.<domain>/api/v1/health/ready
   ```
5. **Deploy Frontend to Vercel:**
   - Set `VITE_API_BASE_URL=https://api-staging.<domain>` in Vercel Staging Environment.
   - Enable **Vercel Deployment Protection** (Password or Vercel Authentication) so only authorized testers can access `staging.<domain>`.
   - Build command: `npm run build`, output directory: `dist`.

---

## 6. Remaining Blockers & `RB-02` (`orjson 3.13.0`) Risk Assessment

- **RB-02 (`orjson 3.13.0` — `PYSEC-2026-4403..4406`):**
  - Transitive via `pinecone==11.0.0`; no patched PyPI release exists yet; `Security & Supply Chain CI` (`pip-audit`) remains unsuppressed and failing.
  - **Restricted Private Staging Assessment:** **ACCEPTABLE with compensating controls** because:
    1. `backend/app` has zero direct `orjson` calls (`FastAPI` uses standard `json` on untrusted client requests).
    2. `orjson` is invoked only inside `pinecone` over authenticated TLS to Pinecone's API.
    3. Staging is restricted to authorized testers behind Vercel Deployment Protection + Caddy TLS.
  - **Public Production:** **REMAINS BLOCKED** until an upstream `orjson` fix resolves `pip-audit` or an explicit security sign-off replaces/mitigates the dependency.
- **RB-03 (Staging/Prod Secrets):** Resolved once `backend/.env.staging` is populated on the VM (`Settings.validate_production_secrets` enforces this at startup).
- **RB-04 (Human Review of Golden Dataset):** `78/104` golden dataset cases remain marked `awaiting_human_review` (does not block private staging QA, but should be reviewed before public scientific benchmarking claims).

---

## 7. Post-Deployment Staging Verification Checklist

- [ ] **Health & Readiness:** `GET /api/v1/health/ready` returns `{"status":"ready","database":"connected"}`; `clamav` container reports `healthy`.
- [ ] **Registration & Email Verification:** Sign up a new tester account; confirm real SMTP verification email arrives and activates the account.
- [ ] **Login & 2FA:** Sign in, enable TOTP 2FA, sign out, and sign back in with 2FA challenge + refresh cookie rotation.
- [ ] **Quick & Deep Research (Live E2E):** Run a Quick Research query (`"What is PagedAttention?"`) and a Deep Research query; confirm SSE progress events stream smoothly without proxy buffering.
- [ ] **Literature Discovery & Citation Navigation:** Verify 7-provider search, paper detail view, and claim-to-passage traceability.
- [ ] **Cancellation & Recovery:** Start a Deep Research run, click Cancel, and verify status transitions to `cancelled` without zombie worker overwrites.
- [ ] **Mem0 & Cross-User Isolation:** Save a preference with explicit consent on `/app/memory`, run a continuity query, verify second tester account cannot access it, and verify deletion clears both MongoDB and Mem0.
- [ ] **Security Protections:** Confirm ClamAV rejects EICAR upload, NeMo/MemorySecurityGuard blocks poisoning payload (`400`), and `APP_DEBUG=false` + `COOKIE_SECURE=true`.
- [ ] **Observability (Langfuse):** Verify traces appear in Langfuse with PII/secrets redacted.
- [ ] **Responsive UI:** Check desktop (`1440x900`) and mobile (`390x844`) layouts in an interactive browser.
- [ ] **Backup & Restore:** Run `mongodump` / `mongorestore` drill on the staging VM volume.
- [ ] **Controlled Concurrency Check:** Distinguish synthetic API load (`25` concurrent `/health` / `/memories` / `/research/runs` reads) from live end-to-end Gemini research concurrency (`1–3` concurrent runs within Gemini quota).
