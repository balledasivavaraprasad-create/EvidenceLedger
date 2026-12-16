# EvidenceLedger — Estimated Monthly Operating Costs (Phase 6F)

> **Note:** Figures below are **engineering estimates** based on observed container footprints (`419 MiB` backend, `167 MiB` MongoDB, `1010 MiB` ClamAV) and public serverless pricing tiers; verify current vendor quotes before billing commitment.

| Component | Local Dev | Private Staging | Initial Production (Low–Moderate Beta) |
| --- | --- | --- | --- |
| Frontend Hosting (Vercel / Cloudflare Pages) | `$0` (local Vite) | `$0` (free tier) | `$0 – $20 / mo` (estimated) |
| Backend + Worker + ClamAV (`2 vCPU / 4 GB` container/VM) | `$0` (local Docker) | `$15 – $30 / mo` (estimated) | `$40 – $80 / mo` (estimated) |
| MongoDB (`M0` / `M10` or self-managed) | `$0` (Docker) | `$0 – $15 / mo` | `$57 / mo` (Atlas `M10` estimated) |
| Pinecone Serverless (`evidenceledger-dense-v1` + `sparse-v1`) | `$0` (free starter) | `$0 – $10 / mo` | `$10 – $50 / mo` (usage-based estimate) |
| Gemini API (`gemini-3.5-flash-lite` + `gemini-embedding-001`) | Usage-based (`~$0.10/1M in`) | `$5 – $20 / mo` (estimated) | `$20 – $100 / mo` (workload-dependent estimate) |
| **Estimated Total** | **`$0 / mo`** | **`$20 – $75 / mo`** | **`$127 – $307 / mo`** |
