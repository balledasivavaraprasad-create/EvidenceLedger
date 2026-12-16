# EvidenceLedger — Resource Requirements & Memory Profile

## Measured Container Footprint (`docker stats --no-stream`)
- `evidenceledger-backend-1` (FastAPI + Uvicorn + Presidio `en_core_web_sm` + NeMo `Guardrails` + bounded `VersionedResearchCache` + singleton `InferenceGateway`): **302.6 MiB** (`3.81%` of `7.75 GiB`, `0.55% CPU`).
  - Cold idle baseline: `187.8 MiB` -> Warm with Presidio (`+72.8 MiB`) + NeMo + bounded LRU caches: `302.6 MiB` (down from `503.9 MiB` unbounded).
- `evidenceledger-clamav-1` (`clamav/clamav-debian:latest` shared daemon): **1014 MiB** (`12.78%`, `0.00% CPU` idle). Shared across backend replicas rather than duplicated per worker.
- `evidenceledger-mongodb-1` (`mongo:8.0`): **190.8 MiB** (`2.40%`, `1.07% CPU`).

## Recommended Staging Allocation
- **Backend**: `1 vCPU`, `1 GiB` RAM per replica (headroom above `~303 MiB` warm RSS).
- **ClamAV**: `1 vCPU`, `1.5 GiB` RAM (shared single service).
- **MongoDB**: `1 vCPU`, `1 GiB` RAM.
