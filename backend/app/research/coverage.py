import re

from app.research.chunk_retriever import RetrievedPassage
from app.research.query_understanding import StructuredQueryUnderstanding
from app.research.state import EvidenceCoverageReport, ExecutionProfile, ResearchPlan

_NUMERIC_UNIT_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*(?:%|x|ms|s|tok/s|tokens/s|gb|mb|mm\s*hg|mmhg|bp|flops)\b",
    re.IGNORECASE,
)
_CONTRAST_RE = re.compile(
    r"\b(?:however|conversely|whereas|trade-?off|degrad(?:e|es|ed)|overhead|"
    r"no significant|mixed|worse|slower|limitation)\b",
    re.IGNORECASE,
)


def _normalize_query(q: str) -> str:
    return " ".join(sorted(re.findall(r"[a-z0-9]+", q.lower())))


class EvidenceCoverageEvaluator:
    """Deterministic evaluator checking concept coverage, directness, diversity, and gaps."""

    def evaluate(
        self,
        *,
        question: str,
        understanding: StructuredQueryUnderstanding,
        plan: ResearchPlan,
        passages: list[RetrievedPassage],
        profile: ExecutionProfile = "quick",
    ) -> EvidenceCoverageReport:
        if not passages:
            missing = [d.name for d in plan.dimensions] or ["Primary scientific evidence"]
            return EvidenceCoverageReport(
                missing_dimensions=missing,
                gaps=["No relevant scientific passages retrieved yet."],
                sufficient=False,
                rationale="Zero retrieved passages.",
            )

        corpus_texts = [p.text.lower() for p in passages]
        combined = "\n".join(corpus_texts)
        unique_papers = {p.paper_id for p in passages}
        fulltext_count = sum(1 for p in passages if p.evidence_type == "full_text")
        abstract_count = sum(1 for p in passages if p.evidence_type == "abstract")
        quant_count = sum(1 for t in corpus_texts if _NUMERIC_UNIT_RE.search(t))
        contrast_count = sum(1 for t in corpus_texts if _CONTRAST_RE.search(t))

        covered_concepts = [c for c in understanding.concepts if c.lower() in combined]

        missing_dims: list[str] = []
        for dim in plan.dimensions:
            dim_tokens = [
                tok
                for tok in re.findall(r"[a-z0-9]+", dim.name.lower())
                if len(tok) >= 3 and tok not in {"and", "the", "for", "with", "impact"}
            ]
            matched = any(tok in combined for tok in dim_tokens) if dim_tokens else True
            dim.covered = matched
            if not matched and dim.required:
                missing_dims.append(dim.name)

        core_terms = [
            t.lower()
            for t in (
                [understanding.technique_or_intervention, *understanding.outcomes]
                or understanding.concepts[:3]
            )
            if t
        ]
        direct_hits = sum(
            1 for t in corpus_texts if any(term in t for term in core_terms)
        )
        directness = round(direct_hits / len(passages), 3) if core_terms else 0.5

        gaps: list[str] = []
        if missing_dims:
            gaps.append(f"Missing required dimensions: {', '.join(missing_dims)}")
        if len(unique_papers) < 2 and profile == "deep":
            gaps.append("Low source diversity (fewer than 2 distinct papers).")
        if understanding.intent == "quantitative_research" and quant_count == 0:
            gaps.append("No quantitative measurements with units found in retrieved passages.")
        if fulltext_count == 0 and abstract_count > 0:
            gaps.append("Abstract-only evidence: no full-text sections retrieved.")

        min_papers = 2 if (profile == "deep" and plan.requires_multi_iteration) else 1
        sufficient = (
            len(passages) >= 2
            and len(unique_papers) >= min_papers
            and not missing_dims
            and (directness >= 0.25 or len(covered_concepts) >= 2)
        )
        if not passages or (len(unique_papers) == 1 and profile == "deep" and missing_dims):
            sufficient = False

        rationale = (
            f"{len(passages)} passage(s) across {len(unique_papers)} paper(s); "
            f"directness={directness:.2f}; quant={quant_count}; "
            f"full_text={fulltext_count}, abstract={abstract_count}."
        )
        return EvidenceCoverageReport(
            covered_concepts=covered_concepts,
            missing_dimensions=missing_dims,
            directness_score=directness,
            source_diversity=len(unique_papers),
            quantitative_evidence_count=quant_count,
            fulltext_passage_count=fulltext_count,
            abstract_only_passage_count=abstract_count,
            contradictory_signal_count=contrast_count,
            sufficient=sufficient,
            gaps=gaps,
            rationale=rationale,
        )

    def generate_refinement_queries(
        self,
        *,
        question: str,
        understanding: StructuredQueryUnderstanding,
        coverage: EvidenceCoverageReport,
        executed_queries: list[str],
        max_queries: int = 2,
    ) -> list[str]:
        """Generate non-duplicate follow-up queries targeting missing dimensions or quant data."""
        seen_norm = {_normalize_query(q) for q in executed_queries}
        candidates: list[str] = []
        anchor = understanding.technique_or_intervention or " ".join(understanding.concepts[:3])

        for dim in coverage.missing_dimensions[:2]:
            clean_dim = re.sub(r"\([^)]*\)", "", dim).strip()
            candidates.append(f"{anchor} {clean_dim}".strip())

        if (
            understanding.intent in {"quantitative_research", "comparative_research"}
            and coverage.quantitative_evidence_count == 0
        ):
            candidates.append(f"{anchor} benchmark evaluation latency throughput results".strip())

        if coverage.source_diversity < 2 and question.strip():
            candidates.append(f"{anchor} experimental evaluation empirical study".strip())

        selected: list[str] = []
        for cand in candidates:
            norm = _normalize_query(cand)
            if norm and norm not in seen_norm:
                seen_norm.add(norm)
                selected.append(cand)
            if len(selected) >= max_queries:
                break
        return selected
