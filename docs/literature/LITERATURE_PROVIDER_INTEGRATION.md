# Unified Scientific Literature Provider Integration

EvidenceLedger integrates seven external scholarly providers behind a single asynchronous contract (`LiteratureProvider` in `backend/app/literature/providers/base.py`) managed by `LiteratureProviderRegistry`.

## Configured Providers

| Provider | ID | Base URL | Auth Method | Capabilities | Full-Text Support |
|---|---|---|---|---|---|
| OpenAlex | `openalex` | `https://api.openalex.org` | Free `OPENALEX_API_KEY` param (optional) | Search, DOI/ID lookup, abstract, OA lookup, citations | Metadata & OA locations only |
| Crossref | `crossref` | `https://api.crossref.org/works` | Polite pool `CROSSREF_MAILTO` + `User-Agent` | Search, DOI lookup, Retraction Watch updates, citations | Metadata & DOI verification only |
| PubMed / NCBI E-utilities | `pubmed` | `https://eutils.ncbi.nlm.nih.gov/entrez/eutils` | Optional `NCBI_API_KEY`, `NCBI_TOOL_EMAIL`, `NCBI_TOOL_NAME` | Search (`esearch` + `usehistory`), batch `efetch` XML, MeSH, PMID/DOI/PMCID | Bibliographic & abstract only |
| Europe PMC | `europe_pmc` | `https://www.ebi.ac.uk/europepmc/webservices/rest` | Public REST API | Search (`resultType=core`), PMID/PMCID/DOI lookup, abstract, OA detection | Permitted `fullTextXML` when `isOpenAccess=Y` |
| PubMed Central (PMC) | `pmc` | `https://pmc.ncbi.nlm.nih.gov` | Public developer APIs (OA Subset restricted) | ID Converter (`idconv`), OAI-PMH (`GetRecord`), BioC XML (`pmcoa.cgi`) | BioC XML only for verified OA Subset |
| Unpaywall | `unpaywall` | `https://api.unpaywall.org/v2` | Registered `UNPAYWALL_EMAIL` param (required) | DOI OA location & license resolution (`/v2/{doi}`) | Location resolution only (`/v2/search` retired) |
| Semantic Scholar | `semantic_scholar` | `https://api.semanticscholar.org/graph/v1` | Optional `x-api-key` (`SEMANTIC_SCHOLAR_API_KEY`) | Search, DOI/PMID/S2 lookup, batch lookup, citations/references | OA PDF link metadata only |

## Environment Variables & Toggles

```env
OPENALEX_API_KEY=
CROSSREF_MAILTO=
NCBI_API_KEY=
NCBI_TOOL_EMAIL=
NCBI_TOOL_NAME=EvidenceLedger
UNPAYWALL_EMAIL=
SEMANTIC_SCHOLAR_API_KEY=

ENABLE_OPENALEX=true
ENABLE_CROSSREF=true
ENABLE_PUBMED=true
ENABLE_EUROPE_PMC=true
ENABLE_PMC=true
ENABLE_UNPAYWALL=true
ENABLE_SEMANTIC_SCHOLAR=true

LITERATURE_REQUEST_TIMEOUT=20
LITERATURE_MAX_RETRIES=3
LITERATURE_MAX_RESULTS_PER_SOURCE=20
LITERATURE_CACHE_TTL_SECONDS=3600
LITERATURE_MAX_CONCURRENT_PROVIDERS=5
```

## Rate Limiting, Retries & Circuit Breaking

- **Rate Limits:** Per-provider `AsyncRateLimiter` instances enforce minimum inter-request intervals (e.g., NCBI E-utilities enforces `<=3 req/s` unauthenticated and `<=10 req/s` when `NCBI_API_KEY` is present; Semantic Scholar backs off to `~0.9 req/s` without `SEMANTIC_SCHOLAR_API_KEY`).
- **Retries:** Transient `429` (honoring `Retry-After`), timeouts, and `5xx` outages retry with exponential backoff + jitter up to `LITERATURE_MAX_RETRIES`. Permanent `401/403` auth errors and `404` responses never retry.
- **Circuit Breaker:** Opens after 5 consecutive failures for 45 seconds so degraded upstreams do not stall unified searches.

## Local Testing

```bash
cd backend
uv run ruff check .
uv run ty check
uv run pytest tests/unit/test_literature_providers.py tests/integration/test_literature_api.py -v
```
