from app.research.query_understanding import StructuredQueryUnderstanding
from app.research.state import ExecutionProfile, ResearchDimension, ResearchPlan


def build_research_plan(
    understanding: StructuredQueryUnderstanding,
    *,
    profile: ExecutionProfile = "quick",
) -> ResearchPlan:
    """Build a compact typed research plan reusing query understanding (0 extra LLM calls)."""
    intent = understanding.intent
    metrics = understanding.constraints.evaluation_metrics
    is_simple_intent = intent in {"exact_paper_lookup", "concept_explanation"}
    if is_simple_intent and len(metrics) <= 1 and not understanding.comparator:
        dim_name = understanding.technique_or_intervention or "Primary scientific evidence"
        return ResearchPlan(
            complexity="simple",
            requires_multi_iteration=False,
            dimensions=[
                ResearchDimension(
                    name=dim_name,
                    rationale="Direct single-dimension scientific lookup or explanation.",
                    required=True,
                )
            ],
            notes="Simple query: single-pass retrieval without multi-iteration planning overhead.",
        )

    dimensions: list[ResearchDimension] = []
    if understanding.domain == "ai_cs":
        for metric in metrics[:4]:
            dimensions.append(
                ResearchDimension(
                    name=f"{metric} measurement",
                    rationale="Explicitly requested inference/performance metric.",
                    required=True,
                )
            )
        if not dimensions:
            dimensions.append(
                ResearchDimension(
                    name="Latency & throughput impact",
                    rationale="Core systems efficiency measurement.",
                    required=True,
                )
            )
        if understanding.comparator or intent == "comparative_research":
            dimensions.append(
                ResearchDimension(
                    name=f"Baseline comparison ({understanding.comparator or 'standard decoding'})",
                    rationale="Required to compare experimental results under matching conditions.",
                    required=True,
                )
            )
        if profile == "deep" or "speculative" in understanding.technique_or_intervention.lower():
            dimensions.append(
                ResearchDimension(
                    name="Hardware, batch size & workload conditions",
                    rationale="Experimental conditions governing comparability.",
                    required=profile == "deep",
                )
            )
            dimensions.append(
                ResearchDimension(
                    name="Trade-offs & contradictory results",
                    rationale="Capture acceptance-rate overhead, memory cost, or regressions.",
                    required=False,
                )
            )
    else:
        dimensions.append(
            ResearchDimension(
                name="Primary empirical outcomes",
                rationale="Core outcome measurements for the target population/intervention.",
                required=True,
            )
        )
        if understanding.comparator or intent == "comparative_research":
            dimensions.append(
                ResearchDimension(
                    name=f"Comparator ({understanding.comparator or 'control group'})",
                    rationale="Comparison group evidence.",
                    required=True,
                )
            )
        if profile == "deep" or understanding.constraints.study_design:
            dimensions.append(
                ResearchDimension(
                    name="Study design & methodology",
                    rationale="Sample size, population, and protocol limitations.",
                    required=profile == "deep",
                )
            )
            dimensions.append(
                ResearchDimension(
                    name="Contradictory or null findings",
                    rationale="Avoid one-sided synthesis.",
                    required=False,
                )
            )

    return ResearchPlan(
        complexity="multi_dimension",
        requires_multi_iteration=(profile == "deep" and len(dimensions) >= 2),
        dimensions=dimensions[:6],
        notes=f"Structured {profile} plan targeting {len(dimensions[:6])} dimension(s).",
    )
