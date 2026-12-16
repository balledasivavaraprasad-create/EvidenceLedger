import re
from typing import Literal

from pydantic import Field

from app.models.common import StrictModel
from app.research.chunk_retriever import RetrievedPassage

_DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")
_PMID_RE = re.compile(r"\bpmid[:\s]*\d{5,9}\b", re.IGNORECASE)
_PMCID_RE = re.compile(r"\bpmc\d{5,9}\b", re.IGNORECASE)
_ARXIV_RE = re.compile(r"\b(?:arxiv[:\s]*)?\d{4}\.\d{4,5}(?:v\d+)?\b", re.IGNORECASE)
_ACRONYM_RE = re.compile(r"\b(?:[A-Z0-9]{2,}[-\dA-Za-z]*|[A-Za-z]+-\d+[A-Za-z0-9]*)\b")
_QUOTED_RE = re.compile(r'"[^"]{3,}"')

RetrievalStrategy = Literal["identifier_lookup", "lexical", "dense", "hybrid"]


class RetrievalRouteDecision(StrictModel):
    """Deterministic routing & conditional reranking decision."""

    strategy: RetrievalStrategy
    reason: str
    use_dense: bool = True
    use_sparse: bool = True
    use_bm25: bool = True
    extracted_identifier: str | None = None
    complex_query: bool = False
    candidate_multiplier: float = Field(default=1.0, ge=0.5, le=2.0)


def extract_exact_identifier(query: str) -> str | None:
    """Detect DOI, PMID, PMCID, or arXiv ID inside a query string."""
    for pattern in (_DOI_RE, _PMCID_RE, _PMID_RE, _ARXIV_RE):
        match = pattern.search(query)
        if match:
            return match.group(0).strip()
    return None


def route_retrieval_strategy(
    query: str,
    *,
    profile: Literal["quick", "deep"] = "quick",
    pinecone_enabled: bool = True,
) -> RetrievalRouteDecision:
    """Deterministic sub-millisecond retrieval router avoiding extra LLM calls."""
    q = query.strip()
    identifier = extract_exact_identifier(q)
    tokens = q.split()

    if identifier and len(tokens) <= 8:
        return RetrievalRouteDecision(
            strategy="identifier_lookup",
            reason=f"Exact scientific identifier detected ({identifier})",
            use_dense=False,
            use_sparse=False,
            use_bm25=True,
            extracted_identifier=identifier,
            complex_query=False,
            candidate_multiplier=0.5,
        )

    if not pinecone_enabled:
        return RetrievalRouteDecision(
            strategy="lexical",
            reason="Pinecone disabled; routing to local BM25",
            use_dense=False,
            use_sparse=False,
            use_bm25=True,
            complex_query=len(tokens) >= 8,
        )

    acronyms = _ACRONYM_RE.findall(q)
    has_quotes = bool(_QUOTED_RE.search(q))
    is_comparative = any(
        w in q.lower()
        for w in ("versus", " vs ", "compare", "effect of", "contradict", "trade-off", "between")
    )

    if (
        (has_quotes or len(tokens) <= 4 or len(acronyms) >= 2)
        and not is_comparative
        and profile == "quick"
    ):
        return RetrievalRouteDecision(
            strategy="lexical",
            reason="Short/terminology-dense query routed to BM25 + Pinecone sparse",
            use_dense=False,
            use_sparse=True,
            use_bm25=True,
            complex_query=False,
            candidate_multiplier=0.75,
        )

    if profile == "quick" and not (is_comparative and len(tokens) >= 12):
        return RetrievalRouteDecision(
            strategy="dense",
            reason="Quick profile routed to Dense + BM25 (highest MRR=0.887 & 393ms warm p50)",
            use_dense=True,
            use_sparse=False,
            use_bm25=True,
            complex_query=is_comparative,
            candidate_multiplier=1.0,
        )

    return RetrievalRouteDecision(
        strategy="hybrid",
        reason="Multi-concept or deep scientific query routed to full dense+sparse+BM25 hybrid",
        use_dense=True,
        use_sparse=True,
        use_bm25=True,
        complex_query=True,
        candidate_multiplier=1.25 if profile == "deep" else 1.0,
    )


def should_rerank(
    *,
    route: RetrievalRouteDecision,
    fused_candidates: list[RetrievedPassage],
    profile: Literal["quick", "deep"] = "quick",
    enable_reranking: bool = True,
    elapsed_ms: float = 0.0,
    latency_budget_ms: float = 5000.0,
) -> tuple[bool, str]:
    """Conditional cross-encoder reranking policy balancing relevance vs latency."""
    if not enable_reranking:
        return False, "reranking_disabled"
    if route.strategy == "identifier_lookup":
        return False, "exact_identifier_lookup"
    if len(fused_candidates) < 4:
        return False, "small_candidate_pool"
    if elapsed_ms > latency_budget_ms * 0.65:
        return False, "latency_budget_exceeded"

    top_score = fused_candidates[0].score
    fourth_score = fused_candidates[3].score
    ambiguous = top_score > 0 and ((top_score - fourth_score) / top_score) <= 0.05

    if profile == "deep":
        return True, "deep_profile"
    if route.complex_query and ambiguous:
        return True, "complex_query_with_high_ambiguity"
    return False, "fast_rrf_ranking_sufficient"
