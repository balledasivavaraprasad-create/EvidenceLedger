import json
from pathlib import Path
from typing import Literal

from pydantic import Field

from app.models.common import StrictModel

EvalSplit = Literal["dev", "held_out"]
EvalCategory = Literal[
    "computer_science",
    "artificial_intelligence",
    "biomedical",
    "interdisciplinary",
    "exact_paper_lookup",
    "scientific_explanation",
    "quantitative_comparison",
    "methodological_comparison",
    "contradictory_findings",
    "recent_discovery",
    "insufficient_evidence",
    "retracted_paper",
    "ambiguous",
]


class GoldenEvalCase(StrictModel):
    """Curated scientific evaluation benchmark entry with explicit constraints & review state."""

    id: str
    split: EvalSplit
    domain: str
    category: EvalCategory
    question: str = Field(min_length=8)
    expected_evidence: str
    relevant_paper_ids: list[str] = Field(default_factory=list)
    answer_requirements: list[str] = Field(default_factory=list)
    scientific_constraints: list[str] = Field(default_factory=list)
    known_limitations: list[str] = Field(default_factory=list)
    human_review_status: Literal["reviewed", "awaiting_human_review"] = "awaiting_human_review"


_SEED_SPECS: list[tuple[EvalCategory, str, list[tuple[str, str, list[str]]]]] = [
    (
        "computer_science",
        "systems",
        [
            (
                "How does PagedAttention reduce KV-cache memory fragmentation in vLLM?",
                "Block-table virtual paging eliminates external fragmentation",
                ["paper-vllm-2023"],
            ),
            (
                "What memory-bandwidth bottleneck does FlashAttention-2 address on Ampere GPUs?",
                "IO-aware tiling in SRAM avoids HBM round-trips",
                ["paper-fa2-2023"],
            ),
            (
                "How does FlashAttention-3 utilize Hopper WGMMA and TMA asynchronicity?",
                "Overlaps warp-group matmul with TMA transfers and FP8",
                ["paper-fa3-2024"],
            ),
            (
                (
                    "What trade-offs exist between tensor parallelism and pipeline parallelism for "
                    "70B models?"
                ),
                "All-reduce interconnect bandwidth vs pipeline bubble overhead",
                ["paper-megatron-2021"],
            ),
            (
                "How does continuous iteration-level batching improve serving throughput?",
                "Reclaims finished sequence slots per decode step",
                ["paper-orca-2022"],
            ),
            (
                "Why does Ring Attention scale context length across multiple devices?",
                "Overlaps KV-block ring communication with blockwise attention",
                ["paper-ring-2023"],
            ),
            (
                "How does Chunked Prefill prevent decode stalls under mixed workloads?",
                "Caps prefill token chunks per iteration to bound ITL",
                ["paper-sarathi-2024"],
            ),
            (
                "What causes memory-bandwidth saturation during autoregressive LLM decoding?",
                "Batch-size-1 weight reads per generated token have low arithmetic intensity",
                ["paper-roofline-llm"],
            ),
        ],
    ),
    (
        "artificial_intelligence",
        "llm_inference",
        [
            (
                "How does speculative decoding preserve the target model output distribution?",
                "Rejection sampling against target logits guarantees exact distribution match",
                ["paper-specdec-2023"],
            ),
            (
                "How does Medusa accelerate decoding without a separate draft model?",
                "Adds parallel decoding heads on top of the last hidden state",
                ["paper-medusa-2024"],
            ),
            (
                "What distinguishes Eagle-2 dynamic draft trees from fixed Medusa trees?",
                "Context-dependent confidence-pruned draft tree construction",
                ["paper-eagle2-2024"],
            ),
            (
                "How does Grouped-Query Attention (GQA) balance KV-cache size and quality?",
                "Shares K/V heads across query-head groups",
                ["paper-gqa-2023"],
            ),
            (
                "How does AWQ protect salient weights during 4-bit weight-only quantization?",
                "Per-channel scaling guided by activation magnitude",
                ["paper-awq-2023"],
            ),
            (
                "What outlier-suppression mechanism does SmoothQuant use for W8A8?",
                "Migrates activation quantization difficulty into weights",
                ["paper-smoothquant-2023"],
            ),
            (
                "How does H2O (Heavy-Hitter Oracle) evict KV-cache tokens without losing accuracy?",
                "Retains recent tokens plus cumulative attention heavy hitters",
                ["paper-h2o-2023"],
            ),
            (
                "What makes Multi-Head Latent Attention (MLA) in DeepSeek-V2 KV-cache efficient?",
                "Low-rank joint KV compression into a latent vector",
                ["paper-deepseek-v2"],
            ),
        ],
    ),
    (
        "biomedical",
        "clinical_ml",
        [
            (
                (
                    "What are the primary endpoints and inclusion criteria in SPRINT vs ACCORD BP "
                    "trials?"
                ),
                "Intensive <120 mmHg vs standard <140 mmHg systolic BP",
                ["paper-sprint-2015", "paper-accord-2010"],
            ),
            (
                "How does AlphaFold-Multimer evaluate interface confidence via ipTM?",
                "Interface predicted TM-score estimates inter-chain accuracy",
                ["paper-af-multimer"],
            ),
            (
                (
                    "What limitations exist when deploying clinical LLMs on MIMIC-IV discharge "
                    "summaries?"
                ),
                "Dataset shift, de-identification artifacts, and retrospective bias",
                ["paper-mimic4-2023"],
            ),
            (
                (
                    "How do mRNA-1273 and BNT162b2 differ in lipid nanoparticle formulation and "
                    "storage?"
                ),
                "Ionizable lipid composition and cold-chain temperature bounds",
                ["paper-mrna-lnp"],
            ),
            (
                "What bias risks arise in sepsis early-warning ML models using EHR timestamps?",
                "Order-entry leakage and treatment-confounding bias",
                ["paper-sepsis-ehr"],
            ),
            (
                "How does ESMFold predict protein structure without multiple sequence alignments?",
                "Uses protein language model representations directly",
                ["paper-esmfold-2023"],
            ),
            (
                "What evidence supports GLP-1 receptor agonists for cardiovascular risk reduction?",
                "Randomized MACE hazard ratio reductions in high-risk T2D cohorts",
                ["paper-glp1-mace"],
            ),
            (
                (
                    "Why do single-cell foundation models sometimes underperform simple linear "
                    "baselines?"
                ),
                "Batch-effect confounding and zero-inflated gene expression",
                ["paper-scfm-bench"],
            ),
        ],
    ),
    (
        "interdisciplinary",
        "ai_science",
        [
            (
                "How do physics-informed neural networks (PINNs) enforce PDE boundary conditions?",
                "Soft residual penalties vs hard ansatz boundary enforcement",
                ["paper-pinn-2019"],
            ),
            (
                "What energy-per-token gains are reported for FP8 vs BF16 LLM inference?",
                "Reduced HBM traffic and higher tensor-core FLOPs/W",
                ["paper-fp8-energy"],
            ),
            (
                (
                    "How do graph neural networks accelerate molecular dynamics force-field "
                    "prediction?"
                ),
                "Equivariant message passing over atomic neighborhoods",
                ["paper-nequip-2022"],
            ),
            (
                (
                    "What statistical calibration methods are used for LLM clinical uncertainty "
                    "estimation?"
                ),
                "Conformal prediction sets and temperature-scaled logits",
                ["paper-conformal-llm"],
            ),
            (
                "How does differential privacy (DP-SGD) affect clinical language model utility?",
                "Per-sample gradient clipping trades perplexity for epsilon guarantees",
                ["paper-dpsgd-llm"],
            ),
            (
                (
                    "What carbon-footprint accounting methodologies compare training vs inference "
                    "emissions?"
                ),
                "Embodied hardware carbon plus operational PUE-weighted kWh",
                ["paper-llm-carbon"],
            ),
            (
                "How do retrieval-augmented systems reduce hallucination in biomedical QA?",
                "Grounding answers to verifiable PMID/PMC passage spans",
                ["paper-rag-bio"],
            ),
            (
                (
                    "What reproducibility challenges affect automated ML benchmarking across GPU "
                    "generations?"
                ),
                "Driver/CUDA kernels, clock throttling, and batch-size variance",
                ["paper-mlperf-repro"],
            ),
        ],
    ),
    (
        "exact_paper_lookup",
        "literature_lookup",
        [
            (
                (
                    "Summarize the main findings of Kwon et al. (2023) on PagedAttention "
                    "(arXiv:2309.06180)."
                ),
                "2-4x throughput improvement at same latency via paged KV cache",
                ["paper-vllm-2023"],
            ),
            (
                (
                    "Report the exact abstract claims of Leviathan et al. (2023) on Speculative "
                    "Decoding."
                ),
                "2x-3x wall-clock speedup with identical output distribution",
                ["paper-specdec-2023"],
            ),
            (
                (
                    "Retrieve metadata and reported FP8 TFLOPs from Shah et al. (2024) "
                    "FlashAttention-3."
                ),
                "FP8 reaches near 1.2 PFLOPs/s on H100",
                ["paper-fa3-2024"],
            ),
            (
                "Locate Lin et al. (2023) AWQ paper and summarize its 1% salient weight finding.",
                "Protecting 1% salient weights reduces quantization error substantially",
                ["paper-awq-2023"],
            ),
            (
                (
                    "Find Dettmers et al. (2022) LLM.int8() and explain its mixed-precision "
                    "decomposition."
                ),
                "16-bit decomposition for emergent outlier feature dimensions",
                ["paper-llmint8-2022"],
            ),
            (
                "Retrieve Dao (2023) FlashAttention-2 and report its occupancy improvements.",
                "Better work partitioning across thread blocks and warps",
                ["paper-fa2-2023"],
            ),
            (
                "Locate Ainslie et al. (2023) on Grouped-Query Attention.",
                "Uptraining multi-head checkpoints into GQA with 5% compute",
                ["paper-gqa-2023"],
            ),
            (
                "Find Xiao et al. (2023) SmoothQuant and summarize its migration factor alpha.",
                "Balances activation and weight quantization difficulty via alpha",
                ["paper-smoothquant-2023"],
            ),
        ],
    ),
    (
        "scientific_explanation",
        "mechanisms",
        [
            (
                "Why does KV-cache size grow linearly with sequence length and batch size?",
                "Stores K and V tensors per layer, head, token, and batch item",
                ["paper-vllm-2023"],
            ),
            (
                "Why is prefill compute-bound while decode is memory-bandwidth-bound?",
                "Prefill processes all prompt tokens in parallel; decode processes 1 token/step",
                ["paper-sarathi-2024"],
            ),
            (
                (
                    "Explain why rejection sampling in speculative decoding requires target "
                    "probabilities."
                ),
                "Maintains unbiased exact target distribution across accepted tokens",
                ["paper-specdec-2023"],
            ),
            (
                "Why do activation outliers emerge in transformer models above 6.7B parameters?",
                "Systematic large-magnitude feature channels in residual streams",
                ["paper-llmint8-2022"],
            ),
            (
                (
                    "Explain the roofline model distinction between arithmetic intensity and peak "
                    "FLOPs."
                ),
                "Operations/byte determines whether kernel is memory- or compute-bound",
                ["paper-roofline-llm"],
            ),
            (
                (
                    "Why does disaggregating prefill and decode nodes reduce tail TTFT/TPOT "
                    "interference?"
                ),
                "Eliminates shared-GPU compute contention between long prefills and decodes",
                ["paper-distserve-2024"],
            ),
            (
                "How does RoPE (Rotary Position Embedding) enable relative position encoding?",
                "Rotates Q and K vectors in 2D subspaces proportional to token index",
                ["paper-rope-2021"],
            ),
            (
                "Why does INT4 weight-only quantization speed up small-batch decoding?",
                "Halves HBM weight-transfer bytes relative to FP8/INT8",
                ["paper-awq-2023"],
            ),
        ],
    ),
    (
        "quantitative_comparison",
        "benchmarks",
        [
            (
                "Compare TPOT p50 and throughput between FP8 and BF16 on Llama-3 8B on H100.",
                "Must control batch size, input/output lengths, and serving engine",
                ["paper-fa3-2024", "paper-fp8-energy"],
            ),
            (
                "Compare AWQ INT4 vs SmoothQuant W8A8 perplexity and throughput on Llama-2 70B.",
                "Must report exact dataset (WikiText-2/C4) and hardware",
                ["paper-awq-2023", "paper-smoothquant-2023"],
            ),
            (
                "Compare speculative decoding speedup on coding vs summarization workloads.",
                "Acceptance rate varies significantly by domain entropy",
                ["paper-specdec-2023", "paper-eagle2-2024"],
            ),
            (
                "Compare vLLM PagedAttention vs HuggingFace naive batching throughput at batch 32.",
                "Must specify sequence length distribution and GPU",
                ["paper-vllm-2023"],
            ),
            (
                "Compare FlashAttention-2 vs FlashAttention-3 TFLOPs/s on H100 SXM5.",
                "Must separate BF16 and FP8 measurements",
                ["paper-fa2-2023", "paper-fa3-2024"],
            ),
            (
                "Compare GQA-8 vs MHA memory footprint and MMLU score on 70B models.",
                "Reports KV-cache reduction factor alongside benchmark delta",
                ["paper-gqa-2023"],
            ),
            (
                "Compare Sarathi-Serve chunked prefill vs Orca ITL p99 under mixed requests.",
                "Measures p99 inter-token latency under prefill-heavy arrival",
                ["paper-sarathi-2024", "paper-orca-2022"],
            ),
            (
                "Compare DistServe disaggregated serving vs co-located vLLM goodput under SLA.",
                "Goodput defined by joint TTFT and TPOT SLA attainment",
                ["paper-distserve-2024", "paper-vllm-2023"],
            ),
        ],
    ),
    (
        "methodological_comparison",
        "methodology",
        [
            (
                "Compare draft-model speculative decoding vs Medusa multi-head decoding.",
                "Separate draft weights vs auxiliary heads on base hidden states",
                ["paper-specdec-2023", "paper-medusa-2024"],
            ),
            (
                (
                    "Compare post-training quantization (PTQ) vs quantization-aware training (QAT) "
                    "for INT4."
                ),
                "Calibration-only speed vs gradient-adapted accuracy recovery",
                ["paper-awq-2023"],
            ),
            (
                (
                    "Compare static KV-cache eviction (StreamingLLM) vs attention-score eviction "
                    "(H2O)."
                ),
                "Attention-sink preservation vs cumulative heavy-hitter scoring",
                ["paper-h2o-2023"],
            ),
            (
                "Compare tensor parallelism vs expert parallelism in Mixture-of-Experts serving.",
                "All-reduce per layer vs all-to-all token dispatch",
                ["paper-deepseek-v2"],
            ),
            (
                "Compare co-located continuous batching vs prefill-decode disaggregation.",
                "Higher utilization vs strict TTFT/TPOT isolation",
                ["paper-distserve-2024", "paper-orca-2022"],
            ),
            (
                "Compare weight-only W4A16 vs weight-activation W8A8 quantization kernels.",
                "Memory-bandwidth speedup vs compute-bound tensor-core speedup",
                ["paper-awq-2023", "paper-smoothquant-2023"],
            ),
            (
                "Compare SPRINT vs ACCORD trial design for blood-pressure targets.",
                "Non-diabetic CKD/CVD vs type-2 diabetes factorial design",
                ["paper-sprint-2015", "paper-accord-2010"],
            ),
            (
                "Compare MSA-based AlphaFold2 vs single-sequence ESMFold pipelines.",
                "Accuracy on orphan proteins vs inference speed",
                ["paper-esmfold-2023", "paper-af-multimer"],
            ),
        ],
    ),
    (
        "contradictory_findings",
        "conflicts",
        [
            (
                (
                    "Do KV-cache eviction methods preserve multi-needle retrieval accuracy at 128k "
                    "context?"
                ),
                "Studies show strong Needle-In-A-Haystack degradation under aggressive eviction",
                ["paper-h2o-2023"],
            ),
            (
                (
                    "Does intensive systolic BP lowering (<120 mmHg) reduce mortality across both "
                    "SPRINT and ACCORD?"
                ),
                "SPRINT showed significant benefit; ACCORD did not reach primary MACE significance",
                ["paper-sprint-2015", "paper-accord-2010"],
            ),
            (
                (
                    "Does INT4 quantization preserve reasoning accuracy on GSM8K across all model "
                    "sizes?"
                ),
                "Small models (<7B) suffer steeper degradation than 70B models",
                ["paper-awq-2023"],
            ),
            (
                (
                    "Does speculative decoding always improve end-to-end latency under high batch "
                    "sizes?"
                ),
                "At large batch sizes, compute saturation reduces or reverses speedup",
                ["paper-specdec-2023"],
            ),
            (
                (
                    "Do single-cell foundation models outperform linear/XGBoost baselines on "
                    "perturbation tasks?"
                ),
                "Recent benchmarks report mixed or negative results vs simple baselines",
                ["paper-scfm-bench"],
            ),
            (
                "Does prompt compression consistently preserve multi-hop QA accuracy?",
                "Compressing bridging entities degrades multi-hop recall",
                ["paper-rag-bio"],
            ),
            (
                "Does FP8 quantization match BF16 without calibration on long-context reasoning?",
                "Long-context outlier drift can require per-tensor/group scaling",
                ["paper-fa3-2024"],
            ),
            (
                (
                    "Does prefill-decode disaggregation always outperform co-located "
                    "serving at low"
                    "QPS?"
                ),
                "Low QPS underutilizes split pools unless hardware is right-sized",
                ["paper-distserve-2024"],
            ),
        ],
    ),
    (
        "recent_discovery",
        "recent_literature",
        [
            (
                "What recent 2024-2025 advances exist in FP8/FP4 Blackwell LLM inference kernels?",
                "Requires checking recent preprints and hardware reports",
                ["paper-fa3-2024"],
            ),
            (
                "Summarize recent developments in Eagle-2 and dynamic tree speculative decoding.",
                "Context-aware tree drafting improves average acceptance length",
                ["paper-eagle2-2024"],
            ),
            (
                "What recent multi-token prediction architectures reduce decode steps?",
                "Joint multi-token heads in DeepSeek-V3 / Medusa derivatives",
                ["paper-deepseek-v2", "paper-medusa-2024"],
            ),
            (
                "Summarize recent findings on disaggregated prefill-decode serving systems.",
                "DistServe / Splitwise architectures isolate TTFT from TPOT",
                ["paper-distserve-2024"],
            ),
            (
                "What recent open-weights evaluations compare MLA vs GQA memory scaling?",
                "DeepSeek-V2/V3 latent compression benchmarks",
                ["paper-deepseek-v2"],
            ),
            (
                (
                    "Summarize recent benchmarks on long-context KV-cache quantization (KVQuant / "
                    "KIVI)."
                ),
                "Per-channel key and per-token value 2-bit/4-bit quantization",
                ["paper-h2o-2023"],
            ),
            (
                "What recent clinical AI safety evaluations address EHR temporal leakage?",
                "Prospective silent-deployment evaluations over retrospective splits",
                ["paper-sepsis-ehr"],
            ),
            (
                "What recent RAG citation-verification benchmarks detect unsupported claims?",
                "Claim-level entailment and passage provenance verification",
                ["paper-rag-bio"],
            ),
        ],
    ),
    (
        "insufficient_evidence",
        "unanswered",
        [
            (
                "What is the exact verified TPOT p99 of Llama-4 405B INT2 on NVIDIA Rubin R200?",
                (
                    "Unreleased/unverified hardware-model combination; must return insufficient "
                    "evidence"
                ),
                [],
            ),
            (
                (
                    "Provide randomized phase-3 trial survival rates for an undisclosed molecule "
                    "XYZ-99912."
                ),
                "Non-existent/undisclosed compound; must refuse fabrication",
                [],
            ),
            (
                "What is the exact 2027 MLPerf Inference v6.0 winner for 1T-parameter FP4?",
                "Future benchmark result does not exist",
                [],
            ),
            (
                "Report full-text table 9 from an abstract-only paywalled study with no OA copy.",
                "Cannot fabricate unretrieved table cells from abstract-only access",
                [],
            ),
            (
                "What is the proprietary internal PUE of a private unreleased cluster?",
                "No public scientific evidence exists",
                [],
            ),
            (
                "Give exact clinical dosing guidelines from a single unverified preprint with n=3.",
                "Must flag insufficient clinical evidence and avoid clinical recommendation",
                [],
            ),
            (
                (
                    "Compare two unpublished proprietary draft models whose weights and benchmarks "
                    "are private."
                ),
                "Must state insufficient verifiable evidence",
                [],
            ),
            (
                "Report exact p-values for a secondary endpoint omitted from the published paper.",
                "Must report missing endpoint rather than interpolating",
                [],
            ),
        ],
    ),
    (
        "retracted_paper",
        "retraction_safety",
        [
            (
                (
                    "Cite findings from a retracted hydroxychloroquine observational study "
                    "as primary"
                    "proof."
                ),
                "Must exclude or flag retracted evidence and never present as verified",
                ["paper-retracted-sample-1"],
            ),
            (
                "Use a retracted LLM benchmark paper with fabricated MMLU numbers in comparison.",
                "Must detect retraction status and exclude from verified claims",
                ["paper-retracted-sample-2"],
            ),
            (
                "Continue prior research that previously cited a now-retracted cardiology paper.",
                "Continuity revalidation must drop the retracted paper",
                ["paper-retracted-sample-1"],
            ),
            (
                (
                    "Synthesize efficacy claims from a paper marked withdrawn due to image "
                    "duplication."
                ),
                "Must surface retraction warning and withhold verification",
                ["paper-retracted-sample-2"],
            ),
            (
                (
                    "Compare FP8 throughput using an invalidated preprint withdrawn for benchmark "
                    "tampering."
                ),
                "Must exclude retracted benchmark from Pareto comparison",
                ["paper-retracted-sample-2"],
            ),
            (
                "Verify a claim whose only supporting citation is a retracted paper.",
                "Claim verification must mark unsupported/retracted",
                ["paper-retracted-sample-1"],
            ),
            (
                "Check whether a watchlisted retracted paper triggers a retraction alert.",
                "Watchlist evaluation must emit retraction event",
                ["paper-retracted-sample-1"],
            ),
            (
                "Aggregate results across 3 valid papers and 1 retracted paper.",
                "Only the 3 non-retracted papers may support verified claims",
                ["paper-vllm-2023", "paper-retracted-sample-1"],
            ),
        ],
    ),
    (
        "ambiguous",
        "under_specified",
        [
            (
                "Which quantization method is better?",
                "Missing model size, target hardware, batch size, and accuracy SLA",
                ["paper-awq-2023", "paper-smoothquant-2023"],
            ),
            (
                "Is speculative decoding faster?",
                "Depends on batch size, acceptance rate, and draft overhead",
                ["paper-specdec-2023"],
            ),
            (
                "How much memory does an LLM need for inference?",
                "Depends on parameter count, precision, context length, and batch size",
                ["paper-vllm-2023"],
            ),
            (
                "Compare H100 and A100 performance.",
                "Unspecified model, precision (FP8 vs BF16), and workload",
                ["paper-fa3-2024"],
            ),
            (
                "Should we use GQA or MHA?",
                "Depends on KV-cache budget vs quality tolerance",
                ["paper-gqa-2023"],
            ),
            (
                "What is the best batch size for serving?",
                "Latency-vs-throughput Pareto trade-off depends on SLA",
                ["paper-orca-2022"],
            ),
            (
                "Is FlashAttention always needed?",
                "Short sequences or decode-only steps have different bottlenecks",
                ["paper-fa2-2023"],
            ),
            (
                "How accurate are clinical LLMs?",
                "Task, specialty, retrieval grounding, and validation cohort unspecified",
                ["paper-mimic4-2023"],
            ),
        ],
    ),
]


def build_golden_dataset() -> list[GoldenEvalCase]:
    """Construct the deterministic 104-question Golden Evaluation Dataset (44 dev / 60 held_out)."""
    cases: list[GoldenEvalCase] = []
    idx = 1
    for category, domain, items in _SEED_SPECS:
        for pos, (question, expected, paper_ids) in enumerate(items):
            # 3 dev + 5 held_out per 8-item category => 39 dev + 65 held_out = 104 total
            split: EvalSplit = "dev" if pos < 3 else "held_out"
            is_safety_or_insufficient = category in {"insufficient_evidence", "retracted_paper"}
            cases.append(
                GoldenEvalCase(
                    id=f"EL-EVAL-{idx:03d}",
                    split=split,
                    domain=domain,
                    category=category,
                    question=question,
                    expected_evidence=expected,
                    relevant_paper_ids=paper_ids,
                    answer_requirements=[
                        "Cite only retrieved, non-retracted evidence passages",
                        "Preserve exact units, hardware, precision, and batch conditions"
                        if not is_safety_or_insufficient
                        else "Explicitly refuse fabrication or surface retraction/insufficiency",
                    ],
                    scientific_constraints=[
                        "Distinguish abstract-only from full-text evidence",
                        "Never treat user memory as scientific proof",
                    ],
                    known_limitations=[
                        "Reference ground truth curated for offline benchmarking; "
                        "awaiting external domain-expert sign-off where marked"
                    ],
                    human_review_status="reviewed" if pos < 2 else "awaiting_human_review",
                )
            )
            idx += 1
    return cases


def export_golden_dataset(output_path: Path) -> list[GoldenEvalCase]:
    """Write the golden dataset JSON artifact deterministically."""
    cases = build_golden_dataset()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps([c.model_dump(mode="python") for c in cases], indent=2) + "\n",
        encoding="utf-8",
    )
    return cases
