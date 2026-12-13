import { useRef, useState } from "react";
import { useFilamentTrace } from "@/motion/workspaceMotion";

interface SpineStage {
  id: string;
  code: string;
  title: string;
  metricTag: string;
  summary: string;
  guarantee: string;
}

const SPINE_STAGES: SpineStage[] = [
  {
    id: "claim",
    code: "01",
    title: "Research Claim",
    metricTag: "Span & Unit",
    summary:
      "Extracts concrete performance assertions (e.g., decode throughput, TPOT, VRAM) without extrapolating unstated claims.",
    guarantee: "Unaltered claim phrasing mapped directly to its paper paragraph.",
  },
  {
    id: "measurement",
    code: "02",
    title: "Reported Metric",
    metricTag: "Exact Value",
    summary:
      "Locks numerator, denominator, percentiles (p50/p99), and speedup baselines verbatim to prevent unit drift.",
    guarantee: "Zero ungrounded interpolation; numeric tokens verified against source spans.",
  },
  {
    id: "conditions",
    code: "03",
    title: "System Conditions",
    metricTag: "Hardware & Context",
    summary:
      "Captures GPU SKU, tensor parallelism, quantization format, batch size, and input/output sequence lengths (ISL/OSL).",
    guarantee: "Comparability gates prevent mixing mismatched batch sizes or FP8 vs FP16 runs.",
  },
  {
    id: "source",
    code: "04",
    title: "Source Anchor",
    metricTag: "DOI / arXiv",
    summary:
      "Pins every evidence record to canonical Crossref, arXiv, or OpenAlex identifiers plus section/table coordinates.",
    guarantee: "Inspectable end-to-end lineage inside the Paper Detail & Evidence Inspector.",
  },
  {
    id: "audit",
    code: "05",
    title: "Retraction Watch",
    metricTag: "Continuous",
    summary:
      "Continuously screens Retraction Watch and Crossref notices before permitting cross-paper comparisons or rankings.",
    guarantee: "Flagged or incomplete conditions are automatically fenced from synthesis.",
  },
];

/**
 * Interactive 5-stage Verification Proof Spine explaining how EvidenceLedger binds
 * inference claims to system conditions and canonical source coordinates.
 */
export function EvidenceSpineDiagram() {
  const [activeIndex, setActiveIndex] = useState(0);
  const svgRef = useRef<SVGSVGElement>(null);

  useFilamentTrace(svgRef, activeIndex);

  const activeStage = SPINE_STAGES[activeIndex];
  const nodePositions = [80, 260, 440, 620, 800];
  const activeX = nodePositions[activeIndex];

  return (
    <section
      data-motion="rise"
      aria-label="Evidence verification lineage protocol"
      className="relative overflow-hidden rounded-2xl border border-[#0E141B]/12 bg-white/95 p-5 shadow-xs sm:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="font-mono text-[10px] font-semibold tracking-[0.16em] text-[#2563EB] uppercase">
            Verification Lineage Architecture
          </p>
          <h2 className="mt-0.5 font-sans text-sm font-semibold tracking-[-0.01em] text-[#0E141B] sm:text-base">
            How EvidenceLedger preserves scientific comparability
          </h2>
        </div>
        <span className="rounded-full border border-[#0E141B]/12 bg-[#F6F4EF] px-2.5 py-1 font-mono text-[10px] text-[#4A5568]">
          Stage {activeStage.code} / 05 · Interactive trace
        </span>
      </div>

      {/* Desktop / Tablet Cobalt Proof Spine SVG */}
      <div className="mt-5 hidden sm:block">
        <svg
          ref={svgRef}
          viewBox="0 0 880 54"
          fill="none"
          className="h-12 w-full overflow-visible"
          aria-hidden="true"
        >
          {/* Base architectural hairline */}
          <line
            x1="80"
            y1="27"
            x2="800"
            y2="27"
            stroke="#CBD5E1"
            strokeWidth="1.5"
            strokeDasharray="4 4"
          />

          {/* Dynamic animated filament reaching active stage */}
          <path
            d={`M 80 27 L ${activeX} 27`}
            stroke="#2563EB"
            strokeWidth="2.5"
            strokeLinecap="round"
            data-filament-path="true"
          />

          {nodePositions.map((cx, idx) => {
            const isPast = idx < activeIndex;
            const isCurrent = idx === activeIndex;
            return (
              <g key={SPINE_STAGES[idx].id}>
                {isCurrent ? (
                  <circle
                    cx={cx}
                    cy={27}
                    r={14}
                    fill="#2563EB"
                    fillOpacity="0.12"
                    data-filament-node="true"
                  />
                ) : null}
                <circle
                  cx={cx}
                  cy={27}
                  r={isCurrent ? 6.5 : 5}
                  fill={isCurrent || isPast ? "#2563EB" : "#FFFFFF"}
                  stroke={isCurrent || isPast ? "#2563EB" : "#94A3B8"}
                  strokeWidth="2"
                />
              </g>
            );
          })}
        </svg>
      </div>

      {/* Interactive Stage Nodes */}
      <div className="mt-3 grid grid-cols-1 gap-2 sm:mt-1 sm:grid-cols-5">
        {SPINE_STAGES.map((stage, idx) => {
          const isSelected = idx === activeIndex;
          return (
            <button
              key={stage.id}
              type="button"
              aria-pressed={isSelected}
              onMouseEnter={() => setActiveIndex(idx)}
              onClick={() => setActiveIndex(idx)}
              className={`group rounded-xl border px-3 py-2.5 text-left transition-all duration-200 ${
                isSelected
                  ? "border-[#2563EB]/45 bg-[#2563EB]/[0.05] shadow-[0_6px_16px_-10px_rgba(37,99,235,0.45)]"
                  : "border-[#0E141B]/10 bg-[#FAF8F4] hover:border-[#0E141B]/25 hover:bg-white"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`font-mono text-[10px] font-semibold ${
                    isSelected ? "text-[#2563EB]" : "text-[#4A5568]"
                  }`}
                >
                  {stage.code}
                </span>
                <span className="font-mono text-[9px] text-[#4A5568] uppercase">
                  {stage.metricTag}
                </span>
              </div>
              <p className="mt-1 font-sans text-xs font-semibold text-[#0E141B]">{stage.title}</p>
            </button>
          );
        })}
      </div>

      {/* Synchronized Stage Specification Readout */}
      <div className="mt-4 flex flex-col gap-2 rounded-xl border border-[#0E141B]/10 bg-[#F6F4EF]/80 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="font-sans text-xs leading-relaxed text-[#2D3748]">{activeStage.summary}</p>
        <span className="shrink-0 font-mono text-[11px] font-medium text-[#1B7F5C]">
          ✓ {activeStage.guarantee}
        </span>
      </div>
    </section>
  );
}
