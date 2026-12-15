# EvidenceLedger V2 — Security Performance Overhead

## Observed Latency Measurements (`evidenceledger-backend-1`)

| Component | Cold Init | Warm p50 | Warm p95 | Notes |
|---|---:|---:|---:|---|
| **Presidio + SecretRedactor** (`PrivacyProtectionService`) | 69.5 ms | 1.17 ms | 497.32 ms | Singleton reused across requests; zero external model downloads |
| **NeMo Guardrails** (`NeMoGuardrailsService` Input + Retrieval) | Included above | 0.35 ms | 0.94 ms | Deterministic + Colang fast path; 0 extra LLM calls |
| **MalwareScanner** (`scan_bytes`, SHA-256 cached) | — | 0.00 ms | < 1.0 ms | EICAR, magic bytes, active PDF/XXE checks; optional `clamd` |

## End-to-End Impact
- **Pre-Phase 2 Live Run Reference**: `7.6 s` (`7599.69 ms`).
- **Phase 2 Overhead Added**: `< 2 ms` warm median across input, retrieval, and output rails (`0` extra LLM calls, `0` extra tokens).
- **Resource Footprint**: `spacy.blank("en")` + Presidio + NeMo `RailsConfig` share one cached singleton per backend worker, avoiding per-request NLP initialization.
