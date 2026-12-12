# EvidenceLedger — Core Backend & Source Ingestion Architecture

> **Branch:** `backend/source-ingestion` (branched cleanly from `main` @ `3090616`)  
> **Scope:** Core FastAPI + MongoDB backend foundation and the `source-ingestion` vertical (Paper Registry, Safe Acquisition, Evidence Extraction, Source Coordinate Traceability, and Audit Trail)  
> **Authority Basis:** Grounded in [SKILL_INVENTORY.md](file:///Users/siva/Documents/EvidenceLedger/docs/architecture/SKILL_INVENTORY.md), [GITHUB_WORKFLOW.md](file:///Users/siva/Documents/EvidenceLedger/docs/GITHUB_WORKFLOW.md), and official vendor documentation where installed skills conflict or omit frameworks.

---

## 1. Architectural Principles & Stack Decisions

Per our cross-skill conflict resolution policy in `SKILL_INVENTORY.md`, the backend stack is locked to avoid conflicting patterns, deprecated drivers, and pre-MVP infrastructure bloat:

| Layer | Chosen Technology & Pattern | Explicit Rejections / Overrides |
|---|---|---|
| **Runtime & Packaging** | Python `3.12+` managed via `uv` (`backend/pyproject.toml`), linted with `ruff`, typechecked with `ty` / `pyright` | No Poetry/unpinned `requirements.txt`, no global host installs |
| **API Framework** | `FastAPI` (`>=0.115` / pinned minor in `pyproject.toml`), Pydantic v2 (`Annotated`, `ConfigDict(extra="forbid")`, explicit return models) | Reject `fastapi-python`'s `...` defaults, `RootModel`, and JS-style conditionals; verify newer FastAPI `0.130+`/`0.163+` helpers against pinned version before use |
| **Database & Driver** | **MongoDB** via official **`PyMongo` async API (`AsyncMongoClient`, `pymongo>=4.9`)** managed in FastAPI `lifespan` | **Never use deprecated `Motor`**, `SQLModel`, `SQLAlchemy`, Queryable Encryption, or Atlas Stream Processing |
| **LLM SDK & Extraction** | Official **`google-genai` Python SDK** (`client.aio.models.generate_content` with `response_schema` + `response.parsed` and explicit stable GA Gemini model config) | Never use legacy `google-generativeai` or hardcoded unpinned `-preview` IDs without env override |
| **Workflow Orchestration** | **LangGraph** (`StateGraph` following official LangGraph documentation directly, persisted state per ingestion run) | No installed LangGraph skill exists; use official vendor docs |
| **Security & Guardrails** | `instruction-surface-security` (strict untrusted-data framing for PDFs/HTML), SSRF IP/DNS allowlisting, `defusedxml`, deterministic numerical span grounding, official **Microsoft Presidio** (`presidio-analyzer`/`anonymizer`) on user inputs, official **NeMo Guardrails Colang 2.0** where conversational inputs apply | Reject `nemo-guardrails` skill's Colang 1.0 / hallucinated Python APIs, reject `code-security`'s invalid `re.match(..., timeout=)`, reject arbitrary `ExecuteCommand` tools |
| **Observability & Evals** | Single shared OpenTelemetry `TracerProvider` configured cleanly for **Langfuse v3/v4 OTLP/SDK** spans; deterministic offline rubric tests (`5–15` curated benchmark papers first) | Never auto-instrument blindly with Grafana `opentelemetry-instrument` over Langfuse; never rely on toy mock regex evaluators |
| **Local Dev & CI** | Root `compose.yaml` (`MongoDB` local replica/instance + backend service per `docker-project-foundations` & `docker-compose-patterns`, loopback `127.0.0.1` ports), GitHub Actions with 40-char SHA pinning (`ci-cd-security`) | No K8s/Helm/ArgoCD/GitOps or `devops-engineer` snippets pre-MVP |

---

## 2. Repository Layout (`backend/`)

Keeping the existing React + Vite + GSAP landing page untouched at the repository root while placing all backend code inside `backend/`:

```text
EvidenceLedger/
├── docs/
│   ├── architecture/
│   │   ├── SKILL_INVENTORY.md
│   │   └── BACKEND_ARCHITECTURE.md
│   └── ...
├── src/                               # Existing Vite + React landing page (untouched)
├── backend/
│   ├── pyproject.toml                 # uv workspace, dependencies, ruff, pytest config
│   ├── uv.lock
│   ├── .env.example                   # Placeholder env vars only (never commit .env)
│   ├── Dockerfile                     # Multi-stage non-root uv/python build (when needed)
│   ├── app/
│   │   ├── main.py                    # FastAPI factory, lifespan (Mongo + HTTPX + GenAI + OTel), routers
│   │   ├── core/
│   │   │   ├── config.py              # pydantic-settings typed configuration
│   │   │   ├── db.py                  # AsyncMongoClient singleton, ping, index initialization
│   │   │   ├── security.py            # SSRF URL validator, MIME/size guards, error sanitization
│   │   │   └── telemetry.py           # Shared TracerProvider + Langfuse v3/v4 span wiring
│   │   ├── models/
│   │   │   ├── common.py              # Pydantic ObjectId/datetime helpers, Problem/Error schemas
│   │   │   ├── paper.py               # Paper registry & bibliographic identity models
│   │   │   ├── artifact.py            # SourceArtifact (PDF/JATS SHA-256 & blob URI) & DocumentChunk
│   │   │   ├── evidence.py            # 5-stage EvidenceRecord & ExtractionRun schemas
│   │   │   └── condition.py           # Canonical LLM inference experimental condition envelope
│   │   ├── repositories/
│   │   │   ├── papers.py              # Idempotent upserts & identifier lookups
│   │   │   ├── artifacts.py           # SHA-256 deduplicated artifact metadata + chunk storage
│   │   │   ├── evidence.py            # Versioned EvidenceRecord storage & audit queries
│   │   │   └── runs.py                # Append-only extraction run logs
│   │   ├── ingestion/
│   │   │   ├── providers/
│   │   │   │   ├── base.py            # Common rate-limited async httpx client protocol
│   │   │   │   ├── crossref.py        # Works metadata, polite pool, Retraction Watch flags
│   │   │   │   ├── openalex.py        # Metadata, is_retracted, tuple-safe abstract rebuild
│   │   │   │   ├── arxiv.py           # Atom API with strict >=3s global rate limit + defusedxml
│   │   │   │   └── unpaywall.py       # /v2/{doi} OA resolution (avoiding broken /v2/search)
│   │   │   ├── acquisition.py         # SSRF-safe downloader, SHA-256 hash, first-page DOI/title verify
│   │   │   ├── parser.py              # PyMuPDF + pdfplumber layout/table/bbox/cell extractor + JATS defusedxml
│   │   │   ├── guardrails.py          # Untrusted-text prompt boundary + deterministic value/quote verifier
│   │   │   ├── extractor.py           # google-genai async structured extractor (`response_schema`)
│   │   │   └── workflow.py            # LangGraph StateGraph orchestrating 7 deterministic/LLM stages
│   │   └── api/
│   │       ├── deps.py                # Annotated FastAPI dependencies (DB collections, services)
│   │       └── v1/
│   │           ├── health.py          # GET /api/v1/health/live, /ready
│   │           ├── papers.py          # POST /resolve, GET /{id}, POST /{id}/ingest
│   │           └── evidence.py        # GET /papers/{id}/evidence, GET /evidence/{record_id}
│   └── tests/
│       ├── conftest.py                # AsyncClient + ASGITransport + clean Mongo test DB lifecycle
│       ├── fixtures/                  # Safe synthetic scholarly XML/JSON/PDF micro-fixtures
│       ├── unit/
│       ├── integration/
│       └── evals/                     # Deterministic coordinate & condition extraction benchmark
└── compose.yaml                       # Local MongoDB + backend dev stack (loopback ports only)
```

---

## 3. MongoDB Data Model (Aligned with EvidenceLedger's 5-Stage Traceability)

Following `mongodb-schema-design`, we strictly avoid embedding unbounded chunk or run arrays inside `papers`. Five collections provide clean normalization, `$jsonSchema` validation, and immutable provenance:

### 3.1 `papers` (Canonical Paper Registry)
- **Purpose:** One canonical record per scientific work regardless of how many identifiers or URLs point to it.
- **Core Fields:** `_id`, `canonical_key` (`doi:...` | `arxiv:...` | `openalex:...`), `identifiers` (`doi`, `arxiv_id`, `pmid`, `pmcid`, `openalex_id`), `title`, `authors` (`list[{name, orcid, affiliation}]`), `year`, `venue`, `publication_type`, `retraction` (`{is_retracted, notice_source, checked_at}`), `oa_status` (`{is_oa, oa_url, license}`), `created_at`, `updated_at`.
- **Indexes:** Unique sparse index on `identifiers.doi`, `identifiers.arxiv_id`, `identifiers.openalex_id`, `canonical_key`.

### 3.2 `source_artifacts` (Immutable Acquired Source Documents)
- **Purpose:** Stores cryptographic provenance for fetched PDFs or JATS XMLs without exceeding MongoDB's 16 MB BSON limit (binary files stored in local artifact store / S3-compatible bucket via `storage_uri`).
- **Core Fields:** `_id`, `paper_id`, `artifact_type` (`pdf` | `jats_xml` | `html`), `source_url`, `sha256`, `byte_size`, `page_count`, `match_verification` (`{verified_by_doi, verified_by_title, method, confidence}`), `extraction_status` (`acquired` | `parsed` | `failed`), `acquired_at`.
- **Indexes:** Unique `(paper_id, sha256)`, `(paper_id, acquired_at desc)`.

### 3.3 `document_chunks` (Coordinate-Anchored Text & Tables)
- **Purpose:** Structured sections, paragraphs, captions, footnotes, and parsed tables indexed with exact spatial/cell coordinates so every extracted claim resolves back to a physical page/table location.
- **Core Fields:** `_id`, `paper_id`, `artifact_id`, `chunk_index`, `kind` (`section_text` | `table` | `caption` | `footnote` | `abstract`), `section_path` (`["4 Experiments", "4.2 Latency"]`), `page_number`, `bbox` (`[x0, y0, x1, y1]`), `table_data` (optional `{table_label, headers, rows, cell_coords}`), `text`, `char_offset_start`, `char_offset_end`.
- **Indexes:** `(artifact_id, page_number, chunk_index)`, `(paper_id, kind)`.

### 3.4 `evidence_records` (5-Stage Verifiable Result Records)
Matches EvidenceLedger's canonical five-stage pipeline (`DESIGN_DIRECTION.md` + `src/data/landingData.ts`):
1. **`claim`:** `verbatim_quote`, `chunk_id`, `char_span` (`[start, end]`), `claim_category` (`latency` | `throughput` | `memory` | `quality_tradeoff`).
2. **`measurement`:** `metric_name` (`TPOT_p50`, `TTFT_p50`, `tok_per_s_per_gpu`, `kv_memory_gb`, etc.), `numeric_value`, `unit`, `aggregation` (`p50` | `p95` | `p99` | `mean` | `unspecified`), `speedup_multiplier`, `baseline_description`.
3. **`conditions` (LLM Inference Execution Envelope):** `model_name`, `model_params_b`, `draft_model`, `quantization_or_precision` (`BF16` | `FP8` | `INT4-AWQ` | `FP16` | `unspecified`), `hardware_sku`, `gpu_count`, `interconnect`, `isl`, `osl`, `batch_size`, `batch_policy` (`continuous` | `static` | `bs=1` | `unspecified`), `kv_cache_precision`, `warmup_iters`, `serving_engine`, `engine_version`.
4. **`source_evidence`:** `artifact_id`, `chunk_id`, `page_number`, `location_label` (e.g., `"Table B · Section 4 · Row 6, Col 3"`), `cell_id`, `bbox`, `raw_cell_text`.
5. **`review_history`:** `status` (`extracted` | `schema_checked` | `flagged` | `curator_reviewed`), `disclosed_fields`, `missing_fields` (e.g., `["warmup_iters", "kv_cache_precision"]`), `grounding_checks` (`{value_found_in_source, quote_found_in_source}`), `completeness_flags`, `reviewer_notes`, `extraction_run_id`, `updated_at`.

> **Epistemic Integrity Rule:** `review_history` explicitly distinguishes *source extraction fidelity & parameter disclosure audit* from real-world hardware re-execution. Missing conditions are recorded as structured flags (`warmup_iters_undisclosed`), never fabricated or silently defaulted.

### 3.5 `extraction_runs` (Append-Only Audit & Cost Log)
- **Core Fields:** `_id`, `paper_id`, `artifact_id`, `langgraph_thread_id`, `langfuse_trace_id`, `model_id`, `prompt_version`, `schema_version`, `stage_timings_ms`, `token_usage`, `estimated_cost_usd`, `status` (`running` | `completed` | `failed`), `error_code`, `created_at`, `completed_at`.

---

## 4. `backend/source-ingestion` Pipeline Architecture

Orchestrated cleanly via a LangGraph `StateGraph` (`app/ingestion/workflow.py`):

```text
[Identifier / PDF Input]
         │
         ▼
1. resolve_paper_node        ── Crossref + OpenAlex + arXiv (3s rate limit) + Retraction check
         │                      → Idempotent upsert into `papers`
         ▼
2. acquire_artifact_node     ── Unpaywall / arXiv PDF URL → SSRF IP check → Stream download
         │                      → SHA-256 check → First-2-page DOI/title match → `source_artifacts`
         ▼
3. parse_layout_node         ── PyMuPDF + pdfplumber (page/bbox/table cell matrix) or JATS defusedxml
         │                      → Persist `document_chunks` with spatial coordinates
         ▼
4. security_guard_node       ── Sanitize untrusted document delimiters (`instruction-surface-security`)
         │                      + Optional Presidio scrub on user-provided query notes
         ▼
5. extract_evidence_node     ── `google-genai` `client.aio.models.generate_content` with strict Pydantic
         │                      `response_schema` over relevant table/experiment `document_chunks`
         ▼
6. verify_grounding_node     ── Deterministic verifier (NO LLM):
         │                      • Checks `numeric_value` & `verbatim_quote` appear in cited `chunk_id`
         │                      • Checks `missing_fields` flags against schema completeness rules
         ▼
7. persist_ledger_node       ── Transactional/atomic write of `evidence_records` + `extraction_runs`
```

---

## 5. Initial HTTP API Surface (`api/v1/`)

| Method | Path | Purpose | Notes |
|---|---|---|---|
| `GET` | `/api/v1/health/live` | Liveness probe | Zero DB I/O |
| `GET` | `/api/v1/health/ready` | Readiness probe | Pings MongoDB (`AsyncMongoClient.admin.command("ping")`) |
| `POST` | `/api/v1/papers/resolve` | Resolve DOI / arXiv ID / OpenAlex ID | Fetches bibliographic metadata + retraction check, idempotent upsert into `papers` |
| `GET` | `/api/v1/papers/{paper_id}` | Retrieve canonical paper & artifacts | Returns `PaperResponse` + linked `source_artifacts` |
| `POST` | `/api/v1/papers/{paper_id}/ingest` | Acquire full text & run evidence extraction | Executes pipeline (or returns existing `evidence_records` unless `force_reextract=true`) |
| `GET` | `/api/v1/papers/{paper_id}/evidence` | List condition-structured evidence records | Filterable by `precision`, `status`, `metric_name` |
| `GET` | `/api/v1/evidence/{record_id}` | Full traceability detail for one record | Returns 5-stage record + cited `document_chunks` table/bbox coordinates |

---

## 6. Security & Reliability Guardrails Built In From Day 1

- **SSRF Defense (`app/core/security.py`):** Before downloading any OpenAlex/Unpaywall/user URL, resolve DNS (`socket.getaddrinfo`) and block loopback, link-local (`169.254.0.0/16`), RFC1918 private networks, and non-HTTPS schemes (disable open redirects or re-validate every hop), plus enforce strict download byte limits (`max_artifact_bytes`, e.g., `50 MB`).
- **XXE / XML Bomb Defense:** All arXiv Atom and JATS XML responses parsed via `defusedxml.ElementTree`, never stdlib `xml.etree.ElementTree`.
- **Untrusted PDF Prompt Injection Boundary:** All extracted PDF/table text passed to Gemini is isolated in tagged `<untrusted_source_document>` blocks with zero tool-execution permissions (`tools=[]`) during extraction, followed by deterministic Python substring/numeric verification before persisting any claim.
- **No Unhandled MongoDB 16 MB Overflow:** Raw PDFs reside in local/object storage keyed by `sha256`; parsed text splits into bounded `document_chunks` documents.
- **Rate Limits Respected by Design:** Process-level async rate limiters enforce `>= 3.0s` spacing for `export.arxiv.org`, polite `mailto` headers for Crossref/Unpaywall, and configurable `OPENALEX_API_KEY` budget guards.

---

## 7. Phased TDD Implementation Sequence on `backend/source-ingestion`

Following `test-driven-development` + `executing-plans` (without broken external helper scripts):

1. **Milestone 1 — Core Foundation (`pyproject.toml`, `compose.yaml`, `app/core`, Health API):**
   - Initialize `backend/` with `uv`, FastAPI, Pydantic v2, `pymongo>=4.9` (`AsyncMongoClient`), `httpx`, `pytest`, `pytest-asyncio`, `ruff`, and `ty`.
   - Set up root `compose.yaml` with local MongoDB `8.x` (loopback `127.0.0.1:27017` only) + `.env.example`.
   - Write failing integration tests for `/api/v1/health/live` and `/api/v1/health/ready`, then implement `db.py` + `main.py` lifespan.
2. **Milestone 2 — MongoDB Schemas, Indexes & Repositories:**
   - Implement Pydantic v2 + MongoDB collection repositories (`papers`, `source_artifacts`, `document_chunks`, `evidence_records`, `extraction_runs`) with startup index/validator creation and repository integration tests.
3. **Milestone 3 — Paper Registry & Academic Metadata Providers:**
   - TDD Crossref, OpenAlex, arXiv (`defusedxml` + 3s limiter), and Unpaywall clients using recorded micro-fixtures + `POST /api/v1/papers/resolve` & `GET /api/v1/papers/{paper_id}`.
4. **Milestone 4 — SSRF-Safe Acquisition & Coordinate Layout Parser:**
   - TDD SSRF validator, SHA-256 artifact store, first-2-page DOI/title checker, and `PyMuPDF` + `pdfplumber` coordinate/table extractor (`document_chunks`).
5. **Milestone 5 — Guarded Gemini + LangGraph Extraction & Evaluation Harness:**
   - Implement `google-genai` async structured extractor + deterministic value/quote verifier + LangGraph `StateGraph` + shared Langfuse OTel spans + `/ingest` and `/evidence` endpoints + golden fixture eval suite.
