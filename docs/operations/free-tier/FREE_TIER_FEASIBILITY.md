# EvidenceLedger — Zero-Cost Free-Tier Feasibility Analysis

**Objective:** Run a functional portfolio demonstration of EvidenceLedger at **$0/month** recurring infrastructure cost using **Vercel Hobby**, **Render Free**, **MongoDB Atlas M0**, **Pinecone Free**, **Gemini Free Quota**, **Mem0 (open-source)**, and **Langfuse Free**.

## 1. Platform Constraint Verification

| Platform | Free-Tier Limits | Impact on EvidenceLedger |
| --- | --- | --- |
| **Render Free Web Service** | `512 MB` RAM hard limit, `0.1` shared CPU, `750` free instance-hours/month shared across all free services, automatic spin-down after ~15 min idle, cold starts (`15–50s`), **no persistent disks** (ephemeral filesystem), **no Private Services (`pserv`)** on free tier | Cannot host ClamAV (`~1010 MiB` RAM). Total hours across `N` services cannot exceed `750h/mo` (`750/N` hours per service). Ephemeral disk means all durable state must live in MongoDB Atlas / Pinecone. |
| **Vercel Hobby** | `$0/mo`, static SPA hosting + serverless functions (10s–60s execution limits, not ideal for long SSE) | Ideal for static React + Vite + GSAP bundle; frontend calls Render backend directly via `VITE_API_BASE_URL` for uninterrupted SSE streaming. |
| **MongoDB Atlas M0** | `$0/mo`, `512 MB` storage, shared RAM, max ~500 connections | Sufficient for portfolio demo metadata, users, runs, checkpoints, and memories; must not store large raw PDFs. |
| **Pinecone Free** | Existing serverless indexes (`evidenceledger-dense-v1`, `evidenceledger-sparse-v1`) | Isolated via staging namespaces (`mem0-personal-memory-free`). |
| **Gemini Free Quota** | Rate-limited RPM/TPM (`gemini-3.5-flash-lite`, `gemini-embedding-001`) | `InferenceGateway` circuit breakers + bounded retries handle quota limits gracefully. |

## 2. Measured Component Memory Footprint (Linux Container)

Measured directly inside `evidenceledger-backend` (`Python 3.13`, `ru_maxrss`):

| Stage / Component | Cumulative RSS (MB) | Delta (MB) | Init Time (ms) |
| --- | --- | --- | --- |
| Base Python 3.13 | `12.0` | `+12.0` | — |
| Core Web + DB (`fastapi`, `pymongo`, `httpx`, `pydantic`) | `55.3` | `+43.3` | `474` |
| `google-genai` + `pinecone` | `80.9` | `+25.6` | `261` |
| PDF Parsers (`pymupdf`/`fitz`, `pdfplumber`) | `124.8` | `+43.9` | `233` |
| `app.main` full import (API + Research + Auth) | `230.4` | — | `1501` |
| Presidio + `en_core_web_sm` + `SecretRedactor` | `271.6` | `+41.2` | `1354` |
| NeMo Guardrails (`LLMRails`) | `272.8` | `+1.2` | `55` |
| `Mem0MemoryProvider` (`mem0.Memory`) | `344.5` | `+71.7` | `3539` |
| **ClamAV (`clamav/clamav-debian:latest`)** | **`~1010.0 MiB`** | — | **~120s** |

## 3. Feasibility Verdict

- **Feasible at `$0/mo`:** Yes, for portfolio demonstration with **1 Render Free Web Service** (`evidenceledger-backend` tuned for `< 420 MB` peak) + **Vercel Hobby** + **MongoDB Atlas M0** + **Pinecone Free**.
- **Not Feasible at `$0/mo`:** **ClamAV** (`~1010 MiB` RAM exceeds `512 MB`). Rather than weakening security by faking scans with MIME/extension checks, untrusted document upload/ingestion is **failed closed** (`503`) when `ENABLE_CLAMAV=false`, while metadata and abstract-based scientific research remain 100% operational.
