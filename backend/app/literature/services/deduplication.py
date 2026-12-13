import re
from dataclasses import dataclass, field

from app.literature.models.records import OALocationRecord, PaperSourceDocument
from app.literature.schemas.literature import CitationStat, NormalizedProviderPaper
from app.models.common import utc_now
from app.models.paper import (
    OpenAccessInfo,
    PaperDocument,
    PaperIdentifiers,
    RetractionStatus,
    normalize_arxiv_id,
    normalize_doi,
)

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def normalize_title_for_match(title: str) -> str:
    """Normalize title into lowercase alphanumeric tokens for secondary dedup checks."""
    return _NON_ALNUM_RE.sub(" ", title.lower()).strip()


def derive_canonical_key(identifiers: PaperIdentifiers, title: str, year: int | None) -> str:
    """Compute deterministic canonical key matching existing `papers` collection conventions."""
    if identifiers.doi:
        return f"doi:{identifiers.doi}"
    if identifiers.pmcid:
        return f"pmcid:{identifiers.pmcid.upper()}"
    if identifiers.pmid:
        return f"pmid:{identifiers.pmid}"
    if identifiers.arxiv_id:
        return f"arxiv:{identifiers.arxiv_id.lower()}"
    if identifiers.openalex_id:
        return f"openalex:{identifiers.openalex_id.upper()}"
    if identifiers.semantic_scholar_id:
        return f"s2:{identifiers.semantic_scholar_id}"
    norm_title = normalize_title_for_match(title)[:80].replace(" ", "-")
    return f"title:{norm_title}:{year or 'unknown'}"


def _first_author_surname(paper: NormalizedProviderPaper) -> str | None:
    if not paper.authors:
        return None
    parts = paper.authors[0].name.strip().lower().split()
    return parts[-1] if parts else None


def find_matching_cluster(
    candidate: NormalizedProviderPaper,
    clusters: list["MergedPaperCluster"],
) -> "MergedPaperCluster | None":
    """Deterministic resolution: DOI -> PMCID -> PMID -> arXiv -> OpenAlex/S2 -> title+year."""
    cid = candidate.identifiers
    c_doi = normalize_doi(cid.doi)
    c_pmcid = cid.pmcid.upper() if cid.pmcid else None
    c_pmid = cid.pmid
    c_arxiv = normalize_arxiv_id(cid.arxiv_id)

    for cluster in clusters:
        eid = cluster.identifiers
        if c_doi and eid.doi and c_doi == eid.doi:
            return cluster
        if c_pmcid and eid.pmcid and c_pmcid == eid.pmcid:
            return cluster
        if c_pmid and eid.pmid and c_pmid == eid.pmid:
            return cluster
        if c_arxiv and eid.arxiv_id and c_arxiv.lower() == eid.arxiv_id.lower():
            return cluster
        if cid.openalex_id and eid.openalex_id and cid.openalex_id == eid.openalex_id:
            return cluster
        if (
            cid.semantic_scholar_id
            and eid.semantic_scholar_id
            and cid.semantic_scholar_id == eid.semantic_scholar_id
        ):
            return cluster

    # Secondary matching ONLY when neither side has conflicting DOIs
    c_title = normalize_title_for_match(candidate.title)
    c_surname = _first_author_surname(candidate)
    if not c_title or len(c_title) < 16 or not candidate.publication_year or not c_surname:
        return None

    for cluster in clusters:
        if c_doi and cluster.identifiers.doi and c_doi != cluster.identifiers.doi:
            continue
        if (
            cluster.publication_year == candidate.publication_year
            and cluster.normalized_title == c_title
            and cluster.first_author_surname == c_surname
        ):
            return cluster

    return None


@dataclass
class MergedPaperCluster:
    """Merged canonical metadata alongside per-provider provenance records."""

    identifiers: PaperIdentifiers
    title: str
    normalized_title: str
    publication_year: int | None
    first_author_surname: str | None
    records: list[NormalizedProviderPaper] = field(default_factory=list)

    def add_record(self, rec: NormalizedProviderPaper) -> None:
        self.records.append(rec)
        rid = rec.identifiers
        self.identifiers = PaperIdentifiers(
            doi=self.identifiers.doi or rid.doi,
            pmcid=self.identifiers.pmcid or (rid.pmcid.upper() if rid.pmcid else None),
            pmid=self.identifiers.pmid or rid.pmid,
            arxiv_id=self.identifiers.arxiv_id or rid.arxiv_id,
            openalex_id=self.identifiers.openalex_id or rid.openalex_id,
            semantic_scholar_id=self.identifiers.semantic_scholar_id or rid.semantic_scholar_id,
        )
        if not self.publication_year and rec.publication_year:
            self.publication_year = rec.publication_year
        if not self.first_author_surname:
            self.first_author_surname = _first_author_surname(rec)
        if len(rec.title) > len(self.title) and self.title == (self.identifiers.doi or self.title):
            self.title = rec.title

    def to_paper_document(self) -> PaperDocument:
        primary = self.records[0]
        abstract = next((r.abstract for r in self.records if r.abstract), None)
        authors = next((r.authors for r in self.records if r.authors), [])
        pub_date = next((r.publication_date for r in self.records if r.publication_date), None)
        journal = next((r.journal for r in self.records if r.journal), None)
        publisher = next((r.publisher for r in self.records if r.publisher), None)
        study_type = next((r.study_type for r in self.records if r.study_type), None)
        pub_type = next(
            (r.publication_type for r in self.records if r.publication_type != "other"),
            primary.publication_type,
        )
        canonical_url = next((r.canonical_url for r in self.records if r.canonical_url), None)

        mesh_terms: list[str] = []
        keywords: list[str] = []
        source_urls: list[str] = []
        providers: list[str] = []
        retracted = False
        retraction_source: str | None = None
        is_oa = False
        oa_url: str | None = None
        oa_license: str | None = None

        for rec in self.records:
            if rec.provider not in providers:
                providers.append(rec.provider)
            for m in rec.mesh_terms:
                if m not in mesh_terms:
                    mesh_terms.append(m)
            for k in rec.keywords:
                if k not in keywords:
                    keywords.append(k)
            for u in rec.source_urls:
                if u not in source_urls:
                    source_urls.append(u)
            if rec.retraction.is_retracted:
                retracted = True
                retraction_source = rec.retraction.notice_source or retraction_source
            if rec.oa_status.is_oa:
                is_oa = True
            if not oa_url and rec.oa_status.oa_url:
                oa_url = rec.oa_status.oa_url
            if not oa_license and rec.oa_status.license:
                oa_license = rec.oa_status.license

        canonical_key = derive_canonical_key(self.identifiers, self.title, self.publication_year)
        return PaperDocument(
            canonical_key=canonical_key,
            identifiers=self.identifiers,
            title=self.title,
            abstract=abstract,
            authors=authors,
            year=self.publication_year,
            publication_date=pub_date,
            venue=journal,
            publisher=publisher,
            publication_type=pub_type,
            study_type=study_type,
            mesh_terms=mesh_terms[:30],
            keywords=keywords[:25],
            sources=providers,
            canonical_url=canonical_url,
            source_urls=source_urls,
            retraction=RetractionStatus(
                is_retracted=retracted,
                notice_source=retraction_source,
                checked_at=utc_now(),
            ),
            oa_status=OpenAccessInfo(is_oa=is_oa, oa_url=oa_url, license=oa_license),
        )

    def all_oa_locations(self) -> list[OALocationRecord]:
        seen: set[str] = set()
        locations: list[OALocationRecord] = []
        for rec in self.records:
            for loc in rec.oa_locations:
                key = loc.xml_url or loc.pdf_url or loc.url
                if key not in seen:
                    seen.add(key)
                    locations.append(loc)
        return locations

    def build_source_documents(self, paper_id: str) -> list[PaperSourceDocument]:
        docs: list[PaperSourceDocument] = []
        for rec in self.records:
            docs.append(
                PaperSourceDocument(
                    paper_id=paper_id,
                    provider=rec.provider,
                    external_id=rec.external_id,
                    title=rec.title,
                    doi=rec.identifiers.doi,
                    pmid=rec.identifiers.pmid,
                    pmcid=rec.identifiers.pmcid,
                    openalex_id=rec.identifiers.openalex_id,
                    semantic_scholar_id=rec.identifiers.semantic_scholar_id,
                    citation_count=rec.citation_count,
                    reference_count=rec.reference_count,
                    is_oa_reported=rec.oa_status.is_oa,
                    license_reported=rec.oa_status.license,
                    provider_url=rec.canonical_url,
                    supplied_fields={
                        "has_abstract": bool(rec.abstract),
                        "author_count": len(rec.authors),
                        "publication_year": rec.publication_year,
                        "is_oa_subset": rec.is_oa_subset,
                    },
                )
            )
        return docs

    def build_citations_by_provider(self) -> list[CitationStat]:
        return [
            CitationStat(
                provider=rec.provider,
                citation_count=rec.citation_count,
                reference_count=rec.reference_count,
            )
            for rec in self.records
            if rec.citation_count is not None or rec.reference_count is not None
        ]


def deduplicate_provider_records(
    records: list[NormalizedProviderPaper],
) -> list[MergedPaperCluster]:
    """Deterministically group cross-provider records into canonical `MergedPaperCluster`s."""
    clusters: list[MergedPaperCluster] = []
    for rec in records:
        match = find_matching_cluster(rec, clusters)
        if match is not None:
            match.add_record(rec)
        else:
            clusters.append(
                MergedPaperCluster(
                    identifiers=rec.identifiers,
                    title=rec.title,
                    normalized_title=normalize_title_for_match(rec.title),
                    publication_year=rec.publication_year,
                    first_author_surname=_first_author_surname(rec),
                    records=[rec],
                )
            )
    return clusters
