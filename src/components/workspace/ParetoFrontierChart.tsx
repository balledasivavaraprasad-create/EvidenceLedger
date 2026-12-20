import { AlertTriangle, CheckCircle2 } from "@/components/icons";
import { useState } from "react";
import { StatusBadge } from "@/components/ui/StatusBadge";
import type { ParetoFrontierResponse, ParetoPointResult } from "@/lib/api/contracts";

export interface ParetoFrontierChartProps {
  frontier: ParetoFrontierResponse;
}

export function ParetoFrontierChart({ frontier }: ParetoFrontierChartProps) {
  const allPoints = [...frontier.compatible_points, ...frontier.excluded_points];
  const [selectedPoint, setSelectedPoint] = useState<ParetoPointResult | null>(
    frontier.compatible_points[0] ?? frontier.excluded_points[0] ?? null,
  );

  if (allPoints.length === 0) {
    return (
      <div className="rounded-xl border border-[#131313]/12 bg-white p-6 text-center font-sans text-sm text-[#565656]">
        No matching measurement points found for the selected axes.
      </div>
    );
  }

  const width = 680;
  const height = 340;
  const pad = { top: 28, right: 30, bottom: 48, left: 64 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const xs = allPoints.map((p) => p.x_value);
  const ys = allPoints.map((p) => p.y_value);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);

  const spanX = Math.max(1, (maxX - minX) * 1.15);
  const spanY = Math.max(1, (maxY - minY) * 1.15);
  const originX = Math.max(0, minX - spanX * 0.08);
  const originY = Math.max(0, minY - spanY * 0.08);

  const scaleX = (v: number) => pad.left + ((v - originX) / spanX) * plotW;
  const scaleY = (v: number) => pad.top + plotH - ((v - originY) / spanY) * plotH;

  const frontierPts = frontier.compatible_points
    .filter((p) => p.on_frontier)
    .sort((a, b) => a.x_value - b.x_value);

  const frontierPath =
    frontierPts.length > 1
      ? frontierPts
          .map((p, idx) => `${idx === 0 ? "M" : "L"} ${scaleX(p.x_value).toFixed(1)} ${scaleY(p.y_value).toFixed(1)}`)
          .join(" ")
      : "";

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
      <div className="rounded-xl border border-[#131313]/12 bg-white p-4 lg:col-span-8">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="font-sans text-sm font-semibold text-[#131313]">
              Condition-Checked Frontier ({frontier.x_metric} vs {frontier.y_metric})
            </h3>
            <p className="font-mono text-[11px] text-[#626262]">
              Reference: {frontier.reference_conditions.model_name} ·{" "}
              {frontier.reference_conditions.hardware_sku || "Hardware?"} ·{" "}
              {frontier.reference_conditions.precision}
            </p>
          </div>
          <div className="flex items-center gap-3 font-mono text-[11px]">
            <span className="inline-flex items-center gap-1.5 text-[#4d4d4d]">
              <span className="h-2.5 w-2.5 rounded-full bg-[#606060]" aria-hidden="true" />
              Pareto ({frontier.compatible_points.length} compatible)
            </span>
            <span className="inline-flex items-center gap-1.5 text-[#92400E]">
              <span className="h-2.5 w-2.5 rounded-full border border-dashed border-[#B45309] bg-[#FEF3C7]" aria-hidden="true" />
              Excluded ({frontier.excluded_points.length})
            </span>
          </div>
        </div>

        <svg
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-label={`Pareto comparison plot of ${frontier.x_metric} versus ${frontier.y_metric}`}
          className="h-auto w-full select-none"
        >
          {/* Architectural grid */}
          {[0.25, 0.5, 0.75, 1].map((t) => {
            const y = pad.top + plotH * (1 - t);
            const val = originY + spanY * t;
            return (
              <g key={t}>
                <line
                  x1={pad.left}
                  y1={y}
                  x2={width - pad.right}
                  y2={y}
                  stroke="#131313"
                  strokeOpacity={0.08}
                />
                <text
                  x={pad.left - 8}
                  y={y + 3}
                  textAnchor="end"
                  className="fill-[#727272] font-mono text-[10px]"
                >
                  {val.toFixed(0)}
                </text>
              </g>
            );
          })}

          {/* Axes */}
          <line
            x1={pad.left}
            y1={pad.top}
            x2={pad.left}
            y2={pad.top + plotH}
            stroke="#131313"
            strokeOpacity={0.25}
          />
          <line
            x1={pad.left}
            y1={pad.top + plotH}
            x2={width - pad.right}
            y2={pad.top + plotH}
            stroke="#131313"
            strokeOpacity={0.25}
          />

          {/* Axis Labels */}
          <text
            x={pad.left + plotW / 2}
            y={height - 10}
            textAnchor="middle"
            className="fill-[#464646] font-mono text-[11px]"
          >
            {frontier.x_metric} (lower is faster → left)
          </text>

          {/* Pareto Frontier Polyline */}
          {frontierPath ? (
            <path
              d={frontierPath}
              fill="none"
              stroke="#606060"
              strokeWidth="2.2"
              strokeLinejoin="round"
            />
          ) : null}

          {/* All Points */}
          {allPoints.map((pt) => {
            const cx = scaleX(pt.x_value);
            const cy = scaleY(pt.y_value);
            const isSelected = selectedPoint?.x_record_id === pt.x_record_id && selectedPoint?.y_record_id === pt.y_record_id;
            const fill = !pt.compatible
              ? "#FDE68A"
              : pt.on_frontier
                ? "#606060"
                : "#a1a1a1";
            const stroke = !pt.compatible ? "#B45309" : pt.on_frontier ? "#3a3a3a" : "#535353";

            return (
              <g key={`${pt.x_record_id}-${pt.y_record_id}`}>
                <circle
                  cx={cx}
                  cy={cy}
                  r={isSelected ? 8.5 : 6.5}
                  fill={fill}
                  stroke={isSelected ? "#131313" : stroke}
                  strokeWidth={isSelected ? 2.5 : 1.5}
                  strokeDasharray={pt.compatible ? undefined : "2.5 2"}
                  className="cursor-pointer transition-all duration-150"
                  onClick={() => setSelectedPoint(pt)}
                />
                <text
                  x={cx + 9}
                  y={cy + 3}
                  className="pointer-events-none fill-[#131313] font-mono text-[10px]"
                >
                  {pt.label}
                </text>
              </g>
            );
          })}
        </svg>

        {/* Keyboard-accessible point buttons */}
        <div className="mt-3 flex flex-wrap gap-1.5 border-t border-[#131313]/8 pt-3">
          {allPoints.map((pt) => {
            const isSelected = selectedPoint?.x_record_id === pt.x_record_id;
            return (
              <button
                key={`btn-${pt.x_record_id}-${pt.y_record_id}`}
                type="button"
                onClick={() => setSelectedPoint(pt)}
                className={`rounded-md border px-2.5 py-1 font-mono text-[11px] transition-colors ${
                  isSelected
                    ? "border-[#606060] bg-[#606060]/10 font-semibold text-[#4d4d4d]"
                    : "border-[#131313]/12 bg-[#FAF9F5] text-[#464646] hover:border-[#606060]/40"
                }`}
              >
                {pt.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Selected Point Condition Inspector */}
      <aside className="rounded-xl border border-[#131313]/12 bg-[#FAF9F5] p-4 lg:col-span-4">
        {selectedPoint ? (
          <div className="space-y-3">
            <div className="flex items-start justify-between gap-2">
              <h4 className="font-sans text-sm font-semibold text-[#131313]">
                {selectedPoint.label}
              </h4>
              {selectedPoint.compatible ? (
                <StatusBadge tone={selectedPoint.on_frontier ? "cobalt" : "jade"}>
                  {selectedPoint.on_frontier ? "On Frontier" : "Compatible"}
                </StatusBadge>
              ) : (
                <StatusBadge tone="amber">Excluded</StatusBadge>
              )}
            </div>

            <div className="grid grid-cols-2 gap-2 rounded-lg border border-[#131313]/10 bg-white p-3 font-mono text-xs tabular-nums">
              <div>
                <p className="text-[10px] text-[#727272]">{frontier.x_metric}</p>
                <p className="text-base font-semibold text-[#131313]">{selectedPoint.x_value}</p>
              </div>
              <div>
                <p className="text-[10px] text-[#727272]">{frontier.y_metric}</p>
                <p className="text-base font-semibold text-[#131313]">{selectedPoint.y_value}</p>
              </div>
            </div>

            <div className="space-y-1 font-mono text-[11px] text-[#565656]">
              <p>Model: {selectedPoint.conditions.model_name}</p>
              <p>Hardware: {selectedPoint.conditions.hardware_sku || "Undisclosed"}</p>
              <p>Precision: {selectedPoint.conditions.precision}</p>
              <p>
                ISL/OSL: {selectedPoint.conditions.isl ?? "?"} /{" "}
                {selectedPoint.conditions.osl ?? "?"}
              </p>
            </div>

            {selectedPoint.mismatch_reasons.length > 0 ? (
              <div className="space-y-1.5 rounded-lg border border-[#B45309]/30 bg-[#FEF3C7]/60 p-3">
                <p className="inline-flex items-center gap-1 font-sans text-xs font-semibold text-[#92400E]">
                  <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                  Incompatible Conditions
                </p>
                <ul className="list-disc space-y-1 pl-4 font-sans text-xs text-[#78350F]">
                  {selectedPoint.mismatch_reasons.map((r, idx) => (
                    <li key={idx}>{r}</li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="inline-flex items-center gap-1.5 font-sans text-xs text-[#1B7F5C]">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                Envelope matches reference baseline constraints.
              </p>
            )}

            {selectedPoint.undisclosed_warnings.length > 0 ? (
              <div className="space-y-1 rounded-lg border border-[#131313]/12 bg-white p-2.5 font-sans text-[11px] text-[#626262]">
                <p className="font-semibold text-[#131313]">Disclosure Warnings</p>
                {selectedPoint.undisclosed_warnings.map((w, idx) => (
                  <p key={idx}>• {w}</p>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}
      </aside>
    </div>
  );
}
