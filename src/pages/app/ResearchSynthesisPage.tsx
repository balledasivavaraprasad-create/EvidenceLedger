import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, ArrowLeft, CheckCircle2, Loader2, StopCircle } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge, toneForReviewStatus } from "@/components/ui/StatusBadge";
import { TraceabilityDrawer } from "@/components/workspace/TraceabilityDrawer";
import type { ResearchRunStageEvent } from "@/lib/api/contracts";
import { workspacesApi } from "@/lib/api/workspaces";

export function ResearchSynthesisPage() {
  const { researchId = "" } = useParams();
  const queryClient = useQueryClient();

  const [streamStages, setStreamStages] = useState<ResearchRunStageEvent[]>([]);
  const [selectedRecordId, setSelectedRecordId] = useState<string | null>(null);
  const lastSeqRef = useRef<number>(0);

  const runQuery = useQuery({
    queryKey: ["research-run", researchId],
    queryFn: ({ signal }) => workspacesApi.getRun(researchId, signal),
    enabled: Boolean(researchId),
  });

  const run = runQuery.data;

  useEffect(() => {
    if (!run) return;
    setStreamStages(run.stages);
    const maxSeq = run.stages.reduce((acc, s) => Math.max(acc, s.seq), 0);
    lastSeqRef.current = maxSeq;

    if (run.status === "running" || run.status === "waiting") {
      const unsubscribe = workspacesApi.subscribeRunStream(
        run._id,
        {
          onStage: (stage) => {
            lastSeqRef.current = Math.max(lastSeqRef.current, stage.seq);
            setStreamStages((prev) => {
              const filtered = prev.filter((item) => item.seq !== stage.seq);
              return [...filtered, stage].sort((a, b) => a.seq - b.seq);
            });
          },
          onDone: () => {
            void queryClient.invalidateQueries({ queryKey: ["research-run", researchId] });
            void queryClient.invalidateQueries({ queryKey: ["research-runs"] });
          },
        },
        lastSeqRef.current,
      );
      return unsubscribe;
    }
    return undefined;
  }, [run, researchId, queryClient]);

  const cancelMutation = useMutation({
    mutationFn: () => workspacesApi.cancelRun(researchId),
    onSuccess: (updated) => {
      queryClient.setQueryData(["research-run", researchId], updated);
      void queryClient.invalidateQueries({ queryKey: ["research-runs"] });
    },
  });

  if (runQuery.isLoading) {
    return (
      <div className="space-y-4">
        <CardSkeleton />
        <CardSkeleton />
      </div>
    );
  }

  if (runQuery.isError || !run) {
    return (
      <div className="rounded-xl border border-[#B91C1C]/25 bg-white p-6">
        <p className="font-sans text-sm font-semibold text-[#991B1B]">
          Research synthesis run not found
        </p>
        <Link to="/app/history" className="mt-2 inline-block font-sans text-xs text-[#2563EB] hover:underline">
          ← Back to History
        </Link>
      </div>
    );
  }

  const displayStages = streamStages.length > 0 ? streamStages : run.stages;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/app/history"
          className="inline-flex items-center gap-1.5 font-sans text-xs font-medium text-[#3D4756] hover:text-[#0E141B]"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Back to History</span>
        </Link>

        {run.status === "running" || run.status === "waiting" ? (
          <Button
            type="button"
            variant="danger"
            size="sm"
            loading={cancelMutation.isPending}
            leftIcon={<StopCircle className="h-3.5 w-3.5" />}
            onClick={() => cancelMutation.mutate()}
          >
            Cancel Run
          </Button>
        ) : null}
      </div>

      {/* Question & Status Header */}
      <section className="rounded-2xl border border-[#0E141B]/12 bg-white p-6 shadow-2xs">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1.5">
            <span className="font-mono text-[11px] font-medium tracking-[0.12em] text-[#2563EB] uppercase">
              Research Synthesis Run · {run._id}
            </span>
            <h1 className="font-sans text-xl font-semibold text-[#0E141B] sm:text-2xl">
              {run.question}
            </h1>
          </div>
          <StatusBadge
            tone={
              run.status === "completed"
                ? "jade"
                : run.status === "partially_completed"
                  ? "amber"
                  : run.status === "cancelled" || run.status === "failed"
                    ? "crimson"
                    : "cobalt"
            }
          >
            {run.status.replace("_", " ")}
          </StatusBadge>
        </div>

        <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-[#0E141B]/8 pt-4 font-mono text-xs sm:grid-cols-4">
          <div>
            <dt className="text-[10px] text-[#64748B] uppercase">Population (P)</dt>
            <dd className="mt-0.5 text-[#0E141B]">{run.pico.population.value || "Unspecified"}</dd>
          </div>
          <div>
            <dt className="text-[10px] text-[#64748B] uppercase">Intervention (I)</dt>
            <dd className="mt-0.5 text-[#0E141B]">{run.pico.intervention.value || "Unspecified"}</dd>
          </div>
          <div>
            <dt className="text-[10px] text-[#64748B] uppercase">Comparison (C)</dt>
            <dd className="mt-0.5 text-[#0E141B]">{run.pico.comparison.value || "Unspecified"}</dd>
          </div>
          <div>
            <dt className="text-[10px] text-[#64748B] uppercase">Outcome (O)</dt>
            <dd className="mt-0.5 text-[#0E141B]">{run.pico.outcome.value || "Unspecified"}</dd>
          </div>
        </dl>
      </section>

      {/* SSE Stage Timeline */}
      <section className="rounded-xl border border-[#0E141B]/12 bg-white p-5">
        <h2 className="mb-4 font-sans text-sm font-semibold text-[#0E141B]">
          Execution &amp; Grounding Stages
        </h2>
        <ol className="space-y-3">
          {displayStages.map((stage) => (
            <li
              key={stage.seq}
              className="flex items-start justify-between gap-4 rounded-lg border border-[#0E141B]/8 bg-[#FAF9F5] px-4 py-3"
            >
              <div className="flex items-start gap-3">
                {stage.status === "completed" ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#1B7F5C]" aria-hidden="true" />
                ) : stage.status === "running" ? (
                  <Loader2 className="mt-0.5 h-4 w-4 shrink-0 animate-spin text-[#2563EB]" aria-hidden="true" />
                ) : (
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#B45309]" aria-hidden="true" />
                )}
                <div>
                  <p className="font-sans text-xs font-semibold text-[#0E141B]">
                    {stage.seq}. {stage.label}
                  </p>
                  <p className="font-sans text-xs text-[#4D5768]">{stage.detail}</p>
                </div>
              </div>
              <StatusBadge
                tone={
                  stage.status === "completed"
                    ? "jade"
                    : stage.status === "running"
                      ? "cobalt"
                      : "neutral"
                }
              >
                {stage.status}
              </StatusBadge>
            </li>
          ))}
        </ol>
      </section>

      {/* Structured Synthesis Output */}
      {run.synthesis ? (
        <section className="space-y-5">
          {run.synthesis.insufficient_evidence ? (
            <div
              role="status"
              className="rounded-xl border border-[#B45309]/35 bg-[#FEF3C7]/60 p-4 font-sans text-xs text-[#92400E]"
            >
              <strong>Insufficient Grounded Evidence:</strong> {run.synthesis.summary_note}
            </div>
          ) : (
            <p className="rounded-xl border border-[#1B7F5C]/25 bg-[#ECFDF5]/60 p-4 font-sans text-xs text-[#146448]">
              {run.synthesis.summary_note}
            </p>
          )}

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-[#0E141B]/12 bg-white p-5">
              <h3 className="font-mono text-xs font-semibold text-[#1B7F5C] uppercase">
                Supporting Findings ({run.synthesis.supporting_findings.length})
              </h3>
              <ul className="mt-3 list-disc space-y-2 pl-4 font-sans text-xs leading-relaxed text-[#0E141B]">
                {run.synthesis.supporting_findings.map((finding, idx) => (
                  <li key={idx}>{finding}</li>
                ))}
                {run.synthesis.supporting_findings.length === 0 ? (
                  <li className="list-none pl-0 text-[#586375]">No grounded findings persisted yet.</li>
                ) : null}
              </ul>
            </div>

            <div className="rounded-xl border border-[#0E141B]/12 bg-white p-5">
              <h3 className="font-mono text-xs font-semibold text-[#B45309] uppercase">
                Contradictory / Caveat Signals &amp; Limitations
              </h3>
              <ul className="mt-3 list-disc space-y-2 pl-4 font-sans text-xs leading-relaxed text-[#3D4756]">
                {run.synthesis.contradictory_findings.map((c, idx) => (
                  <li key={`c-${idx}`}>{c}</li>
                ))}
                {run.synthesis.limitations.map((l, idx) => (
                  <li key={`l-${idx}`}>{l}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="rounded-xl border border-[#0E141B]/12 bg-white p-5">
            <h3 className="mb-3 font-sans text-sm font-semibold text-[#0E141B]">
              Verifiable Citations ({run.synthesis.citations.length})
            </h3>
            {run.synthesis.citations.length === 0 ? (
              <p className="font-sans text-xs text-[#586375]">
                Ingest matching papers to populate coordinate-verified citations.
              </p>
            ) : (
              <ul className="space-y-2">
                {run.synthesis.citations.map((cit, idx) => (
                  <li
                    key={idx}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#0E141B]/10 bg-[#FAF9F5] px-4 py-3"
                  >
                    <div>
                      <Link
                        to={`/app/papers/${cit.paper_id}`}
                        className="font-sans text-xs font-semibold text-[#0E141B] hover:text-[#2563EB]"
                      >
                        {cit.paper_title}
                      </Link>
                      <p className="font-mono text-[11px] text-[#586375]">{cit.location_label}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge tone={toneForReviewStatus(cit.verification_status)}>
                        {cit.verification_status.replace("_", " ")}
                      </StatusBadge>
                      {cit.evidence_record_id ? (
                        <Button
                          type="button"
                          variant="secondary"
                          size="sm"
                          onClick={() => setSelectedRecordId(cit.evidence_record_id ?? null)}
                        >
                          Trace Source
                        </Button>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      ) : null}

      <TraceabilityDrawer
        recordId={selectedRecordId}
        onClose={() => setSelectedRecordId(null)}
      />
    </div>
  );
}
