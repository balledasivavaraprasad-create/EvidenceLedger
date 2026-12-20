import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { EvidenceVerified as CheckCircle2, Provenance as FileText, ShieldAlert, Table2 } from "@/components/icons";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { ModalDialog } from "@/components/ui/ModalDialog";
import { Skeleton } from "@/components/ui/Skeleton";
import { StatusBadge, toneForReviewStatus } from "@/components/ui/StatusBadge";
import { ApiClientError } from "@/lib/api/client";
import type { EvidenceRecordDocument } from "@/lib/api/contracts";
import { papersApi } from "@/lib/api/papers";
import { useAuth } from "@/lib/auth/AuthContext";

export interface TraceabilityDrawerProps {
  recordId: string | null;
  onClose: () => void;
  onReviewed?: (updated: EvidenceRecordDocument) => void;
}

export function TraceabilityDrawer({ recordId, onClose, onReviewed }: TraceabilityDrawerProps) {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const isCurator = user?.role === "curator";

  const [reviewStatus, setReviewStatus] = useState<"schema_checked" | "flagged" | "curator_reviewed">(
    "curator_reviewed",
  );
  const [notes, setNotes] = useState("");
  const [reviewError, setReviewError] = useState<string | null>(null);

  const traceQuery = useQuery({
    queryKey: ["evidence-trace", recordId],
    queryFn: ({ signal }) => papersApi.getEvidenceTraceability(recordId ?? "", signal),
    enabled: Boolean(recordId),
  });

  const reviewMutation = useMutation({
    mutationFn: () => {
      if (!recordId) throw new Error("Missing evidence record ID");
      return papersApi.submitCuratorReview(recordId, reviewStatus, notes);
    },
    onSuccess: (updated) => {
      setReviewError(null);
      setNotes("");
      void queryClient.invalidateQueries({ queryKey: ["evidence-trace", recordId] });
      void queryClient.invalidateQueries({ queryKey: ["paper-evidence", updated.paper_id] });
      onReviewed?.(updated);
    },
    onError: (err) => {
      setReviewError(
        err instanceof ApiClientError ? err.detail : "Failed to save curator audit status.",
      );
    },
  });

  const data = traceQuery.data;
  const rec = data?.record;
  const chunk = data?.chunk;
  const sourceText = chunk?.text ?? "";
  const claimText = rec?.claim.verbatim_quote ?? "";
  const claimStart = claimText ? sourceText.indexOf(claimText) : -1;

  return (
    <ModalDialog
      open={Boolean(recordId)}
      onClose={onClose}
      title="Evidence source"
      subtitle={
        rec
          ? `${rec.source_evidence.location_label} · Page ${rec.source_evidence.page_number}`
          : "Loading grounded source provenance…"
      }
      surface="light"
      presentation="drawer"
    >
      {traceQuery.isLoading ? (
        <div className="space-y-4">
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-28 w-full" />
          <Skeleton className="h-32 w-full" />
        </div>
      ) : traceQuery.isError ? (
        <div role="alert" className="rounded-lg border border-[#B91C1C]/25 bg-[#FEF2F2] p-4 text-xs text-[#991B1B]">
          Could not load source evidence chunk for this record.
        </div>
      ) : rec ? (
        <div className="el-panel-reveal space-y-5 text-sm">
          {/* Stage 4: Original Source Coordinates & Table/Text */}
          <div className="rounded-xl border border-[#131313]/12 bg-[#FAF9F5] p-4">
            <div className="mb-2 flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold tracking-[0.08em] text-[#606060] uppercase">
                {chunk?.table_data ? (
                  <Table2 className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                Original source ({rec.source_evidence.location_label})
              </span>
              {rec.source_evidence.cell_id ? (
                <StatusBadge tone="obsidian">Cell {rec.source_evidence.cell_id}</StatusBadge>
              ) : null}
            </div>

            {chunk?.table_data ? (
              <div className="mt-2 overflow-x-auto rounded-lg border border-[#131313]/12 bg-white">
                <table className="w-full border-collapse text-left font-mono text-xs">
                  <thead>
                    <tr className="border-b border-[#131313]/10 bg-[#F4F2ED]">
                      {chunk.table_data.headers.map((header, idx) => (
                        <th key={idx} className="px-3 py-2 font-semibold text-[#131313]">
                          {header}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {chunk.table_data.rows.map((row, rIdx) => (
                      <tr key={rIdx} className="border-b border-[#131313]/6 last:border-b-0">
                        {row.map((cell, cIdx) => {
                          const cellRef = `r${rIdx}c${cIdx}`;
                          const isHighlighted =
                            rec.source_evidence.cell_id === cellRef ||
                            (rec.source_evidence.raw_cell_text &&
                              cell.includes(rec.source_evidence.raw_cell_text));
                          return (
                            <td
                              key={cIdx}
                              data-source-hit={isHighlighted || undefined}
                              className={`px-3 py-2 tabular-nums ${
                                isHighlighted
                                  ? "bg-[#606060]/14 font-semibold text-[#4d4d4d] ring-1 ring-inset ring-[#606060]"
                                  : "text-[#464646]"
                              }`}
                            >
                              {cell}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : chunk ? (
              <p className="rounded-lg border border-[#131313]/10 bg-white p-3 font-sans text-xs leading-relaxed text-[#464646]">
                {claimStart >= 0 ? <>{sourceText.slice(0, claimStart)}<mark data-source-hit>{claimText}</mark>{sourceText.slice(claimStart + claimText.length)}</> : sourceText}
              </p>
            ) : (
              <p className="font-sans text-xs text-[#626262]">
                Source snippet text: {rec.source_evidence.raw_cell_text || "Not attached."}
              </p>
            )}
          </div>

          {/* Stage 1: Research Claim */}
          <div className="rounded-xl border border-[#131313]/12 bg-[#FAF9F5] p-4">
            <div className="mb-2 flex items-center justify-between gap-2">
              <span className="font-mono text-[11px] font-semibold tracking-[0.08em] text-[#606060] uppercase">
                Linked research claim
              </span>
              <StatusBadge tone="cobalt">{rec.claim.claim_category}</StatusBadge>
            </div>
            <blockquote className="border-l-2 border-[#606060] pl-3 font-serif text-base italic leading-relaxed text-[#131313]">
              “{rec.claim.verbatim_quote}”
            </blockquote>
            <details className="mt-2 font-mono text-[11px] text-[#626262]"><summary>Claim coordinates</summary>
              Chunk: {rec.claim.chunk_id} · Char span [{rec.claim.char_span.join(", ")}]
            </details>
          </div>

          {/* Stage 2: Reported Measurement */}
          <div className="rounded-xl border border-[#131313]/12 bg-white p-4">
            <span className="mb-2 block font-mono text-[11px] font-semibold tracking-[0.08em] text-[#606060] uppercase">
              02 · Reported Measurement
            </span>
            <div className="flex flex-wrap items-baseline justify-between gap-3">
              <div>
                <p className="font-mono text-2xl font-semibold text-[#131313] tabular-nums">
                  {rec.measurement.numeric_value}{" "}
                  <span className="text-sm font-normal text-[#565656]">{rec.measurement.unit}</span>
                </p>
                <p className="font-sans text-xs text-[#565656]">
                  Metric: <strong className="font-mono">{rec.measurement.metric_name}</strong> ·{" "}
                  Aggregation: {rec.measurement.aggregation}
                </p>
              </div>
              {rec.measurement.speedup_multiplier ? (
                <StatusBadge tone="jade">
                  {rec.measurement.speedup_multiplier.toFixed(2)}× vs baseline
                </StatusBadge>
              ) : null}
            </div>
            {rec.measurement.baseline_description ? (
              <p className="mt-2 font-sans text-xs text-[#626262]">
                Baseline: {rec.measurement.baseline_description}
              </p>
            ) : null}
          </div>

          {/* Stage 3: Execution Condition Envelope */}
          <div className="rounded-xl border border-[#131313]/12 bg-white p-4">
            <span className="mb-3 block font-mono text-[11px] font-semibold tracking-[0.08em] text-[#606060] uppercase">
              03 · Experimental Condition Envelope
            </span>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 font-mono text-xs sm:grid-cols-3">
              <div>
                <dt className="text-[10px] text-[#727272] uppercase">Model</dt>
                <dd className="font-semibold text-[#131313]">{rec.conditions.model_name}</dd>
              </div>
              <div>
                <dt className="text-[10px] text-[#727272] uppercase">Precision</dt>
                <dd className="font-semibold text-[#131313]">{rec.conditions.precision}</dd>
              </div>
              <div>
                <dt className="text-[10px] text-[#727272] uppercase">Hardware SKU</dt>
                <dd className="font-semibold text-[#131313]">
                  {rec.conditions.hardware_sku || "Undisclosed"}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] text-[#727272] uppercase">ISL / OSL</dt>
                <dd className="font-semibold text-[#131313]">
                  {rec.conditions.isl ?? "?"} / {rec.conditions.osl ?? "?"}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] text-[#727272] uppercase">Batch Policy</dt>
                <dd className="font-semibold text-[#131313]">{rec.conditions.batch_policy}</dd>
              </div>
              <div>
                <dt className="text-[10px] text-[#727272] uppercase">Engine</dt>
                <dd className="font-semibold text-[#131313]">
                  {rec.conditions.serving_engine || "Unspecified"}
                </dd>
              </div>
            </dl>
          </div>

          {/* Stage 5: Extraction & Review History */}
          <div className="rounded-xl border border-[#131313]/12 bg-white p-4">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <span className="font-mono text-[11px] font-semibold tracking-[0.08em] text-[#606060] uppercase">
                05 · Extraction &amp; Audit History
              </span>
              <StatusBadge tone={toneForReviewStatus(rec.review_history.status)}>
                {rec.review_history.status.replace("_", " ")}
              </StatusBadge>
            </div>

            <div className="flex flex-wrap gap-3 font-mono text-xs">
              <span
                className={`inline-flex items-center gap-1 ${
                  rec.review_history.grounding_checks.value_found_in_source
                    ? "text-[#1B7F5C]"
                    : "text-[#B45309]"
                }`}
              >
                {rec.review_history.grounding_checks.value_found_in_source ? (
                  <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                Numeric value grounded
              </span>

              <span
                className={`inline-flex items-center gap-1 ${
                  rec.review_history.grounding_checks.quote_found_in_source
                    ? "text-[#1B7F5C]"
                    : "text-[#B45309]"
                }`}
              >
                {rec.review_history.grounding_checks.quote_found_in_source ? (
                  <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                Quote verified in chunk
              </span>
            </div>

            {rec.review_history.missing_fields.length > 0 ? (
              <p className="mt-2 font-sans text-xs text-[#92400E]">
                Undisclosed envelope fields: {rec.review_history.missing_fields.join(", ")}
              </p>
            ) : null}

            {rec.review_history.reviewer_notes ? (
              <p className="mt-2 rounded bg-[#F9F7F1] px-3 py-2 font-mono text-[11px] text-[#464646]">
                {rec.review_history.reviewer_notes}
              </p>
            ) : null}

            {isCurator ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  reviewMutation.mutate();
                }}
                className="mt-4 space-y-3 border-t border-[#131313]/10 pt-3"
              >
                <p className="font-sans text-xs font-semibold text-[#131313]">
                  Curator Audit Action
                </p>
                {reviewError ? (
                  <p role="alert" className="font-sans text-xs text-[#B91C1C]">
                    {reviewError}
                  </p>
                ) : null}
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    aria-label="Audit status"
                    value={reviewStatus}
                    onChange={(e) =>
                      setReviewStatus(
                        e.target.value as "schema_checked" | "flagged" | "curator_reviewed",
                      )
                    }
                    className="rounded-lg border border-[#131313]/18 bg-white px-3 py-1.5 font-sans text-xs text-[#131313]"
                  >
                    <option value="curator_reviewed">Curator Reviewed</option>
                    <option value="schema_checked">Schema Checked</option>
                    <option value="flagged">Flagged for discrepancy</option>
                  </select>
                  <input
                    type="text"
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Optional curator audit note…"
                    className="min-w-[180px] flex-1 rounded-lg border border-[#131313]/18 bg-white px-3 py-1.5 font-sans text-xs text-[#131313]"
                  />
                  <Button type="submit" variant="cobalt" size="sm" loading={reviewMutation.isPending}>
                    Save Audit
                  </Button>
                </div>
              </form>
            ) : null}
          </div>
        </div>
      ) : null}
    </ModalDialog>
  );
}
