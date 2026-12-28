import { useMemo, useState } from "react";

interface RunLike {
  status: string;
}

interface ArchiveAnalyticsChartProps {
  runs: RunLike[];
}

const STATUS_BUCKETS = [
  { key: "completed", label: "Completed", color: "#28745B" },
  { key: "partial", label: "Partial", color: "#A88B5C" },
  { key: "failed", label: "Failed", color: "#991B1B" },
  { key: "insufficient_evidence", label: "Insufficient evidence", color: "#775B30" },
  { key: "cancelled", label: "Cancelled", color: "#585858" },
  { key: "active", label: "Queued / Running", color: "#555555" },
] as const;

/**
 * Accessible archive bar visualization backed strictly
 * by real user research run statuses (zero fabricated metrics).
 */
export function ArchiveAnalyticsChart({ runs }: ArchiveAnalyticsChartProps) {
  const [hoveredKey, setHoveredKey] = useState<string | null>(null);

  const counts = useMemo(() => {
    const map: Record<string, number> = {
      completed: 0,
      partial: 0,
      failed: 0,
      insufficient_evidence: 0,
      cancelled: 0,
      active: 0,
    };
    for (const run of runs) {
      const s = run.status.toLowerCase();
      if (s === "completed") map.completed += 1;
      else if (s === "partially_completed") map.partial += 1;
      else if (s === "failed") map.failed += 1;
      else if (s === "insufficient_evidence") map.insufficient_evidence += 1;
      else if (s === "cancelled") map.cancelled += 1;
      else map.active += 1;
    }
    return map;
  }, [runs]);

  const maxCount = Math.max(1, ...Object.values(counts));
  const hoveredBucket = STATUS_BUCKETS.find((b) => b.key === hoveredKey);

  return (
    <section
      aria-label="Research run distribution"
      className="rounded-xl border border-[#D9D7D0] bg-[#FCFBF8] p-5"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-mono text-[10px] font-medium tracking-[0.12em] text-[#585858] uppercase">
            Archive Distribution
          </p>
          <h2 className="mt-0.5 font-serif text-lg text-[#171717]">
            Research Runs by Completion State ({runs.length})
          </h2>
        </div>
        <div
          aria-live="polite"
          className="font-mono text-xs text-[#585858] tabular-nums"
        >
          {hoveredBucket
            ? `${hoveredBucket.label}: ${counts[hoveredBucket.key]} run(s)`
            : `Total recorded: ${runs.length}`}
        </div>
      </div>

      {runs.length === 0 ? (
        <p className="py-4 font-sans text-xs text-[#585858]">
          Run a synthesis to see your actual completion distribution here.
        </p>
      ) : (
        <div className="space-y-3">
          {STATUS_BUCKETS.map((bucket) => {
            const val = counts[bucket.key];
            const pct = Math.round((val / maxCount) * 100);
            return (
              <div
                key={bucket.key}
                onMouseEnter={() => setHoveredKey(bucket.key)}
                onFocus={() => setHoveredKey(bucket.key)}
                onBlur={() => setHoveredKey(null)}
                tabIndex={0}
                aria-label={bucket.label + ": " + val + " runs"}
                onMouseLeave={() => setHoveredKey(null)}
                className="grid grid-cols-12 items-center gap-3"
              >
                <span className="col-span-4 font-mono text-[11px] text-[#585858] sm:col-span-3">
                  {bucket.label}
                </span>
                <div className="col-span-6 h-2.5 overflow-hidden rounded-full bg-[#ECEAE4] sm:col-span-8">
                  <div
                    className="h-full rounded-full transition-[width] duration-300 ease-out"
                    style={{
                      width: `${val === 0 ? 0 : Math.max(4, pct)}%`,
                      backgroundColor: bucket.color,
                    }}
                  />
                </div>
                <span className="col-span-2 text-right font-mono text-xs font-semibold text-[#171717] tabular-nums sm:col-span-1">
                  {val}
                </span>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
