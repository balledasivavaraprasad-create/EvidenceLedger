import asyncio
import hashlib
import json
from datetime import timedelta
from typing import Literal

from app.core.config import Settings
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.literature.models.records import (
    PaperAccessRightsDocument,
    ProviderFailureRecord,
    ResearchSearchDocument,
)
from app.literature.providers.base import LiteratureProvider, ProviderCapability, ProviderError
from app.literature.providers.unpaywall import UnpaywallProvider
from app.literature.schemas.literature import (
    LiteratureSearchRequest,
    LiteratureSearchResponse,
    NormalizedProviderPaper,
    SearchFilters,
    UnifiedRankedPaper,
)
from app.literature.services.access_resolver import AccessResolver
from app.literature.services.deduplication import (
    MergedPaperCluster,
    deduplicate_provider_records,
)
from app.models.common import utc_now
from app.models.paper import PaperDocument, normalize_doi
from app.repositories.literature import LiteratureRepository
from app.repositories.papers import PaperRepository

_BIOMEDICAL_KEYWORDS = {
    "clinical",
    "trial",
    "patient",
    "patients",
    "hypertension",
    "blood pressure",
    "disease",
    "therapy",
    "drug",
    "randomized",
    "mesh",
    "biomedical",
    "cancer",
    "diabetes",
    "mortality",
    "cohort",
}


def detect_query_domain(
    query: str, pico: dict[str, object] | None = None
) -> Literal["biomedical", "interdisciplinary"]:
    """Route biomedical queries cleanly vs general interdisciplinary/ML queries."""
    haystack = query.lower()
    if pico:
        haystack += " " + " ".join(str(v).lower() for v in pico.values() if v)
    if any(kw in haystack for kw in _BIOMEDICAL_KEYWORDS):
        return "biomedical"
    return "interdisciplinary"


def _extract_pico_terms(pico: dict[str, object] | None) -> list[str]:
    if not pico:
        return []
    terms: list[str] = []
    for val in pico.values():
        if isinstance(val, str):
            terms.extend(t.lower() for t in val.split() if len(t) >= 3)
        elif isinstance(val, list):
            for item in val:
                terms.extend(t.lower() for t in str(item).split() if len(t) >= 3)
    return list(dict.fromkeys(terms))


def score_cluster(
    *,
    paper: PaperDocument,
    rights: PaperAccessRightsDocument,
    query: str,
    pico_terms: list[str],
    exact_doi: str | None,
) -> tuple[float, list[str]]:
    """Deterministic, transparent relevance scoring (never equates citation count with quality)."""
    score = 0.0
    reasons: list[str] = []

    if exact_doi and paper.identifiers.doi == exact_doi:
        score += 100.0
        reasons.append("exact_doi_match")

    q_tokens = {tok.lower() for tok in query.split() if len(tok) >= 3}
    text = f"{paper.title} {paper.abstract or ''}".lower()
    title_low = paper.title.lower()

    title_hits = sum(1 for tok in q_tokens if tok in title_low)
    body_hits = sum(1 for tok in q_tokens if tok in text)
    if title_hits:
        score += title_hits * 8.0
        reasons.append(f"title_terms:{title_hits}")
    if body_hits:
        score += body_hits * 3.0
        reasons.append(f"abstract_title_overlap:{body_hits}")

    if pico_terms:
        pico_hits = sum(1 for t in pico_terms if t in text)
        if pico_hits:
            score += pico_hits * 3.5
            reasons.append(f"pico_overlap:{pico_hits}")

    if paper.year:
        recency_bonus = max(0.0, min(6.0, (paper.year - 2015) * 0.5))
        score += recency_bonus

    if len(paper.sources) > 1:
        score += min(6.0, (len(paper.sources) - 1) * 2.0)
        reasons.append(f"multi_provider_corroborated:{len(paper.sources)}")

    if rights.access_status in {"open_access", "repository_copy_available"}:
        score += 2.5
        reasons.append("oa_available")

    if paper.retraction.is_retracted:
        score -= 50.0
        reasons.append("retraction_penalty")

    return round(score, 3), reasons


class UnifiedLiteratureSearchService:
    """Concurrent multi-provider orchestrator with caching, deduplication & OA resolution."""

    def __init__(
        self,
        *,
        registry: LiteratureProviderRegistry,
        paper_repo: PaperRepository,
        lit_repo: LiteratureRepository,
        settings: Settings,
        access_resolver: AccessResolver | None = None,
    ) -> None:
        self._registry = registry
        self._paper_repo = paper_repo
        self._lit_repo = lit_repo
        self._settings = settings
        self._access_resolver = access_resolver or AccessResolver()

    def _select_providers(
        self, domain: Literal["biomedical", "interdisciplinary"], requested: list[str]
    ) -> list[LiteratureProvider]:
        enabled = self._registry.list_enabled(
            capability=ProviderCapability.SEARCH,
            names=requested or None,
        )
        if domain == "biomedical":
            priority = {
                "pubmed": 0,
                "europe_pmc": 1,
                "openalex": 2,
                "semantic_scholar": 3,
                "crossref": 4,
            }
        else:
            priority = {
                "openalex": 0,
                "semantic_scholar": 1,
                "crossref": 2,
                "europe_pmc": 3,
                "pubmed": 4,
            }
        enabled.sort(key=lambda p: priority.get(p.provider_id, 99))
        return enabled

    def _build_cache_key(self, req: LiteratureSearchRequest, domain: str) -> str:
        raw = json.dumps(
            {
                "q": req.query.strip().lower(),
                "domain": domain,
                "year_from": req.year_from,
                "year_to": req.year_to,
                "study_type": req.study_type,
                "sources": sorted(req.sources),
                "oa": req.open_access_only,
                "limit": req.limit,
            },
            sort_keys=True,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    async def search(
        self,
        req: LiteratureSearchRequest,
        *,
        owner_user_id: str | None = None,
    ) -> LiteratureSearchResponse:
        domain = detect_query_domain(req.query, req.pico)
        cache_key = self._build_cache_key(req, domain)

        if not req.bypass_cache:
            cached = await self._lit_repo.get_cached_search(cache_key)
            if cached is not None:
                items: list[UnifiedRankedPaper] = []
                pico_terms = _extract_pico_terms(req.pico)
                for pid in cached.paper_ids[: req.limit]:
                    paper = await self._paper_repo.get_by_id(pid)
                    if paper is None:
                        continue
                    rights = await self._lit_repo.get_access_rights(
                        pid
                    ) or PaperAccessRightsDocument(paper_id=pid)
                    s_val, reasons = score_cluster(
                        paper=paper,
                        rights=rights,
                        query=req.query,
                        pico_terms=pico_terms,
                        exact_doi=normalize_doi(req.query),
                    )
                    items.append(
                        UnifiedRankedPaper(
                            paper=paper,
                            access_rights=rights,
                            relevance_score=s_val,
                            ranking_reasons=reasons,
                        )
                    )
                return LiteratureSearchResponse(
                    search_id=cached.id,
                    query=req.query,
                    domain=domain,
                    cache_hit=True,
                    partial_failure=bool(cached.provider_failures),
                    providers_queried=cached.providers_queried,
                    providers_succeeded=cached.providers_succeeded,
                    provider_failures=cached.provider_failures,
                    total_results=len(items),
                    items=items,
                )

        providers = self._select_providers(domain, req.sources)
        pico_terms = _extract_pico_terms(req.pico)
        filters = SearchFilters(
            year_from=req.year_from,
            year_to=req.year_to,
            study_type=req.study_type,
            sources=req.sources,
            open_access_only=req.open_access_only,
            pico_terms=pico_terms,
        )
        per_source_limit = min(req.limit, self._settings.literature_max_results_per_source)
        sem = asyncio.Semaphore(self._settings.literature_max_concurrent_providers)

        async def _run_provider(
            provider: LiteratureProvider,
        ) -> tuple[str, list[NormalizedProviderPaper], ProviderFailureRecord | None]:
            async with sem:
                try:
                    rows = await provider.search(req.query, filters=filters, limit=per_source_limit)
                    return provider.provider_id, rows, None
                except ProviderError as exc:
                    return (
                        provider.provider_id,
                        [],
                        ProviderFailureRecord(
                            provider=provider.provider_id,
                            error_type=exc.error_type,
                            message=str(exc),
                        ),
                    )
                except Exception as exc:
                    return (
                        provider.provider_id,
                        [],
                        ProviderFailureRecord(
                            provider=provider.provider_id,
                            error_type="unexpected_error",
                            message=type(exc).__name__,
                        ),
                    )

        outcomes = await asyncio.gather(*(_run_provider(p) for p in providers))

        providers_queried = [p.provider_id for p in providers]
        providers_succeeded: list[str] = []
        provider_failures: list[ProviderFailureRecord] = []
        all_records: list[NormalizedProviderPaper] = []

        for pid, rows, failure in outcomes:
            if failure is not None:
                provider_failures.append(failure)
            else:
                providers_succeeded.append(pid)
                all_records.extend(rows)

        clusters: list[MergedPaperCluster] = deduplicate_provider_records(all_records)

        # Optional DOI OA enrichment via Unpaywall for top candidates missing OA info
        unpaywall = self._registry.get("unpaywall")
        if isinstance(unpaywall, UnpaywallProvider) and unpaywall.is_authenticated:
            enrich_targets = [
                c
                for c in clusters[: min(10, req.limit)]
                if c.identifiers.doi and not any(r.oa_locations for r in c.records)
            ]

            async def _enrich_unpaywall(cluster: MergedPaperCluster) -> None:
                if not cluster.identifiers.doi:
                    return
                try:
                    up_rec = await unpaywall.fetch_by_identifier(cluster.identifiers.doi)
                    cluster.add_record(up_rec)
                except Exception:
                    return None

            if enrich_targets:
                await asyncio.gather(*(_enrich_unpaywall(c) for c in enrich_targets))

        exact_doi = normalize_doi(req.query) if req.query.strip().startswith("10.") else None
        ranked: list[UnifiedRankedPaper] = []

        for cluster in clusters:
            paper_candidate = cluster.to_paper_document()
            persisted_paper = await self._paper_repo.upsert_paper(paper_candidate)

            source_docs = cluster.build_source_documents(persisted_paper.id)
            await self._lit_repo.upsert_paper_sources(source_docs)

            rights = self._access_resolver.resolve(
                paper=persisted_paper,
                locations=cluster.all_oa_locations(),
                source_records=cluster.records,
            )
            persisted_rights = await self._lit_repo.upsert_access_rights(rights)

            s_val, reasons = score_cluster(
                paper=persisted_paper,
                rights=persisted_rights,
                query=req.query,
                pico_terms=pico_terms,
                exact_doi=exact_doi,
            )
            ranked.append(
                UnifiedRankedPaper(
                    paper=persisted_paper,
                    access_rights=persisted_rights,
                    relevance_score=s_val,
                    ranking_reasons=reasons,
                    citations_by_provider=cluster.build_citations_by_provider(),
                )
            )

        ranked.sort(key=lambda item: item.relevance_score, reverse=True)
        final_items = ranked[: req.limit]

        search_doc = ResearchSearchDocument(
            cache_key=cache_key,
            owner_user_id=owner_user_id,
            query=req.query,
            domain=domain,
            providers_queried=providers_queried,
            providers_succeeded=providers_succeeded,
            provider_failures=provider_failures,
            paper_ids=[item.paper.id for item in final_items],
            total_candidates=len(clusters),
            expires_at=utc_now() + timedelta(seconds=self._settings.literature_cache_ttl_seconds),
        )
        await self._lit_repo.save_search(search_doc)

        return LiteratureSearchResponse(
            search_id=search_doc.id,
            query=req.query,
            domain=domain,
            cache_hit=False,
            partial_failure=bool(provider_failures),
            providers_queried=providers_queried,
            providers_succeeded=providers_succeeded,
            provider_failures=provider_failures,
            total_results=len(final_items),
            items=final_items,
        )
