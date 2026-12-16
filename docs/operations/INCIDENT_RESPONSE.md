# EvidenceLedger — Incident Response Runbook (Phase 6F)

## 1. Severity Classification

- **SEV-1 (Critical):** Credential/secret exposure, unauthorized cross-user data access, database corruption, or production outage.
- **SEV-2 (High):** Gemini/Pinecone sustained outage, ClamAV failure on uploads, or elevated 5xx error rates.
- **SEV-3 (Medium):** Single literature provider rate-limit/timeout, Mem0 latency degradation (auto-falls back to MongoDB).

## 2. Immediate Actions

1. **Credential Exposure:** Revoke/rotate compromised key at provider (Gemini, Pinecone, MongoDB, JWT secret, SMTP) immediately, update runtime secret store, and recreate backend containers.
2. **AI / Memory Anomaly:** Disable `ENABLE_MEM0=false` or `ENABLE_MEMORY=false` via runtime env without redeploying code; `MemoryOrchestrator` degrades cleanly.
3. **Upload / Malware Alert:** Confirm `ENABLE_CLAMAV=true` (fail-closed) and inspect quarantined artifacts.
