# EvidenceLedger — Production Deployment Architecture (Phase 6F)

## 1. Recommended Topology (Simplest Viable Production Stack)

Kubernetes is **not** justified at initial beta/production scale. Use a managed single-region stack:

- **Frontend:** Static Vite bundle (`npm run build`) served via CDN/edge hosting (Vercel / Cloudflare Pages) with strict HTTPS and security headers.
- **Backend API + Durable Research Worker:** Containerized FastAPI (`backend/Dockerfile`, `evidenceledger-backend`) running on a managed container platform (e.g., Cloud Run / Fly.io / single-node Docker Compose VM with reverse-proxy TLS).
- **Database:** Managed MongoDB Atlas (`M10` or secured dedicated `mongo:8.0` with TLS + auth + automated snapshots).
- **Vector Index (Derived):** Existing Pinecone serverless indexes (`evidenceledger-dense-v1`, `evidenceledger-sparse-v1`) rebuildable from MongoDB canonical data.
- **Antivirus Sidecar:** Dedicated `clamav/clamav-debian:latest` container (`1.0 GiB` RAM) on private internal network.
- **Observability:** `TelemetryManager` (`backend/app/core/telemetry.py`) with Langfuse (`LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` configured in runtime env; `SecretRedactor` + Presidio privacy redaction applied before export).

## 2. Production Configuration Gate

`backend/.env.production.example` documents all required settings. `Settings.validate_production_secrets()` fails startup immediately when `APP_ENV` is `staging` or `production` and `JWT_SECRET_KEY` is default/short, `APP_DEBUG=true`, `COOKIE_SECURE=false`, or `APP_CORS_ORIGINS` is empty.
