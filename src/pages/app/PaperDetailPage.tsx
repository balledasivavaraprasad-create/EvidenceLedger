import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeft, Database, ExternalLink, FileDown } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { CardSkeleton, Skeleton } from "@/components/ui/Skeleton";
import { StatusBadge, toneForReviewStatus } from "@/components/ui/StatusBadge";
import { TraceabilityDrawer } from "@/components/workspace/TraceabilityDrawer";
import { ApiClientError } from "@/lib/api/client";
import type { PrecisionOption } from "@/lib/api/contracts";
import { papersApi } from "@/lib/api/papers";

export function PaperDetailPage() {
  const { paperId = "" } = useParams();
  const queryClient = useQueryClient();

  const [precisionFilter, setPrecisionFilter] = useState<PrecisionOption | "">("");
  const [selectedRecordId, setSelectedRecordId] = useState<string | null>(null);
  const [ingestError, setIngestError] = useState<string | null>(null);
  const [ingestSummary, setIngestSummary] = useState<string | null>(null);

  const paperQuery = useQuery({
    queryKey: ["paper", paperId],
    queryFn: ({ signal }) => papersApi.getPaper(paperId, signal),
    enabled: Boolean(paperId),
  });

  const evidenceQuery = useQuery({
    queryKey: ["paper-evidence", paperId, precisionFilter],
    queryFn: ({ signal }) =>
      papersApi.getPaperEvidence(
        paperId,
        { precision: precisionFilter || undefined },
        signal,
      ),
    enabled: Boolean(paperId),
  });

  const ingestMutation = useMutation({
    mutationFn: () => papersApi.ingestPaper(paperId),
    onSuccess: (res) => {
      setIngestError(null);
      setIngestSummary(
        `Ingested ${res.records_count} evidence records (${res.schema_checked_count} schema-checked, ${res.flagged_count} flagged).`,
      );
      void queryClient.invalidateQueries({ queryKey: ["paper-evidence", paperId] });
    },
    onError: (err) => {
      setIngestError(
        err instanceof ApiClientError ? err.detail : "Extraction pipeline failed for this paper.",
      );
    },
  });

  const paper = paperQuery.data;
  const records = evidenceQuery.data ?? [];

  if (paperQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <CardSkeleton />
        <CardSkeleton />
      </div>
    );
  }

  if (paperQuery.isError || !paper) {
    return (
      <div className="rounded-xl border border-[#B91C1C]/25 bg-white p-6">
        <p className="font-sans text-sm font-semibold text-[#991B1B]">Paper not found</p>
        <Link to="/app/search" className="mt-2 inline-block font-sans text-xs text-[#2563EB] hover:underline">
          ← Back to Search &amp; Discovery
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <Link
        to="/app/search"
        className="inline-flex items-center gap-1.5 font-sans text-xs font-medium text-[#3D4756] hover:text-[#0E141B]"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
        <span>Back to Discovery</span>
      </Link>

      {paper.retraction.is_retracted ? (
        <div
          role="alert"
          className="flex items-start gap-3 rounded-xl border border-[#B91C1C]/40 bg-[#FEF2F2] p-4 text-[#991B1B]"
        >
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
          <div className="space-y-1">
            <p className="font-sans text-sm font-semibold">Retraction Notice Active</p>
            <p className="font-sans text-xs">
              This publication carries an active retraction record (
              {paper.retraction.notice_source || "Registry check"}). Compare or cite with caution.
            </p>
          </div>
        </div>
      ) : null}

      {/* Paper Metadata Folio Header */}
      <section className="rounded-2xl border border-[#0E141B]/12 bg-white p-6 shadow-2xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              {paper.year ? <StatusBadge>{paper.year}</StatusBadge> : null}
              <StatusBadge tone="cobalt">{paper.publication_type}</StatusBadge>
              {paper.identifiers.arxiv_id ? (
                <StatusBadge tone="obsidian">arXiv:{paper.identifiers.arxiv_id}</StatusBadge>
              ) : null}
              {paper.identifiers.doi ? (
                <StatusBadge tone="neutral">DOI:{paper.identifiers.doi}</StatusBadge>
              ) : null}
            </div>

            <h1 className="max-w-3xl font-sans text-2xl font-semibold leading-snug tracking-[-0.02em] text-[#0E141B]">
              {paper.title}
            </h1>
            <p className="font-sans text-xs text-[#4D5768]">
              {paper.authors.map((a) => a.name).join(", ") || "Unknown authors"}
              {paper.venue ? ` · ${paper.venue}` : ""}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {paper.oa_status.oa_url ? (
              <a
                href={paper.oa_status.oa_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border border-[#0E141B]/16 bg-[#FAF9F5] px-3.5 font-sans text-xs font-medium text-[#0E141B] hover:border-[#2563EB]"
              >
                <FileDown className="h-3.5 w-3.5 text-[#2563EB]" aria-hidden="true" />
                <span>Open Access PDF</span>
                <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>
            ) : null}

            <Button
              type="button"
              variant="cobalt"
              size="md"
              loading={ingestMutation.isPending}
              leftIcon={<Database className="h-4 w-4" />}
              onClick={() => ingestMutation.mutate()}
            >
              Extract Evidence
            </Button>
          </div>
        </div>

        {paper.abstract ? (
          <p className="mt-4 border-t border-[#0E141B]/8 pt-4 font-sans text-sm leading-relaxed text-[#3D4756]">
            {paper.abstract}
          </p>
        ) : null}

        {ingestSummary ? (
          <p
            role="status"
            className="mt-4 rounded-lg border border-[#1B7F5C]/30 bg-[#ECFDF5] px-4 py-2.5 font-sans text-xs text-[#146448]"
          >
            {ingestSummary}
          </p>
        ) : null}
        {ingestError ? (
          <p
            role="alert"
            className="mt-4 rounded-lg border border-[#B91C1C]/30 bg-[#FEF2F2] px-4 py-2.5 font-sans text-xs text-[#991B1B]"
          >
            {ingestError}
          </p>
        ) : null}
      </section>

      {/* Extracted Evidence Records */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-sans text-base font-semibold text-[#0E141B]">
            Grounded Experimental Claims ({records.length})
          </h2>
          <select
            aria-label="Filter evidence by precision"
            value={precisionFilter}
            onChange={(e) => setPrecisionFilter(e.target.value as PrecisionOption | "")}
            className="rounded-lg border border-[#0E141B]/16 bg-white px-3 py-1.5 font-mono text-xs text-[#0E141B]"
          >
            <option value="">All precisions</option>
            <option value="BF16">BF16</option>
            <option value="FP16">FP16</option>
            <option value="FP8">FP8</option>
            <option value="INT8">INT8</option>
            <option value="INT4">INT4</option>
          </select>
        </div>

        {evidenceQuery.isLoading ? (
          <CardSkeleton />
        ) : records.length === 0 ? (
          <div className="rounded-xl border border-dashed border-[#0E141B]/20 bg-white p-7 text-center font-sans text-xs text-[#586375]">
            No extracted evidence records for this paper yet. Click <strong>Extract Evidence</strong>{" "}
            above to run the grounded LangGraph extractor.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {records.map((rec) => (
              <article
                key={rec._id}
                className="flex flex-col justify-between space-y-4 rounded-xl border border-[#0E141B]/12 bg-white p-5 transition-colors hover:border-[#2563EB]/45"
              >
                <div className="space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <StatusBadge tone={toneForReviewStatus(rec.review_history.status)}>
                      {rec.review_history.status.replace("_", " ")}
                    </StatusBadge>
                    <span className="font-mono text-[11px] text-[#586375]">
                      {rec.source_evidence.location_label} (p.{rec.source_evidence.page_number})
                    </span>
                  </div>

                  <p className="font-mono text-xl font-semibold text-[#0E141B] tabular-nums">
                    {rec.measurement.metric_name}: {rec.measurement.numeric_value}{" "}
                    <span className="text-xs font-normal text-[#4D5768]">
                      {rec.measurement.unit}
                    </span>
                  </p>

                  <p className="font-serif text-sm italic leading-relaxed text-[#3D4756]">
                    “{rec.claim.verbatim_quote}”
                  </p>
                </div>

                <div className="space-y-3 border-t border-[#0E141B]/8 pt-3">
                  <p className="font-mono text-[11px] text-[#4D5768]">
                    {rec.conditions.model_name} · {rec.conditions.precision} ·{" "}
                    {rec.conditions.hardware_sku || "Hardware?"} · ISL/OSL{" "}
                    {rec.conditions.isl ?? "?"}/{rec.conditions.osl ?? "?"}
                  </p>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => setSelectedRecordId(rec._id)}
                    className="w-full"
                  >
                    Inspect 5-Stage Traceability
                  </Button>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <TraceabilityDrawer
        recordId={selectedRecordId}
        onClose={() => setSelectedRecordId(null)}
      />
    </div>
  );
}
