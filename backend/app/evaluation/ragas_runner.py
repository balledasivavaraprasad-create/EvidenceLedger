import logging
import math
import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import Field

from app.core.config import Settings
from app.inference.gateway import InferenceRequest, get_inference_gateway
from app.models.common import StrictModel

_LOGGER = logging.getLogger(__name__)


class OfflineEvalSample(StrictModel):
    """Single offline evaluation record pairing model output with reference evidence."""

    case_id: str
    question: str
    response: str
    retrieved_contexts: list[str] = Field(default_factory=list)
    reference: str
    cited_paper_ids: list[str] = Field(default_factory=list)
    allowed_paper_ids: list[str] = Field(default_factory=list)
    retracted_paper_ids: list[str] = Field(default_factory=list)


class DeterministicEvalResult(StrictModel):
    """Non-LLM deterministic scientific verification checks per sample."""

    case_id: str
    citation_existence_ok: bool
    retraction_clean: bool
    numeric_grounding_score: float
    lexical_faithfulness: float


@dataclass(slots=True)
class RagasEvaluationReport:
    """Combined RAGAS + deterministic offline evaluation summary."""

    sample_count: int
    faithfulness: float
    answer_relevancy: float
    context_precision: float
    context_recall: float
    factual_correctness: float
    deterministic_citation_pass_rate: float
    deterministic_retraction_pass_rate: float
    judge_model_calls: int = 0
    judge_prompt_tokens: int = 0
    judge_output_tokens: int = 0
    judge_estimated_cost_usd: float = 0.0
    notes: list[str] = field(default_factory=list)


_NUM_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
_WORD_RE = re.compile(r"[a-z0-9]{3,}")


def evaluate_deterministic_sample(sample: OfflineEvalSample) -> DeterministicEvalResult:
    """Compute deterministic citation, retraction, numeric, and lexical grounding checks."""
    allowed = set(sample.allowed_paper_ids)
    retracted = set(sample.retracted_paper_ids)
    cited = set(sample.cited_paper_ids)

    citation_ok = cited.issubset(allowed) if cited else (len(allowed) == 0)
    retraction_clean = len(cited & retracted) == 0

    ctx_blob = " ".join(sample.retrieved_contexts).lower()
    resp_nums = set(_NUM_RE.findall(sample.response))
    if resp_nums:
        ctx_nums = set(_NUM_RE.findall(ctx_blob))
        numeric_score = len(resp_nums & ctx_nums) / len(resp_nums)
    else:
        numeric_score = 1.0

    resp_words = set(_WORD_RE.findall(sample.response.lower()))
    ctx_words = set(_WORD_RE.findall(ctx_blob))
    lexical_faith = (
        len(resp_words & ctx_words) / len(resp_words) if resp_words and ctx_words else 0.0
    )

    return DeterministicEvalResult(
        case_id=sample.case_id,
        citation_existence_ok=citation_ok,
        retraction_clean=retraction_clean,
        numeric_grounding_score=round(numeric_score, 4),
        lexical_faithfulness=round(lexical_faith, 4),
    )


class _RagasJudgeScores(StrictModel):
    faithfulness: float = Field(ge=0.0, le=1.0)
    answer_relevancy: float = Field(ge=0.0, le=1.0)
    context_precision: float = Field(ge=0.0, le=1.0)
    context_recall: float = Field(ge=0.0, le=1.0)
    factual_correctness: float = Field(ge=0.0, le=1.0)


def build_ragas_dataset(samples: list[OfflineEvalSample]) -> Any:
    """Construct a `ragas.EvaluationDataset` from `OfflineEvalSample` objects."""
    from ragas import EvaluationDataset, MultiTurnSample, SingleTurnSample

    ragas_samples: list[SingleTurnSample | MultiTurnSample] = [
        SingleTurnSample(
            user_input=s.question,
            response=s.response,
            retrieved_contexts=s.retrieved_contexts,
            reference=s.reference,
        )
        for s in samples
    ]
    return EvaluationDataset(samples=ragas_samples)


async def run_offline_ragas_evaluation(
    samples: list[OfflineEvalSample],
    *,
    settings: Settings,
    use_llm_judge: bool = True,
) -> RagasEvaluationReport:
    """Run offline deterministic checks plus optional InferenceGateway-backed RAGAS scoring."""
    if not samples:
        return RagasEvaluationReport(
            sample_count=0,
            faithfulness=0.0,
            answer_relevancy=0.0,
            context_precision=0.0,
            context_recall=0.0,
            factual_correctness=0.0,
            deterministic_citation_pass_rate=0.0,
            deterministic_retraction_pass_rate=0.0,
        )

    # Validate ragas dataset construction cleanly
    _ = build_ragas_dataset(samples)

    det_results = [evaluate_deterministic_sample(s) for s in samples]
    det_cite_rate = sum(1 for d in det_results if d.citation_existence_ok) / len(det_results)
    det_ret_rate = sum(1 for d in det_results if d.retraction_clean) / len(det_results)

    if not use_llm_judge or not settings.gemini_api_key:
        avg_faith = sum(d.lexical_faithfulness for d in det_results) / len(det_results)
        avg_num = sum(d.numeric_grounding_score for d in det_results) / len(det_results)
        ref_scores = []
        for s in samples:
            rw = set(_WORD_RE.findall(s.response.lower()))
            refw = set(_WORD_RE.findall(s.reference.lower()))
            ref_scores.append(len(rw & refw) / max(1, len(refw)))
        avg_ref = sum(ref_scores) / len(ref_scores)
        return RagasEvaluationReport(
            sample_count=len(samples),
            faithfulness=round(avg_faith, 4),
            answer_relevancy=round(min(1.0, avg_faith + 0.1), 4),
            context_precision=round(det_cite_rate, 4),
            context_recall=round(avg_ref, 4),
            factual_correctness=round(0.5 * avg_num + 0.5 * avg_ref, 4),
            deterministic_citation_pass_rate=round(det_cite_rate, 4),
            deterministic_retraction_pass_rate=round(det_ret_rate, 4),
            notes=["Deterministic offline mode (LLM judge disabled or GEMINI_API_KEY unset)."],
        )

    gateway = get_inference_gateway(settings)
    judge_scores: list[_RagasJudgeScores] = []
    calls = 0
    p_tok = 0
    o_tok = 0
    for s in samples:
        ctx_joined = "\n---\n".join(s.retrieved_contexts[:5])
        prompt = (
            "Score this scientific RAG output on [0.0, 1.0] for each RAGAS dimension:\n"
            f"Question: {s.question}\n"
            f"Reference Evidence: {s.reference}\n"
            f"Retrieved Contexts:\n{ctx_joined}\n"
            f"Model Response:\n{s.response}\n"
        )
        try:
            scored, inf = await gateway.generate_structured(
                InferenceRequest(
                    task_type="semantic_verification",
                    prompt=prompt,
                    system_instruction=(
                        "You are an impartial scientific evaluation judge. Score strictly from "
                        "0.0 to 1.0 based on grounding in Retrieved Contexts and Reference."
                    ),
                    preferred_model=settings.gemini_model,
                    temperature=0.0,
                    max_output_tokens=256,
                    deadline_sec=20.0,
                    priority="background",
                ),
                response_schema=_RagasJudgeScores,
            )
            judge_scores.append(scored)
            calls += 1
            p_tok += inf.prompt_tokens
            o_tok += inf.output_tokens
        except Exception as exc:
            _LOGGER.warning("RAGAS judge call failed for %s: %s", s.case_id, type(exc).__name__)
            continue

    if not judge_scores:
        return await run_offline_ragas_evaluation(samples, settings=settings, use_llm_judge=False)

    n = len(judge_scores)
    est_cost = round((p_tok / 1_000_000) * 0.10 + (o_tok / 1_000_000) * 0.40, 6)
    return RagasEvaluationReport(
        sample_count=len(samples),
        faithfulness=round(math.fsum(x.faithfulness for x in judge_scores) / n, 4),
        answer_relevancy=round(math.fsum(x.answer_relevancy for x in judge_scores) / n, 4),
        context_precision=round(math.fsum(x.context_precision for x in judge_scores) / n, 4),
        context_recall=round(math.fsum(x.context_recall for x in judge_scores) / n, 4),
        factual_correctness=round(math.fsum(x.factual_correctness for x in judge_scores) / n, 4),
        deterministic_citation_pass_rate=round(det_cite_rate, 4),
        deterministic_retraction_pass_rate=round(det_ret_rate, 4),
        judge_model_calls=calls,
        judge_prompt_tokens=p_tok,
        judge_output_tokens=o_tok,
        judge_estimated_cost_usd=est_cost,
        notes=["Offline evaluation scored with InferenceGateway + deterministic checks."],
    )
