# EvidenceLedger

**Research you can trace. Results you can compare.**

EvidenceLedger is a verifiable scientific research results platform for ML researchers and engineers. It discovers scientific papers across seven federated scholarly providers, retrieves hybrid dense/sparse/BM25 evidence, synthesizes grounded findings with claim-level citation verification, and tracks experimental conditions for comparability.

## Hosted Portfolio Demonstration (Restricted Staging)

- **Frontend (Vercel Hobby):** https://evidenceledger.vercel.app
- **Backend API (Render Free):** https://evidenceledger-api.onrender.com/api/v1/health/ready
- **Access Posture:** Restricted portfolio staging (`STAGING_ALLOWED_EMAILS` server-side allowlist). Not unrestricted public production; `RB-02` (`orjson 3.13.0` transitive via `pinecone`) remains tracked and unsuppressed.

### Cold-Start & Free-Tier Expectations
- **Cold Starts:** Render Free spins down after ~15 minutes of inactivity; the first request after spin-down takes `~15–50s` while the container boots.
- **ClamAV Fail-Closed:** Because ClamAV requires `~1.0 GiB` RAM (exceeding Render Free's `512 MB` limit), untrusted PDF/document uploads are disabled fail-closed (`CLAMAV_UNAVAILABLE_FAIL_CLOSED`). Metadata and abstract-based Quick Research, literature discovery, hybrid retrieval, and governed memory remain operational.

## Architecture & Technology Stack

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS v4, GSAP, React Router, TanStack Query, Zod, Lucide Icons (hosted on **Vercel Hobby**).
- **Backend & Durable Worker:** FastAPI, Python 3.13, `uv`, MongoDB (`PyMongo` async), `DurableResearchWorker` with checkpointing & worker fencing, `InferenceGateway` (Gemini), `HybridRetriever` (Pinecone dense/sparse + BM25 + RRF), `NeMo Guardrails`, `Microsoft Presidio`, `Mem0` (`mem0ai`) (hosted as a single `512 MB` container on **Render Free**).
- **Databases & External Services:** **MongoDB Atlas M0** (`evidenceledger_free`), **Pinecone Serverless** (isolated `public-corpus-free` and `mem0-personal-memory-free` namespaces), **Gemini API**, **Resend** (HTTPS email verification over port 443), and optional **Langfuse** / OpenTelemetry.
- **7 Literature Providers:** OpenAlex, Crossref, PubMed, Europe PMC, PubMed Central (PMC), Unpaywall, and Semantic Scholar.

## Local Development

```bash
# 1. Start MongoDB, ClamAV, and FastAPI backend
MONGODB_HOST_PORT=27117 BACKEND_HOST_PORT=8100 docker compose up -d --build

# 2. Start Vite frontend (http://localhost:5173)
npm install
npm run dev
```

### Verification Commands

```bash
# Backend lint, typecheck, and tests
cd backend && uv run ruff check . && uv run ty check && uv run pytest -q

# Frontend lint, typecheck, unit tests, and E2E
npm run lint && npm run typecheck && npm run test
```
