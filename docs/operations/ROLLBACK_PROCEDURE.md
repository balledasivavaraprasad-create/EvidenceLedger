# EvidenceLedger — Rollback Procedure (Phase 6F)

## 1. Application Rollback

1. Identify last known healthy Git tag / container image digest.
2. Re-deploy previous `evidenceledger-backend` image and frontend static bundle:
   ```bash
   docker compose pull backend && docker compose up -d --no-deps backend
   ```
3. Verify `GET /api/v1/health/ready` returns `{"status":"ready","database":"connected"}`.

## 2. Schema & Index Safety

- All Phase 5/6 MongoDB index additions (`memories`, `memory_settings`) and partial unique paper indexes are additive and backward-compatible; rolling back application code does not require destructive collection drops.
- Feature flags (`ENABLE_MEMORY=false`, `ENABLE_MEM0=false`, `ENABLE_PINECONE=false`) allow instant runtime rollback of optional subsystems.
