# Unified Literature Ingestion Pipeline

## Search & Identity Resolution Flow

1. `POST /api/v1/literature/search` validates `LiteratureSearchRequest` and classifies the query domain (`biomedical` vs `interdisciplinary`) from keywords and optional PICO terms.
2. `UnifiedLiteratureSearchService` checks `research_searches` TTL cache (`LITERATURE_CACHE_TTL_SECONDS`).
3. On cache miss, enabled providers with `SEARCH` capability run concurrently under `asyncio.Semaphore(LITERATURE_MAX_CONCURRENT_PROVIDERS)`. Provider errors are isolated and surfaced in `provider_failures` (`partial_failure: true`) without failing the entire search.
4. `deduplicate_provider_records` merges cross-provider hits deterministically: Normalized DOI -> PMCID -> PMID -> arXiv ID -> OpenAlex/S2 ID -> strict normalized title + year + first-author surname.
5. When `UNPAYWALL_EMAIL` is set, top DOI-bearing candidates without OA locations are enriched via Unpaywall `/v2/{doi}`.
6. Canonical records are persisted into `papers`, per-provider attribution & citation counts into `paper_sources`, and rights into `paper_access_rights`.

## Rights-Gated Full-Text Retrieval & RAG Handoff

1. `POST /api/v1/literature/papers/{paper_id}/retrieve` validates `tdm_permitted == "allowed"` and `storage_permitted == "allowed"`, creates an idempotent `literature_ingestion_jobs` record (`202 Accepted`), and schedules `FulltextRetrievalService.execute_job` asynchronously.
2. Retrieval prefers structured JATS/BioC XML from Europe PMC or PMC OA Subset over PDF, falling back to `ArtifactAcquisitionService` for SSRF-checked HTTPS PDFs (`validate_outbound_url` + redirect validation + size limit).
3. XML payloads are parsed safely using `defusedxml` (`parse_jats_xml_to_chunks`), persisted as SHA-256 deduplicated `source_artifacts`, `paper_fulltexts`, and `document_chunks`.
4. When `run_rag_extraction=true` AND `ai_processing_permitted == "allowed"`, the existing LangGraph ingestion workflow (`build_ingestion_workflow`) extracts grounded claims into `evidence_records`.
