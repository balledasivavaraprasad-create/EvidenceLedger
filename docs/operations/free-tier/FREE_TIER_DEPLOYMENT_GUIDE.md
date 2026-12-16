# EvidenceLedger — Zero-Cost Deployment Guide (Vercel + Render Free + Atlas M0)

1. **MongoDB Atlas M0 (`$0`):** Create an `M0` cluster (`evidenceledger_free`), create DB user with `readWrite`, and allow Render outbound IPs in Network Access.
2. **Pinecone Free Isolation:** Reuse existing `evidenceledger-dense-v1` and `evidenceledger-sparse-v1`; set `MEM0_PINECONE_NAMESPACE=mem0-personal-memory-free`.
3. **Render Free Blueprint (`$0`):**
   - In Render Dashboard -> **New -> Blueprint**, select `render.free.yaml` from `main`.
   - Populate `sync: false` env vars (`MONGODB_URI`, 32+ char `JWT_SECRET_KEY`, `GEMINI_API_KEY`, `PINECONE_API_KEY`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `OPENALEX_API_KEY`, `CROSSREF_MAILTO`, `UNPAYWALL_EMAIL`, `NCBI_TOOL_EMAIL`, optional `LANGFUSE_*`).
4. **Vercel Hobby (`$0`):**
   - Import repo in Vercel (`npm run build` -> `dist`), set `VITE_API_BASE_URL=https://<your-render-service>.onrender.com`.
   - Restrict tester access via invitation-only registration / disabled public signups if desired (Vercel Pro is not required).
5. **Finalize CORS:** Set `APP_CORS_ORIGINS=["https://<your-vercel-app>.vercel.app"]` and `FRONTEND_BASE_URL=https://<your-vercel-app>.vercel.app` on Render.
6. **Spin-Down & Recovery:** Do **not** add artificial keep-alive pings. Idle spin-down preserves the 750h/mo free allowance; on next request, `DurableResearchWorker.start()` automatically calls `reclaim_stale_runs()` to recover interrupted runs.
