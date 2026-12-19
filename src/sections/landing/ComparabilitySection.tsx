import { FOLIO_CHAPTERS } from "@/data/chapters";
import { useRef, useState } from "react";
import { ParetoFrontierCanvas } from "@/components/visuals/ParetoFrontierCanvas";
import {
  ILLUSTRATIVE_PARETO_POINTS,
  type PrecisionFilter,
  type WorkloadRegime,
} from "@/data/landingData";
import { useRevealHeading } from "@/motion/useChapterMotion";

const PRECISIONS: PrecisionFilter[] = ["all", "BF16", "FP8", "INT4"];

export function ComparabilitySection() {
  const [regime, setRegime] = useState<WorkloadRegime>("short-chat");
  const [precisionFilter, setPrecisionFilter] = useState<PrecisionFilter>("all");
  const [selectedId, setSelectedId] = useState("run-b");

  const sectionRef = useRef<HTMLElement>(null);
  const headingRef = useRef<HTMLHeadingElement>(null);

  useRevealHeading(sectionRef, headingRef);

  const selectedPoint =
    ILLUSTRATIVE_PARETO_POINTS.find((pt) => pt.id === selectedId) ?? ILLUSTRATIVE_PARETO_POINTS[0];
  const selectedCoord = selectedPoint.coords[regime];

  return (
    <section
      id="comparability"
      ref={sectionRef}
      data-chapter-id="comparability"
      aria-labelledby="comparability-heading"
      className="relative bg-[#f8f8f8] py-24 text-[#131313] sm:py-32"
    >
      <div className="folio-container space-y-12">
        <div className="grid grid-cols-1 items-end gap-8 border-b border-[#131313]/12 pb-8 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-7">
            <span className="block font-mono text-xs tracking-[0.14em] text-[#606060] uppercase">
              {FOLIO_CHAPTERS.find((chapter) => chapter.id === "comparability")?.number} · Condition-Gated Comparison
            </span>
            <h2
              id="comparability-heading"
              ref={headingRef}
              className="font-sans text-[clamp(1.9rem,3.8vw,3.15rem)] leading-[1.08] font-semibold tracking-[-0.03em]"
            >
              Compare results only under matched conditions.
            </h2>
          </div>

          <div className="space-y-3 lg:col-span-5">
            <p className="font-sans text-sm leading-relaxed text-[#545454] sm:text-base">
              Instead of mixing incompatible benchmarks into a single leaderboard, EvidenceLedger plots condition-matched Pareto frontiers and excludes mismatched batching regimes.
            </p>
            <div className="inline-block border border-[#131313]/18 bg-white px-3 py-1 font-mono text-[11px] tracking-[0.08em] text-[#545454] uppercase">
              Illustrative benchmark data · Not measured paper figures
            </div>
          </div>
        </div>

        {/* Interactive Filter Controls */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Workload regime">
            <button
              type="button"
              onClick={() => setRegime("short-chat")}
              aria-pressed={regime === "short-chat"}
              className={`min-h-[44px] rounded-full border px-4 font-mono text-xs transition-colors ${
                regime === "short-chat"
                  ? "border-[#131313] bg-[#131313] text-[#f8f8f8]"
                  : "border-[#131313]/18 bg-white text-[#131313]/80 hover:border-[#606060]"
              }`}
            >
              Short Chat (ISL 512 / OSL 128)
            </button>
            <button
              type="button"
              onClick={() => setRegime("long-context")}
              aria-pressed={regime === "long-context"}
              className={`min-h-[44px] rounded-full border px-4 font-mono text-xs transition-colors ${
                regime === "long-context"
                  ? "border-[#131313] bg-[#131313] text-[#f8f8f8]"
                  : "border-[#131313]/18 bg-white text-[#131313]/80 hover:border-[#606060]"
              }`}
            >
              Long Context (ISL 16384 / OSL 512)
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Precision filter">
            {PRECISIONS.map((prec) => (
              <button
                key={prec}
                type="button"
                onClick={() => setPrecisionFilter(prec)}
                aria-pressed={precisionFilter === prec}
                className={`min-h-[40px] rounded-full border px-3.5 font-mono text-xs uppercase transition-colors ${
                  precisionFilter === prec
                    ? "border-[#606060] bg-[#606060] text-white"
                    : "border-[#131313]/16 bg-white text-[#545454] hover:border-[#606060]"
                }`}
              >
                {prec === "all" ? "All Dtypes" : prec}
              </button>
            ))}
          </div>
        </div>

        {/* High-DPI Interactive Canvas Frontier + Side Run Selector */}
        <div className="grid grid-cols-1 gap-8 border-y border-[#131313]/12 py-8 lg:grid-cols-12">
          <div className="min-w-0 lg:col-span-8">
            <ParetoFrontierCanvas
              regime={regime}
              precisionFilter={precisionFilter}
              selectedId={selectedId}
              onSelectPoint={setSelectedId}
            />
          </div>

          <div className="flex flex-col justify-between gap-6 border-t border-[#131313]/12 pt-6 lg:col-span-4 lg:border-t-0 lg:border-l lg:pt-0 lg:pl-8">
            <div className="space-y-4">
              <div className="flex items-center justify-between font-mono text-[11px] tracking-[0.12em] text-[#545454] uppercase">
                <span>Selected Specimen</span>
                <span
                  className={
                    selectedPoint.compatible ? "text-[#0C6F4E]" : "text-[#9A5104]"
                  }
                >
                  {selectedPoint.compatible ? "Envelope matched" : "Regime mismatch"}
                </span>
              </div>

              <h3 className="font-serif text-2xl text-[#131313]">{selectedPoint.name}</h3>

              <dl className="grid grid-cols-2 gap-4 border-y border-[#131313]/12 py-4 font-mono text-xs">
                <div>
                  <dt className="text-[#545454]">Decode TPOT</dt>
                  <dd className="tabular-nums mt-1 text-base font-medium text-[#131313]">
                    {selectedCoord.tpotMs} ms/tok
                  </dd>
                </div>
                <div>
                  <dt className="text-[#545454]">Throughput / GPU</dt>
                  <dd className="tabular-nums mt-1 text-base font-medium text-[#606060]">
                    {selectedCoord.throughputPerGpu} tok/s
                  </dd>
                </div>
                <div>
                  <dt className="text-[#545454]">TTFT Delay</dt>
                  <dd className="tabular-nums mt-1 text-sm text-[#131313]">
                    {selectedCoord.ttftMs} ms
                  </dd>
                </div>
                <div>
                  <dt className="text-[#545454]">Batch Policy</dt>
                  <dd className="mt-1 text-sm text-[#131313]">{selectedPoint.batchPolicy}</dd>
                </div>
              </dl>

              {selectedPoint.reasonIfIncompatible && (
                <p className="border-l-2 border-[#C26A0A] bg-[#C26A0A]/8 px-3 py-2 font-sans text-xs leading-relaxed text-[#92400E]">
                  {selectedPoint.reasonIfIncompatible}
                </p>
              )}
            </div>

            {/* Direct clickable run index */}
            <div className="space-y-1.5">
              <span className="block font-mono text-[10px] tracking-[0.12em] text-[#545454] uppercase">
                Inspect Run Directly
              </span>
              <div className="flex flex-wrap gap-1.5">
                {ILLUSTRATIVE_PARETO_POINTS.map((pt) => (
                  <button
                    key={pt.id}
                    type="button"
                    onClick={() => setSelectedId(pt.id)}
                    className={`min-h-[36px] rounded border px-2.5 font-mono text-[11px] uppercase transition-colors ${
                      pt.id === selectedId
                        ? "border-[#131313] bg-[#131313] text-white"
                        : "border-[#131313]/16 bg-white text-[#545454] hover:border-[#606060]"
                    }`}
                  >
                    {pt.id}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Accessible screen-reader data mirror */}
        <div className="sr-only">
          <table>
            <caption>Illustrative Pareto frontier dataset for {regime}</caption>
            <thead>
              <tr>
                <th>Run</th>
                <th>Precision</th>
                <th>Batch Policy</th>
                <th>TPOT ms/tok</th>
                <th>Throughput tok/s/GPU</th>
              </tr>
            </thead>
            <tbody>
              {ILLUSTRATIVE_PARETO_POINTS.map((pt) => (
                <tr key={pt.id}>
                  <td>{pt.name}</td>
                  <td>{pt.precision}</td>
                  <td>{pt.batchPolicy}</td>
                  <td>{pt.coords[regime].tpotMs}</td>
                  <td>{pt.coords[regime].throughputPerGpu}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}
