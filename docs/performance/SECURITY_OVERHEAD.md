# EvidenceLedger V2 — Security Performance Overhead

## Observed Latency & Container Footprint (Inside `evidenceledger-backend-1`)

| Component | Warm p50 | Warm p95 | Warm p99 | Notes |
|---|---:|---:|---:|---|
| **Presidio (`en_core_web_sm`) + SecretRedactor** | **1.68 ms** | **2.27 ms** | **2.70 ms** | 50 warm iterations; cold NER load `341.7 ms` (`+72.8 MiB` RSS) at singleton startup |
| **NeMo `Guardrails.generate_async` (Colang)** | **4.84 ms** | **5.19 ms** | **5.35 ms** | 30 warm iterations; executes real `el input rail` Colang subflow with zero extra LLM calls |
| **ClamAV `clamd` `zINSTREAM` (Uncached PDF)** | **1.24 ms** | **1.69 ms** | **2.24 ms** | 25 unique uncached payloads; first scan `37.72 ms`; SHA-256 cached clean lookup `< 0.01 ms` |

## Container Memory (`docker stats --no-stream`)
- `evidenceledger-backend-1` (FastAPI + Presidio `en_core_web_sm` + NeMo `Guardrails`): **187.8 MiB**
- `evidenceledger-clamav-1` (`clamav/clamav-debian:latest` with loaded virus DB): **995.5 MiB**
- `evidenceledger-mongodb-1` (`mongo:8.0`): **179.1 MiB**

## End-to-End Live Research Pipeline Impact
- Live research run (`"How does speculative decoding improve LLM inference latency?"`) with NeMo Colang runtime, Presidio `en_core_web_sm`, ClamAV `clamd`, live Pinecone hybrid retrieval, and Gemini synthesis completed in **11.52 s** (`12` verified citations, `6` key findings).
- Security controls add **~7.8 ms p50 / ~9.2 ms p99** combined per-request/document overhead (`< 0.1%` of end-to-end research latency) with **0 extra LLM API calls**.
