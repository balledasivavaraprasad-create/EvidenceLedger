import logging
import re
from typing import Literal

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.models.common import StrictModel
from app.models.workspace import PicoBreakdown, PicoField
from app.research.state import ExecutionProfile, ResearchConstraints, ResearchIntent

_BIOMEDICAL_TERMS = {
    "aerobic",
    "blood pressure",
    "hypertension",
    "patient",
    "patients",
    "clinical",
    "trial",
    "randomized",
    "adults",
    "therapy",
    "drug",
    "disease",
    "mortality",
    "cancer",
    "diabetes",
    "cardiovascular",
    "exercise",
}

_AI_CS_TERMS = {
    "llm",
    "large language model",
    "speculative decoding",
    "kv-cache",
    "kv cache",
    "quantization",
    "fp8",
    "int4",
    "int8",
    "bf16",
    "tpot",
    "ttft",
    "inference",
    "latency",
    "throughput",
    "vllm",
    "pagedattention",
    "flashattention",
    "transformer",
    "autoregressive",
    "decoding",
    "serving",
}

_STOPWORDS = {
    "what",
    "are",
    "the",
    "effects",
    "effect",
    "of",
    "on",
    "in",
    "for",
    "with",
    "and",
    "or",
    "to",
    "does",
    "how",
    "do",
    "is",
    "can",
    "a",
    "an",
    "between",
    "when",
    "why",
}


class StructuredQueryUnderstanding(StrictModel):
    """Domain-adaptive query decomposition without forcing clinical PICO onto CS queries."""

    domain: Literal["biomedical", "ai_cs", "interdisciplinary"] = "interdisciplinary"
    intent: ResearchIntent = "evidence_discovery"
    constraints: ResearchConstraints = Field(default_factory=ResearchConstraints)
    concepts: list[str] = Field(default_factory=list)
    technique_or_intervention: str = ""
    target_system_or_population: str = ""
    comparator: str = ""
    outcomes: list[str] = Field(default_factory=list)
    search_queries: list[str] = Field(default_factory=list)
    pico: PicoBreakdown = Field(default_factory=PicoBreakdown)
    used_llm: bool = False


class _GeminiQuerySchema(BaseModel):
    domain: Literal["biomedical", "ai_cs", "interdisciplinary"]
    technique_or_intervention: str = ""
    target_system_or_population: str = ""
    comparator: str = ""
    outcomes: list[str] = Field(default_factory=list)
    search_queries: list[str] = Field(default_factory=list)


def _classify_intent(low: str, comparator: str) -> ResearchIntent:
    if re.search(r"\b10\.\d{4,9}/|arxiv[:\s]*\d{4}\.\d{4,5}|\bpmid[:\s]*\d+", low):
        return "exact_paper_lookup"
    if any(
        k in low for k in ("contradict", "conflict", "disagree", "mixed evidence", "inconsistent")
    ):
        return "contradictory_evidence"
    if any(k in low for k in ("research gap", "open problem", "unexplored", "missing evidence")):
        return "research_gap_discovery"
    if comparator or any(k in low for k in ("compare", "comparison", "versus", "vs.", "vs ")):
        return "comparative_research"
    if any(
        k in low
        for k in (
            "how much",
            "speedup",
            "latency",
            "throughput",
            "ttft",
            "tpot",
            "reduction",
            "mm hg",
            "accuracy",
            "benchmark",
        )
    ):
        return "quantitative_research"
    if any(k in low for k in ("methodology", "methodological", "protocol", "experimental setup")):
        return "methodology_analysis"
    if any(k in low for k in ("what is ", "explain ", "define ", "how does ", "mechanism of ")):
        if not any(t in low for t in ("affect", "impact", "effect of", "improve", "reduce")):
            return "concept_explanation"
    if any(k in low for k in ("overview", "survey", "state of the art", "review of ")):
        return "literature_overview"
    return "evidence_discovery"


def _extract_constraints(
    question: str,
    low: str,
    *,
    target: str,
    technique: str,
    comparator: str,
    outcomes: list[str],
    profile: ExecutionProfile = "quick",
) -> ResearchConstraints:
    year_from: int | None = None
    year_to: int | None = None
    m_range = re.search(r"\b(20\d{2}|19\d{2})\s*(?:-|to|through)\s*(20\d{2}|19\d{2})\b", low)
    if m_range:
        year_from = int(m_range.group(1))
        year_to = int(m_range.group(2))
    else:
        m_since = re.search(r"\b(?:since|after|from)\s+(20\d{2}|19\d{2})\b", low)
        if m_since:
            year_from = int(m_since.group(1))
        m_before = re.search(r"\b(?:before|until|prior to)\s+(20\d{2}|19\d{2})\b", low)
        if m_before:
            year_to = int(m_before.group(1))

    metrics_found: list[str] = []
    for metric in (
        "TTFT",
        "TPOT",
        "latency",
        "throughput",
        "tokens/s",
        "memory",
        "KV-cache",
        "acceptance rate",
        "blood pressure",
        "SBP",
        "DBP",
        "accuracy",
        "perplexity",
        "speedup",
    ):
        if metric.lower() in low:
            metrics_found.append(metric)

    study_design = ""
    for design in (
        "randomized controlled trial",
        "RCT",
        "meta-analysis",
        "systematic review",
        "ablation",
        "benchmark",
        "cohort",
    ):
        if design.lower() in low:
            study_design = design
            break

    return ResearchConstraints(
        publication_year_from=year_from,
        publication_year_to=year_to,
        population_or_setting=target,
        intervention_or_technology=technique,
        comparator=comparator,
        outcomes=outcomes,
        evaluation_metrics=metrics_found,
        study_design=study_design,
        requested_depth=profile,
    )


def _deterministic_understand(
    question: str, *, profile: ExecutionProfile = "quick"
) -> StructuredQueryUnderstanding:
    low = question.lower().strip()
    is_bio = any(t in low for t in _BIOMEDICAL_TERMS)
    is_ai = any(t in low for t in _AI_CS_TERMS)
    domain: Literal["biomedical", "ai_cs", "interdisciplinary"] = (
        "biomedical" if (is_bio and not is_ai) else ("ai_cs" if is_ai else "interdisciplinary")
    )

    # Extract technique/intervention & outcome using prepositional structure
    technique = ""
    outcome = ""
    target = ""
    comparator = ""

    m_eff = re.search(
        r"(?:effects?|impact|role|influence)\s+of\s+(.+?)\s+(?:on|for)\s+(.+?)(?:\s+in\s+(.+?))?[?.!]*$",
        question,
        re.IGNORECASE,
    )
    if m_eff:
        technique = m_eff.group(1).strip()
        outcome = m_eff.group(2).strip()
        target = (m_eff.group(3) or "").strip()

    vs_m = re.search(
        r"\b(?:vs\.?|versus|compared\s+to|compared\s+with)\s+([A-Za-z0-9 _.-]{2,40})",
        question,
        re.IGNORECASE,
    )
    if vs_m:
        comparator = vs_m.group(1).strip(" ?.")

    if not target and is_ai:
        if "llm" in low or "language model" in low:
            target = "Large language models"
    if not technique:
        for term in (
            "speculative decoding",
            "pagedattention",
            "flashattention",
            "kv-cache quantization",
            "kv cache",
            "fp8",
            "int4",
            "continuous batching",
            "aerobic exercise",
        ):
            if term in low:
                technique = term
                break

    tokens = [
        tok for tok in re.findall(r"[a-zA-Z0-9-]+", low) if len(tok) >= 3 and tok not in _STOPWORDS
    ]
    concepts = list(dict.fromkeys(tokens))[:10]
    outcomes = [outcome] if outcome else []
    if is_ai and "latency" in low and "throughput" not in low:
        outcomes.append("decoding throughput")

    clean_query = " ".join(concepts[:8]) or question.strip()
    search_queries = [clean_query]
    if domain == "ai_cs" and "speculative" in low:
        search_queries.append("speculative decoding large language model latency throughput")
    elif domain == "biomedical" and "hypertension" in low and "exercise" in low:
        search_queries.append(
            "aerobic exercise blood pressure adults hypertension randomized trial"
        )

    pico = PicoBreakdown(
        population=PicoField(
            value=target,
            source="ai_extracted" if target else "uncertain",
        ),
        intervention=PicoField(
            value=technique,
            source="ai_extracted" if technique else "uncertain",
        ),
        comparison=PicoField(
            value=comparator,
            source="ai_extracted" if comparator else "uncertain",
        ),
        outcome=PicoField(
            value=", ".join(outcomes) if outcomes else "",
            source="ai_extracted" if outcomes else "uncertain",
        ),
    )

    intent = _classify_intent(low, comparator)
    constraints = _extract_constraints(
        question,
        low,
        target=target,
        technique=technique,
        comparator=comparator,
        outcomes=outcomes,
        profile=profile,
    )

    return StructuredQueryUnderstanding(
        domain=domain,
        intent=intent,
        constraints=constraints,
        concepts=concepts,
        technique_or_intervention=technique,
        target_system_or_population=target,
        comparator=comparator,
        outcomes=outcomes,
        search_queries=list(dict.fromkeys(search_queries))[:2],
        pico=pico,
        used_llm=False,
    )


async def understand_research_question(
    question: str,
    *,
    settings: Settings,
    user_pico: PicoBreakdown | None = None,
    profile: ExecutionProfile = "quick",
) -> StructuredQueryUnderstanding:
    """Understand research question deterministically, refining with Gemini if configured."""
    base = _deterministic_understand(question, profile=profile)

    needs_llm = not base.technique_or_intervention or (
        not base.outcomes and base.intent not in {"exact_paper_lookup", "concept_explanation"}
    )
    if settings.gemini_api_key and needs_llm:
        try:
            client = genai.Client(api_key=settings.gemini_api_key)
            resp = await client.aio.models.generate_content(
                model=settings.gemini_model,
                contents=(
                    "Extract domain, intervention/technique, target system/population, "
                    "explicit comparator (empty string if not stated—never invent one), "
                    "outcomes, and 2 concise academic search queries for:\n"
                    f"{question}"
                ),
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=_GeminiQuerySchema,
                    temperature=0.0,
                ),
            )
            if resp.text:
                parsed = _GeminiQuerySchema.model_validate_json(resp.text)
                base.domain = parsed.domain
                base.technique_or_intervention = (
                    parsed.technique_or_intervention or base.technique_or_intervention
                )
                base.target_system_or_population = (
                    parsed.target_system_or_population or base.target_system_or_population
                )
                base.comparator = parsed.comparator or base.comparator
                if parsed.outcomes:
                    base.outcomes = parsed.outcomes
                if parsed.search_queries:
                    base.search_queries = list(
                        dict.fromkeys([*base.search_queries, *parsed.search_queries])
                    )[: settings.research_max_search_variants]
                base.pico = PicoBreakdown(
                    population=PicoField(
                        value=base.target_system_or_population,
                        source="ai_extracted" if base.target_system_or_population else "uncertain",
                    ),
                    intervention=PicoField(
                        value=base.technique_or_intervention,
                        source="ai_extracted" if base.technique_or_intervention else "uncertain",
                    ),
                    comparison=PicoField(
                        value=base.comparator,
                        source="ai_extracted" if base.comparator else "uncertain",
                    ),
                    outcome=PicoField(
                        value=", ".join(base.outcomes),
                        source="ai_extracted" if base.outcomes else "uncertain",
                    ),
                )
                base.used_llm = True
        except Exception as exc:
            logging.getLogger(__name__).warning(
                "Gemini query understanding fallback to deterministic: %s",
                type(exc).__name__,
            )

    if user_pico is not None:
        base.pico = user_pico
    return base
