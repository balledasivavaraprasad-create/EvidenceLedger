# EvidenceLedger V2 — Security Performance Overhead

## Root Cause of Prior `497.32 ms` Presidio p95 & Fix
- **Root Cause**: `tldextract` (invoked internally by Presidio's `EmailRecognizer`) lazily initialized its Public Suffix List on the **first `.analyze()` call**, causing a `497.32 ms` spike on iteration 0 while subsequent calls ran in `~1.17 ms`.
- **Fix Applied**: `PrivacyProtectionService.__init__()` now runs a one-time `"warmup@example.com"` sanitization at singleton initialization (`COLD_INIT_MS=150.0 ms`).

## Observed Latency After Fix (100 Warm Requests)

| Component | Cold Init | Warm p50 | Warm p95 | Warm p99 |
|---|---:|---:|---:|---:|
| **Presidio + SecretRedactor** (`PrivacyProtectionService`) | 150.0 ms | **2.86 ms** | **3.15 ms** | **3.76 ms** |
| **NeMo Guardrails** (`NeMoGuardrailsService` Input + Retrieval) | Included | **0.35 ms** | **0.94 ms** | — |
| **MalwareScanner** (`scan_bytes`, SHA-256 cached) | — | **0.00 ms** | < 1.0 ms | — |

- **End-to-End Impact**: `< 4 ms` warm overhead at p95 (`0` extra LLM calls, `0` extra tokens) vs the `7.6 s` (`7599.69 ms`) live research baseline.
