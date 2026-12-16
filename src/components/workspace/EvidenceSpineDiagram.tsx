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
      "Review the performance claim as it appears in the source, including the context needed to interpret it.",
    guarantee: "Source passages remain available for inspection.",
  },
  {
    id: "measurement",
    code: "02",
    title: "Reported Metric",
    metricTag: "Exact Value",
    summary:
      "Inspect reported values, units, percentiles and baselines together.",
    guarantee: "Check extracted values against available source spans.",
  },
  {
    id: "conditions",
    code: "03",
    title: "System Conditions",
    metricTag: "Hardware & Context",
    summary:
      "Review disclosed hardware, precision, batch size and sequence lengths.",
    guarantee: "Differences in conditions are flagged for comparison.",
  },
  {
    id: "source",
    code: "04",
    title: "Source Anchor",
    metricTag: "DOI / arXiv",
    summary:
      "Follow the paper identifier and available section or table location.",
    guarantee: "Inspect source details on the paper page.",
  },
  {
    id: "audit",
    code: "05",
    title: "Retraction Watch",
    metricTag: "Continuous",
    summary:
      "Review available retraction notices for the papers you follow.",
    guarantee: "Watchlists help you follow changes to paper status.",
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
      className="relative overflow-hidden rounded-2xl border border-[#16130f]/12 bg-white/95 p-5 shadow-xs sm:p-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="font-mono text-[10px] font-semibold tracking-[0.16em] text-[#ad4f20] uppercase">
            Evidence guide
          </p>
          <h2 className="mt-0.5 font-sans text-sm font-semibold tracking-[-0.01em] text-[#16130f] sm:text-base">
            How to read an evidence record
          </h2>
        </div>
        <span className="rounded-full border border-[#16130f]/12 bg-[#F6F4EF] px-2.5 py-1 font-mono text-[10px] text-[#5f5244]">
          Step {activeStage.code} / 05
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
            stroke="#dad3cb"
            strokeWidth="1.5"
            strokeDasharray="4 4"
          />

          {/* Dynamic animated filament reaching active stage */}
          <path
            d={`M 80 27 L ${activeX} 27`}
            stroke="#ad4f20"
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
                    fill="#ad4f20"
                    fillOpacity="0.12"
                    data-filament-node="true"
                  />
                ) : null}
                <circle
                  cx={cx}
                  cy={27}
                  r={isCurrent ? 6.5 : 5}
                  fill={isCurrent || isPast ? "#ad4f20" : "#FFFFFF"}
                  stroke={isCurrent || isPast ? "#ad4f20" : "#af9f8e"}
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
              onClick={() => setActiveIndex(idx)}
              className={`group rounded-xl border px-3 py-2.5 text-left transition-all duration-200 ${
                isSelected
                  ? "border-[#ad4f20]/45 bg-[#ad4f20]/[0.05] shadow-[0_6px_16px_-10px_rgba(173,79,32,0.45)]"
                  : "border-[#16130f]/10 bg-[#FAF8F4] hover:border-[#16130f]/25 hover:bg-white"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`font-mono text-[10px] font-semibold ${
                    isSelected ? "text-[#ad4f20]" : "text-[#5f5244]"
                  }`}
                >
                  {stage.code}
                </span>
                <span className="font-mono text-[9px] text-[#5f5244] uppercase">
                  {stage.metricTag}
                </span>
              </div>
              <p className="mt-1 font-sans text-xs font-semibold text-[#16130f]">{stage.title}</p>
            </button>
          );
        })}
      </div>

      {/* Synchronized Stage Specification Readout */}
      <div className="mt-4 flex flex-col gap-2 rounded-xl border border-[#16130f]/10 bg-[#F6F4EF]/80 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="font-sans text-xs leading-relaxed text-[#3d352b]">{activeStage.summary}</p>
        <span className="shrink-0 font-mono text-[11px] font-medium text-[#1B7F5C]">
          {activeStage.guarantee}
        </span>
      </div>
    </section>
  );
}
