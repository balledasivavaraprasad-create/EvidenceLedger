export interface ProcessStage {
  step: string;
  title: string;
  subtitle: string;
  artifactTag: string;
  detail: string;
  extractedSample: string;
}

export const PROCESS_STAGES: ProcessStage[] = [
  {
    step: "01",
    title: "Research Claim",
    subtitle: "Identify the performance assertion in prose",
    artifactTag: "NLP + Span Anchor",
    detail:
      "Locate quantitative speedup, latency, or memory-efficiency assertions verbatim inside the abstract, evaluation narrative, or figure captions.",
    extractedSample: "“2.4× higher throughput at 18.4 ms/tok median decode latency”",
  },
  {
    step: "02",
    title: "Reported Measurement",
    subtitle: "Normalize unit, aggregation, and baseline",
    artifactTag: "Metric Schema",
    detail:
      "Separate TTFT, TPOT, total throughput, and percentile aggregation (p50 vs. p99) while recording the exact baseline system used for relative multipliers.",
    extractedSample: "metric=TPOT_p50 · value=18.4 ms/tok · baseline=autoreg_FP16",
  },
  {
    step: "03",
    title: "Experimental Conditions",
    subtitle: "Capture the full execution regime",
    artifactTag: "Silicon Envelope",
    detail:
      "Extract model scale, draft architecture, quantization format, GPU count/interconnect, input/output sequence lengths (ISL/OSL), and continuous batching policy.",
    extractedSample: "70B / 8B · BF16 · 8× H100 SXM · ISL 1024 / OSL 256 · bs=16",
  },
  {
    step: "04",
    title: "Original Source Evidence",
    subtitle: "Bind back to page, table, and cell coordinates",
    artifactTag: "PDF Coordinate",
    detail:
      "Anchor every extracted value to its exact table row, column, footnote, or plot coordinate so any researcher can audit the context in one click.",
    extractedSample: "Illustrative Table B · Section 4 · Row 6, Column 3",
  },
  {
    step: "05",
    title: "Extraction & Review History",
    subtitle: "Log completeness flags without overclaiming",
    artifactTag: "Audit Trail",
    detail:
      "Record automated schema validation, flag undisclosed parameters (such as missing warmup iterations or KV precision), and preserve curator review notes transparently.",
    extractedSample: "status=schema_checked · flagged=warmup_iters_undisclosed",
  },
];

export interface SourceFieldLink {
  id: string;
  label: string;
  extractedValue: string;
  cellId: string;
  reviewNote: string;
  status: "verified" | "flagged";
}

export const SOURCE_MICROSCOPE_FIELDS: SourceFieldLink[] = [
  {
    id: "tpot",
    label: "Median Decode Latency (TPOT)",
    extractedValue: "18.4 ms / token",
    cellId: "cell-6-3",
    reviewNote: "Verbatim match with Table B Row 6; p50 aggregation confirmed in Sec. 4.2.",
    status: "verified",
  },
  {
    id: "hardware",
    label: "Hardware & Precision",
    extractedValue: "8× H100 SXM · BF16",
    cellId: "cell-6-2",
    reviewNote: "Matched to Table B header footnote (*NVLink SXM5 80GB, tensor-parallel=8).",
    status: "verified",
  },
  {
    id: "workload",
    label: "Sequence & Batch Envelope",
    extractedValue: "ISL 1024 / OSL 256 · bs=16",
    cellId: "cell-6-1",
    reviewNote: "Extracted from Sec. 4.1 workload setup paragraph referenced by Table B caption.",
    status: "verified",
  },
  {
    id: "warmup",
    label: "Warmup & KV Cache Precision",
    extractedValue: "Undisclosed in source",
    cellId: "cell-6-4",
    reviewNote: "Flagged during review: paper omits warmup iterations and KV-cache dtype.",
    status: "flagged",
  },
];

export type WorkloadRegime = "short-chat" | "long-context";
export type PrecisionFilter = "all" | "BF16" | "FP8" | "INT4";

export interface ParetoPoint {
  id: string;
  name: string;
  engine: string;
  precision: "BF16" | "FP8" | "INT4";
  batchPolicy: string;
  compatible: boolean;
  reasonIfIncompatible?: string;
  coords: Record<
    WorkloadRegime,
    {
      tpotMs: number;
      throughputPerGpu: number;
      ttftMs: number;
      onFrontier: boolean;
    }
  >;
}

export const ILLUSTRATIVE_PARETO_POINTS: ParetoPoint[] = [
  {
    id: "run-a",
    name: "Illustrative Run A · Dense BF16",
    engine: "Engine α (v0.4)",
    precision: "BF16",
    batchPolicy: "Continuous bs=16",
    compatible: true,
    coords: {
      "short-chat": { tpotMs: 28.5, throughputPerGpu: 540, ttftMs: 74, onFrontier: true },
      "long-context": { tpotMs: 46.2, throughputPerGpu: 290, ttftMs: 690, onFrontier: true },
    },
  },
  {
    id: "run-b",
    name: "Illustrative Run B · FP8 KV + TensorRT-class",
    engine: "Engine β (v0.9)",
    precision: "FP8",
    batchPolicy: "Continuous bs=16",
    compatible: true,
    coords: {
      "short-chat": { tpotMs: 17.8, throughputPerGpu: 920, ttftMs: 52, onFrontier: true },
      "long-context": { tpotMs: 31.4, throughputPerGpu: 485, ttftMs: 430, onFrontier: true },
    },
  },
  {
    id: "run-c",
    name: "Illustrative Run C · INT4-AWQ",
    engine: "Engine γ (v0.3)",
    precision: "INT4",
    batchPolicy: "Continuous bs=16",
    compatible: true,
    coords: {
      "short-chat": { tpotMs: 13.4, throughputPerGpu: 1140, ttftMs: 48, onFrontier: true },
      "long-context": { tpotMs: 24.8, throughputPerGpu: 560, ttftMs: 410, onFrontier: true },
    },
  },
  {
    id: "run-d",
    name: "Illustrative Run D · Unfused BF16",
    engine: "Baseline δ",
    precision: "BF16",
    batchPolicy: "Continuous bs=16",
    compatible: true,
    coords: {
      "short-chat": { tpotMs: 37.2, throughputPerGpu: 390, ttftMs: 112, onFrontier: false },
      "long-context": { tpotMs: 58.0, throughputPerGpu: 210, ttftMs: 920, onFrontier: false },
    },
  },
  {
    id: "run-e",
    name: "Illustrative Run E · Static bs=128 (Excluded)",
    engine: "Engine ε",
    precision: "FP8",
    batchPolicy: "Static bs=128",
    compatible: false,
    reasonIfIncompatible: "Excluded from frontier: static bs=128 cannot compare against bs=16 regime.",
    coords: {
      "short-chat": { tpotMs: 52.0, throughputPerGpu: 1480, ttftMs: 410, onFrontier: false },
      "long-context": { tpotMs: 74.0, throughputPerGpu: 760, ttftMs: 1840, onFrontier: false },
    },
  },
  {
    id: "run-f",
    name: "Illustrative Run F · Speculative FP8",
    engine: "Engine β + Draft",
    precision: "FP8",
    batchPolicy: "Continuous bs=16",
    compatible: true,
    coords: {
      "short-chat": { tpotMs: 15.1, throughputPerGpu: 1030, ttftMs: 58, onFrontier: true },
      "long-context": { tpotMs: 29.2, throughputPerGpu: 460, ttftMs: 520, onFrontier: false },
    },
  },
];

export const VERIFICATION_BOUNDARIES = {
  verifies: [
    "Exact numerical fidelity between extracted metrics and original source tables, figures, or captions.",
    "Complete capture of disclosed experimental conditions (model, precision, hardware, ISL/OSL, batching).",
    "Explicit flagging of undisclosed parameters instead of assuming or interpolating missing setup details.",
    "Transparent automated parsing logs paired with structured human review history.",
  ],
  boundaries: [
    "Does not automatically re-execute proprietary cluster benchmarks to certify author truthfulness.",
    "Does not treat structured records, schema checks, or hashes as proof of theoretical soundness.",
    "Does not rank incompatible execution regimes together on a single synthetic leaderboard.",
    "All demonstration metrics on this landing page are explicitly illustrative until live curated datasets load.",
  ],
} as const;
