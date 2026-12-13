import asyncio
import logging

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import (
    CurrentUserDep,
    FulltextRetrievalDep,
    LiteratureRegistryDep,
    LiteratureRepoDep,
    LiteratureSearchDep,
    PaperRepoDep,
)
from app.literature.models.records import (
    LiteratureIngestionJobDocument,
    PaperAccessRightsDocument,
)
from app.literature.providers.base import ProviderError, ProviderNotFoundError
from app.literature.schemas.literature import (
    CitationStat,
    LiteratureSearchHistoryItem,
    LiteratureSearchRequest,
    LiteratureSearchResponse,
    NormalizedProviderPaper,
    PaperAccessResponse,
    PaperDetailBundle,
    ProviderStatusItem,
    RetrieveFulltextRequest,
    RetrieveJobCreatedResponse,
)
from app.literature.services.access_resolver import AccessResolver
from app.literature.services.deduplication import deduplicate_provider_records
from app.models.paper import normalize_doi

_LOGGER = logging.getLogger(__name__)

# Keep references to active background asyncio tasks so GC never collects them early.
_ACTIVE_RETRIEVAL_TASKS: set[asyncio.Task[object]] = set()

router = APIRouter(prefix="/literature", tags=["literature"])


@router.post("/search", response_model=LiteratureSearchResponse)
async def unified_literature_search(
    payload: LiteratureSearchRequest,
    current_user: CurrentUserDep,
    search_service: LiteratureSearchDep,
) -> LiteratureSearchResponse:
    """Execute concurrent, domain-aware search across enabled literature providers."""
    return await search_service.search(payload, owner_user_id=current_user.id)


@router.get("/providers", response_model=list[ProviderStatusItem])
async def list_literature_providers(
    _current_user: CurrentUserDep,
    registry: LiteratureRegistryDep,
) -> list[ProviderStatusItem]:
    """Inspect enabled status, capabilities, and health across all 7 literature providers."""
    return registry.list_statuses()


@router.get("/history", response_model=list[LiteratureSearchHistoryItem])
async def get_literature_search_history(
    current_user: CurrentUserDep,
    lit_repo: LiteratureRepoDep,
    limit: int = Query(default=20, ge=1, le=50),
) -> list[LiteratureSearchHistoryItem]:
    """Return authenticated user's recent unified literature searches."""
    docs = await lit_repo.list_search_history(owner_user_id=current_user.id, limit=limit)
    return [
        LiteratureSearchHistoryItem(
            _id=doc.id,
            query=doc.query,
            domain=doc.domain,
            providers_succeeded=doc.providers_succeeded,
            provider_failures=doc.provider_failures,
            result_count=len(doc.paper_ids),
            created_at=doc.created_at,
        )
        for doc in docs
    ]


@router.get("/resolve", response_model=PaperDetailBundle)
async def resolve_literature_identifier(
    _current_user: CurrentUserDep,
    registry: LiteratureRegistryDep,
    paper_repo: PaperRepoDep,
    lit_repo: LiteratureRepoDep,
    doi: str | None = Query(default=None, min_length=3, max_length=250),
    identifier: str | None = Query(default=None, min_length=2, max_length=250),
) -> PaperDetailBundle:
    """Resolve DOI / PMID / PMCID / OpenAlex / S2 identifier across enabled providers."""
    target = (doi or identifier or "").strip()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Provide `doi` or `identifier` query parameter",
        )

    norm_doi = normalize_doi(target) if "10." in target else None
    records: list[NormalizedProviderPaper] = []

    async def _try_fetch(pid: str, lookup: str) -> None:
        provider = registry.get(pid)
        if provider is None:
            return
        try:
            rec = await provider.fetch_by_identifier(lookup)
            records.append(rec)
        except (ProviderNotFoundError, ProviderError):
            return

    if norm_doi and "/" in norm_doi:
        await asyncio.gather(
            _try_fetch("openalex", norm_doi),
            _try_fetch("crossref", norm_doi),
            _try_fetch("europe_pmc", norm_doi),
            _try_fetch("unpaywall", norm_doi),
            _try_fetch("semantic_scholar", norm_doi),
        )
    elif target.upper().startswith("PMC"):
        await asyncio.gather(
            _try_fetch("europe_pmc", target),
            _try_fetch("pmc", target),
        )
    elif target.isdigit():
        await asyncio.gather(
            _try_fetch("pubmed", target),
            _try_fetch("europe_pmc", target),
            _try_fetch("semantic_scholar", target),
        )
    elif target.upper().startswith("W") or "openalex.org/" in target.lower():
        await _try_fetch("openalex", target)
    else:
        await _try_fetch("semantic_scholar", target)

    if not records:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Could not resolve scholarly identifier: {target}",
        )

    cluster = deduplicate_provider_records(records)[0]
    paper = await paper_repo.upsert_paper(cluster.to_paper_document())
    sources = cluster.build_source_documents(paper.id)
    await lit_repo.upsert_paper_sources(sources)

    rights = AccessResolver().resolve(
        paper=paper, locations=cluster.all_oa_locations(), source_records=cluster.records
    )
    persisted_rights = await lit_repo.upsert_access_rights(rights)

    return PaperDetailBundle(
        paper=paper,
        sources=sources,
        access_rights=persisted_rights,
        citations_by_provider=cluster.build_citations_by_provider(),
    )


@router.get("/papers/{paper_id}", response_model=PaperDetailBundle)
async def get_literature_paper(
    paper_id: str,
    _current_user: CurrentUserDep,
    paper_repo: PaperRepoDep,
    lit_repo: LiteratureRepoDep,
) -> PaperDetailBundle:
    """Return canonical paper metadata alongside multi-provider provenance & access rights."""
    paper = await paper_repo.get_by_id(paper_id)
    if paper is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )
    sources = await lit_repo.list_paper_sources(paper_id)
    rights = await lit_repo.get_access_rights(paper_id)
    chunk_count = await lit_repo.count_chunks_for_paper(paper_id)
    citations = [
        CitationStat(
            provider=s.provider,
            citation_count=s.citation_count,
            reference_count=s.reference_count,
        )
        for s in sources
        if s.citation_count is not None or s.reference_count is not None
    ]
    return PaperDetailBundle(
        paper=paper,
        sources=sources,
        access_rights=rights,
        citations_by_provider=citations,
        fulltext_chunks_count=chunk_count,
    )


@router.get("/papers/{paper_id}/access", response_model=PaperAccessResponse)
async def get_paper_access_rights(
    paper_id: str,
    _current_user: CurrentUserDep,
    paper_repo: PaperRepoDep,
    lit_repo: LiteratureRepoDep,
) -> PaperAccessResponse:
    """Inspect OA availability, license terms, and tri-state TDM/AI permissions."""
    paper = await paper_repo.get_by_id(paper_id)
    if paper is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )
    rights = await lit_repo.get_access_rights(paper_id)
    if rights is None:
        rights = AccessResolver().resolve(paper=paper, locations=[])
        rights = await lit_repo.upsert_access_rights(rights)

    return PaperAccessResponse(
        paper_id=paper.id,
        doi=paper.identifiers.doi,
        pmcid=paper.identifiers.pmcid,
        access_rights=rights,
    )


@router.post(
    "/papers/{paper_id}/retrieve",
    response_model=RetrieveJobCreatedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def enqueue_fulltext_retrieval(
    paper_id: str,
    payload: RetrieveFulltextRequest,
    current_user: CurrentUserDep,
    paper_repo: PaperRepoDep,
    lit_repo: LiteratureRepoDep,
    retrieval_service: FulltextRetrievalDep,
) -> RetrieveJobCreatedResponse:
    """Idempotently queue rights-verified full-text retrieval & optional RAG ingestion."""
    paper = await paper_repo.get_by_id(paper_id)
    if paper is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found",
        )

    rights = await lit_repo.get_access_rights(paper_id) or PaperAccessRightsDocument(
        paper_id=paper_id
    )
    if rights.tdm_permitted != "allowed" or rights.storage_permitted != "allowed":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Full-text retrieval not permitted ({rights.access_status}): "
                f"{rights.usage_terms or 'No verified open license'}"
            ),
        )

    idempotency_key = f"{current_user.id}:{paper_id}:{int(payload.run_rag_extraction)}"
    job_doc = LiteratureIngestionJobDocument(
        idempotency_key=idempotency_key,
        owner_user_id=current_user.id,
        paper_id=paper_id,
        source_provider=payload.preferred_provider or rights.retrieval_method,
    )
    job, created = await lit_repo.create_or_get_job(job_doc)

    if created or job.status == "failed":
        task = asyncio.create_task(
            retrieval_service.execute_job(
                job=job,
                paper=paper,
                access_rights=rights,
                run_rag_extraction=payload.run_rag_extraction,
            )
        )
        _ACTIVE_RETRIEVAL_TASKS.add(task)
        task.add_done_callback(_ACTIVE_RETRIEVAL_TASKS.discard)

    return RetrieveJobCreatedResponse(job=job)


@router.get("/jobs/{job_id}", response_model=LiteratureIngestionJobDocument)
async def get_literature_ingestion_job(
    job_id: str,
    current_user: CurrentUserDep,
    lit_repo: LiteratureRepoDep,
) -> LiteratureIngestionJobDocument:
    """Poll status of an asynchronous full-text retrieval / RAG ingestion job."""
    job = await lit_repo.get_job(job_id)
    if job is None or job.owner_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ingestion job not found",
        )
    return job
