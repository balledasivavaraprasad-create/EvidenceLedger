import re

from app.ingestion.providers.arxiv import ArxivClient
from app.ingestion.providers.base import PaperNotFoundError, ProviderMetadata
from app.ingestion.providers.crossref import CrossrefClient
from app.ingestion.providers.openalex import OpenAlexClient
from app.ingestion.providers.unpaywall import UnpaywallClient
from app.models.common import utc_now
from app.models.paper import (
    OpenAccessInfo,
    PaperDocument,
    PaperIdentifiers,
    RetractionStatus,
    normalize_arxiv_id,
    normalize_doi,
)
from app.repositories.papers import PaperRepository

_ARXIV_ID_RE = re.compile(r"^(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+/\d{7}(?:v\d+)?)$", re.IGNORECASE)
_OPENALEX_ID_RE = re.compile(r"^W\d{6,}$", re.IGNORECASE)


def classify_identifier(raw_identifier: str) -> tuple[str, str]:
    """Classify input into `('doi' | 'arxiv' | 'openalex', normalized_value)`."""
    cleaned = raw_identifier.strip()
    lower = cleaned.lower()

    if "arxiv.org/" in lower or lower.startswith("arxiv:"):
        arxiv_val = normalize_arxiv_id(cleaned)
        if arxiv_val:
            return ("arxiv", arxiv_val)

    if _ARXIV_ID_RE.match(cleaned):
        return ("arxiv", cleaned)

    oa_candidate = cleaned.split("/")[-1].upper()
    if "openalex.org/" in lower or _OPENALEX_ID_RE.match(oa_candidate):
        return ("openalex", oa_candidate)

    doi_val = normalize_doi(cleaned)
    if doi_val and doi_val.startswith("10.") and "/" in doi_val:
        return ("doi", doi_val)

    raise ValueError(f"Unrecognized scholarly identifier format: {raw_identifier}")


def _merge_metadata(snapshots: list[ProviderMetadata]) -> ProviderMetadata:
    """Merge multiple provider snapshots preserving highest-fidelity fields & retractions."""
    primary = snapshots[0]
    doi = primary.identifiers.doi
    arxiv_id = primary.identifiers.arxiv_id
    openalex_id = primary.identifiers.openalex_id
    pmid = primary.identifiers.pmid
    pmcid = primary.identifiers.pmcid
    abstract = primary.abstract
    authors = primary.authors
    year = primary.year
    venue = primary.venue
    pub_type = primary.publication_type
    source_urls = list(primary.source_urls)
    retracted = primary.retraction.is_retracted
    retraction_source = primary.retraction.notice_source
    oa_info = primary.oa_status

    for extra in snapshots[1:]:
        doi = doi or extra.identifiers.doi
        arxiv_id = arxiv_id or extra.identifiers.arxiv_id
        openalex_id = openalex_id or extra.identifiers.openalex_id
        pmid = pmid or extra.identifiers.pmid
        pmcid = pmcid or extra.identifiers.pmcid
        abstract = abstract or extra.abstract
        if not authors and extra.authors:
            authors = extra.authors
        year = year or extra.year
        venue = venue or extra.venue
        if pub_type == "other" and extra.publication_type != "other":
            pub_type = extra.publication_type
        for u in extra.source_urls:
            if u not in source_urls:
                source_urls.append(u)
        if extra.retraction.is_retracted:
            retracted = True
            retraction_source = extra.retraction.notice_source or retraction_source
        if not oa_info.oa_url and extra.oa_status.oa_url:
            oa_info = OpenAccessInfo(
                is_oa=oa_info.is_oa or extra.oa_status.is_oa,
                oa_url=extra.oa_status.oa_url,
                license=oa_info.license or extra.oa_status.license,
            )

    return ProviderMetadata(
        identifiers=PaperIdentifiers(
            doi=doi,
            arxiv_id=arxiv_id,
            pmid=pmid,
            pmcid=pmcid,
            openalex_id=openalex_id,
        ),
        title=primary.title,
        abstract=abstract,
        authors=authors,
        year=year,
        venue=venue,
        publication_type=pub_type,
        source_urls=source_urls,
        retraction=RetractionStatus(
            is_retracted=retracted,
            notice_source=retraction_source,
            checked_at=utc_now(),
        ),
        oa_status=oa_info,
    )


class PaperRegistryService:
    """Resolves scholarly identifiers across registries and persists canonical `papers`."""

    def __init__(
        self,
        *,
        repo: PaperRepository,
        crossref: CrossrefClient,
        openalex: OpenAlexClient,
        arxiv: ArxivClient,
        unpaywall: UnpaywallClient,
    ) -> None:
        self._repo = repo
        self._crossref = crossref
        self._openalex = openalex
        self._arxiv = arxiv
        self._unpaywall = unpaywall

    async def resolve_and_upsert(
        self, identifier: str, *, refresh: bool = False
    ) -> PaperDocument:
        """Resolve paper metadata + retraction status and upsert into `papers`."""
        kind, normalized = classify_identifier(identifier)

        if not refresh:
            existing = await self._repo.find_by_identifier(
                doi=normalized if kind == "doi" else None,
                arxiv_id=normalized if kind == "arxiv" else None,
                openalex_id=normalized if kind == "openalex" else None,
            )
            if existing is not None:
                return existing

        snapshots: list[ProviderMetadata] = []
        if kind == "arxiv":
            arxiv_meta = await self._arxiv.fetch_by_arxiv_id(normalized)
            snapshots.append(arxiv_meta)
            if arxiv_meta.identifiers.doi:
                await self._try_append_doi_enrichment(arxiv_meta.identifiers.doi, snapshots)
        elif kind == "openalex":
            oa_meta = await self._openalex.fetch_by_openalex_id(normalized)
            snapshots.append(oa_meta)
            if oa_meta.identifiers.doi:
                await self._try_append_doi_enrichment(oa_meta.identifiers.doi, snapshots)
        else:
            await self._try_append_doi_enrichment(normalized, snapshots)

        if not snapshots:
            raise PaperNotFoundError(f"Could not resolve identifier: {identifier}")

        merged = _merge_metadata(snapshots)
        canonical_key = self._build_canonical_key(merged.identifiers, kind, normalized)
        doc = PaperDocument(
            canonical_key=canonical_key,
            identifiers=merged.identifiers,
            title=merged.title,
            abstract=merged.abstract,
            authors=merged.authors,
            year=merged.year,
            venue=merged.venue,
            publication_type=merged.publication_type,
            source_urls=merged.source_urls,
            retraction=merged.retraction,
            oa_status=merged.oa_status,
        )
        return await self._repo.upsert_paper(doc)

    async def _try_append_doi_enrichment(
        self, doi: str, snapshots: list[ProviderMetadata]
    ) -> None:
        for fetcher in (self._crossref.fetch_by_doi, self._openalex.fetch_by_doi):
            try:
                snapshots.append(await fetcher(doi))
            except PaperNotFoundError:
                continue

        oa = await self._unpaywall.lookup_oa(doi)
        if oa is not None and snapshots:
            snapshots[0] = snapshots[0].model_copy(update={"oa_status": oa})

    @staticmethod
    def _build_canonical_key(ids: PaperIdentifiers, kind: str, fallback: str) -> str:
        if ids.doi:
            return f"doi:{ids.doi}"
        if ids.arxiv_id:
            return f"arxiv:{ids.arxiv_id}"
        if ids.openalex_id:
            return f"openalex:{ids.openalex_id}"
        return f"{kind}:{fallback}"
