import re
from typing import Literal

from pydantic import BaseModel, Field

from app.core.config import Settings
from app.inference.gateway import InferenceRequest, get_inference_gateway
from app.models.workspace import ResearchCitation
from app.research.chunk_retriever import RetrievedPassage
from app.research.state import ClaimVerificationOutcome

_NUMERIC_VALUE_RE = re.compile(r"(?<![A-Za-z0-9.])\d+(?:\.\d+)?(?=[%\sxX]|$|\b)")
_CONDITION_TOKEN_RE = re.compile(
    r"\b(?:FP8|FP16|BF16|INT4|INT8|H100|A100|L40S|TPU|Llama-?\d+(?:-\d+B)?|"
    r"Qwen-?\d+|Mistral-?\d+|RCT|meta-analysis)\b",
    re.IGNORECASE,
)
_UNIT_RE = re.compile(
    r"(?:ms/tok|tokens/s|tok/s|mm\s*hg|mmhg|\bms\b|\bgb\b|\bmb\b|(?<=\d)x\b|%)",
    re.IGNORECASE,
)
_NEGATION_RE = re.compile(
    r"\b(?:no\s+significant|did\s+not|does\s+not|do\s+not|cannot|never|"
    r"failed\s+to|no\s+improvement|no\s+reduction|without\s+improving)\b",
    re.IGNORECASE,
)
_UNIVERSAL_RE = re.compile(
    r"\b(?:always|universally|in\s+all\s+(?:cases|models|settings)|eliminates\s+all)\b",
    re.IGNORECASE,
)
_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "were",
    "was",
    "are",
    "using",
    "under",
    "into",
    "than",
}


def _extract_significant_numbers(text: str) -> list[str]:
    nums: list[str] = []
    for m in _NUMERIC_VALUE_RE.findall(text):
        # Ignore common publication years (1990-2035) and single-digit section/table refs
        if "." not in m and len(m) == 4 and 1990 <= int(m) <= 2035:
            continue
        if m in {"1", "2", "3"}:
            continue
        nums.append(m)
    return list(dict.fromkeys(nums))


def _check_passage_support(claim_text: str, passage: RetrievedPassage) -> tuple[bool, bool, bool]:
    """Return (numeric_match, condition_match, semantic_match) against a single passage."""
    p_low = passage.text.lower()
    nums = _extract_significant_numbers(claim_text)
    numeric_match = all(n in passage.text for n in nums) if nums else True

    # Unit consistency check (prevents e.g. 2.1 ms matching 2.1x)
    claim_units = {u.lower().replace(" ", "") for u in _UNIT_RE.findall(claim_text)}
    if claim_units:
        p_units = {u.lower().replace(" ", "") for u in _UNIT_RE.findall(passage.text)}
        if not claim_units.issubset(p_units):
            numeric_match = False

    conds = _CONDITION_TOKEN_RE.findall(claim_text)
    condition_match = all(c.lower() in p_low for c in conds) if conds else True

    # Negation & reversed-meaning consistency
    claim_neg = bool(_NEGATION_RE.search(claim_text))
    passage_neg = bool(_NEGATION_RE.search(passage.text))
    if claim_neg != passage_neg:
        return numeric_match, condition_match, False

    # Reject unsupported universal generalisations unless explicitly in source text
    if _UNIVERSAL_RE.search(claim_text) and not _UNIVERSAL_RE.search(passage.text):
        return numeric_match, condition_match, False

    claim_words = {
        w
        for w in re.findall(r"[a-z0-9-]+", claim_text.lower())
        if len(w) >= 4 and w not in _STOPWORDS
    }
    if not claim_words:
        lexical_match = True
    else:
        p_words = set(re.findall(r"[a-z0-9-]+", p_low))
        overlap = len(claim_words & p_words) / len(claim_words)
        lexical_match = overlap >= 0.20

    return numeric_match, condition_match, lexical_match


def verify_claims_and_repair(
    claims: list[tuple[str, str, list[str]]],
    passages: list[RetrievedPassage],
    *,
    max_repairs: int = 2,
) -> tuple[
    list[str],
    list[str],
    list[ResearchCitation],
    list[ClaimVerificationOutcome],
    int,
]:
    """Verify claims against cited passages, run bounded repair, and drop unsupported claims.

    `claims` is a list of `(claim_text, stance, cited_passage_ids)`.
    """
    passage_map = {p.passage_id: p for p in passages}
    supporting: list[str] = []
    contradictory: list[str] = []
    citations: list[ResearchCitation] = []
    outcomes: list[ClaimVerificationOutcome] = []
    seen_cite_keys: set[tuple[str, str]] = set()
    repairs_used = 0

    for idx, (claim_text, stance, cited_ids) in enumerate(claims):
        cited = [passage_map[pid] for pid in cited_ids if pid in passage_map]
        matched_passages: list[RetrievedPassage] = []
        numeric_ok = False
        cond_ok = False

        for p in cited:
            n_ok, c_ok, l_ok = _check_passage_support(claim_text, p)
            if n_ok and c_ok and l_ok:
                matched_passages.append(p)
                numeric_ok = True
                cond_ok = True

        status: Literal["supported", "repaired", "qualified", "removed"] = "supported"
        notes = ""

        # Bounded repair: search existing retrieved passages if cited passages lacked support
        if not matched_passages and repairs_used < max_repairs:
            for cand in passages:
                n_ok, c_ok, l_ok = _check_passage_support(claim_text, cand)
                if n_ok and c_ok and l_ok:
                    matched_passages = [cand]
                    numeric_ok = True
                    cond_ok = True
                    status = "repaired"
                    repairs_used += 1
                    notes = f"Re-anchored claim to supporting passage {cand.passage_id}."
                    break

        if not matched_passages:
            # Check if cited passage exists & is lexically related, else remove unsupported claim
            if cited:
                n_any = any(_check_passage_support(claim_text, p)[0] for p in cited)
                c_any = any(_check_passage_support(claim_text, p)[1] for p in cited)
                outcomes.append(
                    ClaimVerificationOutcome(
                        claim_index=idx,
                        claim_text=claim_text,
                        status="removed",
                        numeric_match=n_any,
                        condition_match=c_any,
                        cited_passage_ids=[p.passage_id for p in cited],
                        notes=(
                            "Removed: numerical values or experimental conditions not in "
                            "cited text."
                        ),
                    )
                )
            else:
                outcomes.append(
                    ClaimVerificationOutcome(
                        claim_index=idx,
                        claim_text=claim_text,
                        status="removed",
                        numeric_match=False,
                        condition_match=False,
                        cited_passage_ids=[],
                        notes="Removed: no valid retrieved passage_id cited.",
                    )
                )
            continue

        if stance.lower() == "contradictory":
            contradictory.append(claim_text)
        else:
            supporting.append(claim_text)

        outcomes.append(
            ClaimVerificationOutcome(
                claim_index=idx,
                claim_text=claim_text,
                status=status,
                numeric_match=numeric_ok,
                condition_match=cond_ok,
                cited_passage_ids=[p.passage_id for p in matched_passages],
                notes=notes,
            )
        )

        for p in matched_passages:
            key = (p.paper_id, p.passage_id)
            if key in seen_cite_keys:
                continue
            seen_cite_keys.add(key)
            citations.append(
                ResearchCitation(
                    paper_id=p.paper_id,
                    paper_title=p.paper_title,
                    doi=p.doi,
                    pmid=p.pmid,
                    pmcid=p.pmcid,
                    source_url=p.source_url,
                    chunk_id=p.chunk_id,
                    supporting_passage=p.text[:500],
                    location_label=p.section
                    or (f"Page {p.page_number}" if p.page_number else "Abstract"),
                    section=p.section,
                    page_number=p.page_number,
                    evidence_type=p.evidence_type,
                    verified=True,
                    verification_status="schema_checked",
                )
            )

    return supporting, contradictory, citations, outcomes, repairs_used


class _SemanticClaimVerdict(BaseModel):
    claim_index: int
    verdict: Literal["supported", "contradicted", "insufficient_evidence"]
    reason: str = ""


class _SemanticBatchResponse(BaseModel):
    verdicts: list[_SemanticClaimVerdict] = Field(default_factory=list)


async def apply_selective_semantic_verification(
    *,
    outcomes: list[ClaimVerificationOutcome],
    passages: list[RetrievedPassage],
    settings: Settings,
) -> tuple[list[ClaimVerificationOutcome], int]:
    """Run a single batched Gemini entailment check ONLY on ambiguous/contradictory claims.

    Never issues 1 LLM call per citation; skips gracefully if Gemini is unconfigured/unavailable.
    """
    if not settings.gemini_api_key:
        return outcomes, 0

    passage_map = {p.passage_id: p for p in passages}
    ambiguous = [
        o
        for o in outcomes
        if o.status in {"supported", "repaired"} and o.cited_passage_ids
    ][:6]
    if not ambiguous:
        return outcomes, 0

    lines: list[str] = []
    for o in ambiguous:
        p = passage_map.get(o.cited_passage_ids[0])
        if p is None:
            continue
        lines.append(
            f"[{o.claim_index}] CLAIM: {o.claim_text}\nPASSAGE: {p.text[:450]}"
        )
    if not lines:
        return outcomes, 0

    gateway = get_inference_gateway(settings)
    try:
        parsed, _ = await gateway.generate_structured(
            InferenceRequest(
                task_type="semantic_verification",
                prompt=(
                    "For each numbered CLAIM and PASSAGE pair, classify whether the PASSAGE "
                    "semantically entails the CLAIM (`supported`), directly opposes it "
                    "(`contradicted`), or lacks sufficient support (`insufficient_evidence`).\n\n"
                    + "\n\n".join(lines)
                ),
                temperature=0.0,
                max_output_tokens=512,
                deadline_sec=8.0,
                priority="interactive",
            ),
            response_schema=_SemanticBatchResponse,
        )
    except Exception:
        return outcomes, 0

    verdict_map = {v.claim_index: v for v in parsed.verdicts}
    removed_extra = 0
    for o in outcomes:
        v = verdict_map.get(o.claim_index)
        if v is None:
            continue
        if v.verdict == "insufficient_evidence" and o.status in {"supported", "repaired"}:
            o.status = "removed"
            o.notes = f"Semantic entailment check: insufficient evidence ({v.reason[:120]})"
            removed_extra += 1
        elif v.verdict == "contradicted":
            o.notes = f"Semantic entailment check: contradicted ({v.reason[:120]})"
    return outcomes, removed_extra
