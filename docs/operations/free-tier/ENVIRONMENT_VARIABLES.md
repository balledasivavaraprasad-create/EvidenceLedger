# EvidenceLedger — Free-Tier Environment Variables

Template file: [backend/.env.free.example](../../../backend/.env.free.example)

| Variable | Value / Classification | Purpose |
| --- | --- | --- |
| `APP_ENV` | `staging` | Enables `validate_production_secrets` startup checks |
| `APP_DEBUG` | `false` | Disables debug tracebacks |
| `COOKIE_SECURE` / `COOKIE_SAMESITE` | `true` / `none` | Cross-origin HttpOnly cookies (`vercel.app` -> `onrender.com`) |
| `APP_CORS_ORIGINS` / `FRONTEND_BASE_URL` | Exact Vercel `https://` URL | Strict CORS allowlist |
| `JWT_SECRET_KEY` | Secret (`>= 32` chars) | JWT signing |
| `MONGODB_URI` / `MONGODB_DB_NAME` | Atlas M0 URI / `evidenceledger_free` | Isolated free-tier DB |
| `ARTIFACT_STORAGE_DIR` / `MEM0_HISTORY_DB_PATH` | `/tmp/...` | Ephemeral container paths |
| `MEMORY_LAZY_WARMUP` | `true` | Keeps idle RSS at `~193 MiB` |
| `MEM0_PINECONE_NAMESPACE` | `mem0-personal-memory-free` | Isolates free-tier Mem0 vectors |
| `ENABLE_CLAMAV` / `REQUIRE_CLAMAV_FOR_UPLOADS` | `false` / `true` | Fail-closed upload policy without ClamAV |
| `GEMINI_API_KEY`, `PINECONE_API_KEY` | Secrets | Inference & vector retrieval |
| `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL` | Secrets | Email verification & recovery |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | Optional | Redacted observability traces |
| `VITE_API_BASE_URL` | Render `https://` URL (Vercel) | Direct API + SSE connection |
