import { RunStatus } from "@/components/workspace/RunStatus";
import { CitationPreview } from "@/components/workspace/CitationPreview";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ExternalLink,
  Loader2,
  StopCircle,
} from "@/components/icons";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge, toneForReviewStatus } from "@/components/ui/StatusBadge";
import { TraceabilityDrawer } from "@/components/workspace/TraceabilityDrawer";
import type { ResearchRunStageEvent, ResearchRunStatus, ResearchRunSummary } from "@/lib/api/contracts";
import { workspacesApi } from "@/lib/api/workspaces";

const TERMINAL_STATUSES = new Set<ResearchRunStatus>([
  "completed",
  "insufficient_evidence",
  "partially_completed",
  "failed",
  "cancelled",
]);

export function ResearchSynthesisPage() {
  const { researchId = "" } = useParams();
  const queryClient = useQueryClient();

  const [streamStages, setStreamStages] = useState<ResearchRunStageEvent[]>([]);
  const [selectedRecordId, setSelectedRecordId] = useState<string | null>(null);
  const lastSeqRef = useRef<number>(0);
  const [streamConnected, setStreamConnected] = useState(false);
  const stagesRunId = useRef<string | undefined>(undefined);

  const runQuery = useQuery({
    queryKey: ["research-run", researchId],
    queryFn: ({ signal }) => workspacesApi.getRun(researchId, signal),
    enabled: Boolean(researchId),
    refetchInterval: (query) => {
      const st = query.state.data?.status;
      if (st && !TERMINAL_STATUSES.has(st)) {
        return streamConnected ? 5000 : 1100;
      }
      return false;
    },
  });

  const run = runQuery.data;
  const runId = run?._id;
  const activeRun = Boolean(run && !TERMINAL_STATUSES.has(run.status));

  useEffect(() => {
    if (!run) return;
    const changedRun = stagesRunId.current !== run._id;
    stagesRunId.current = run._id;
    setStreamStages(previous => {
      if (changedRun || TERMINAL_STATUSES.has(run.status)) return run.stages;
      const merged = new Map(previous.map(stage => [stage.seq, stage]));
      run.stages.forEach(stage => merged.set(stage.seq, stage));
      return [...merged.values()].sort((a, b) => a.seq - b.seq);
    });
    const maxSeq = run.stages.reduce((acc, s) => Math.max(acc, s.seq), 0);
    lastSeqRef.current = changedRun ? maxSeq : Math.max(lastSeqRef.current, maxSeq);

  }, [run]);

  useEffect(() => {
    setStreamConnected(false);
    if (runId && activeRun) {
      const unsubscribe = workspacesApi.subscribeRunStream(
        runId,
        {
          onOpen: () => setStreamConnected(true),
          onError: () => setStreamConnected(false),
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
  }, [runId, activeRun, researchId, queryClient]);

  const cancelMutation = useMutation({
    mutationFn: () => workspacesApi.cancelRun(researchId),
    onSuccess: (updated) => {
      queryClient.setQueryData(["research-run", researchId], updated);
      void queryClient.invalidateQueries({ queryKey: ["research-runs"] });
    },
  });

  if (runQuery.isLoading) {
    const summary = queryClient.getQueryData<ResearchRunSummary[]>(["research-runs"])?.find(item => item._id === researchId);
    if (summary) return <section aria-busy="true" className="space-y-4"><h1>{summary.question}</h1><RunStatus status={summary.status} /><p role="status">Loading sources and findings…</p><CardSkeleton /></section>;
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
        <Link
          to="/app/history"
          className="mt-2 inline-block font-sans text-xs text-[#606060] hover:underline"
        >
          ← Back to History
        </Link>
      </div>
    );
  }

  const displayStages = streamStages.length > 0 ? streamStages : run.stages;
  const isActive = !TERMINAL_STATUSES.has(run.status);
  const syn = run.synthesis;
  const metrics = syn?.metrics;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/app/history"
          className="inline-flex items-center gap-1.5 font-sans text-xs font-medium text-[#464646] hover:text-[#131313]"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Back to History</span>
        </Link>

        {isActive ? (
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
      <section className="rounded-2xl border border-[#131313]/12 bg-white p-6 shadow-2xs">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-[11px] font-medium tracking-[0.12em] text-[#606060] uppercase">
                Research Run · {run._id}
              </span>
              {run.domain ? <StatusBadge tone="neutral">{run.domain}</StatusBadge> : null}
              {run.execution_profile ? (
                <StatusBadge tone="cobalt">{run.execution_profile} research</StatusBadge>
              ) : null}
              {typeof run.current_iteration === "number" && run.current_iteration > 0 ? (
                <StatusBadge tone="neutral">iteration {run.current_iteration}</StatusBadge>
              ) : null}
            </div>
            <h1 className="font-sans text-xl font-semibold text-[#131313] sm:text-2xl">
              {run.question}
            </h1>
          </div>
          <RunStatus status={run.status} />
        </div>

        <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-[#131313]/8 pt-4 font-mono text-xs sm:grid-cols-4">
          <div>
            <dt className="text-[10px] text-[#545454] uppercase">Population / Target</dt>
            <dd className="mt-0.5 text-[#131313]">{run.pico.population.value || "Unspecified"}</dd>
          </div>
          <div>
            <dt className="text-[10px] text-[#545454] uppercase">Intervention / Technique</dt>
            <dd className="mt-0.5 text-[#131313]">
              {run.pico.intervention.value || "Unspecified"}
            </dd>
          </div>
          <div>
            <dt className="text-[10px] text-[#545454] uppercase">Comparison</dt>
            <dd className="mt-0.5 text-[#131313]">{run.pico.comparison.value || "Unspecified"}</dd>
          </div>
          <div>
            <dt className="text-[10px] text-[#545454] uppercase">Outcome</dt>
            <dd className="mt-0.5 text-[#131313]">{run.pico.outcome.value || "Unspecified"}</dd>
          </div>
        </dl>
      </section>

      {/* Real Execution Counters */}
      {metrics ? (
        <details className="research-metrics"><summary>Research details</summary><section
          aria-label="Execution pipeline metrics"
          className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6"
        >
          {[
            { label: "Papers Discovered", val: metrics.papers_discovered },
            { label: "Duplicates Removed", val: metrics.duplicates_removed },
            { label: "Full Text Processed", val: metrics.fulltext_retrieved },
            { label: "Chunks Indexed", val: metrics.chunks_indexed },
            { label: "Passages Retrieved", val: metrics.passages_retrieved },
            { label: "Claims Verified", val: metrics.claims_verified },
            ...(typeof metrics.total_tokens === "number" && metrics.total_tokens > 0
              ? [{ label: "Total Tokens", val: metrics.total_tokens }]
              : []),
          ].map((m) => (
            <div
              key={m.label}
              className="rounded-xl border border-[#131313]/12 bg-white px-3.5 py-3"
            >
              <p className="font-mono text-[10px] text-[#545454] uppercase">{m.label}</p>
              <p className="mt-1 font-mono text-xl font-semibold text-[#131313] tabular-nums">
                {m.val}
              </p>
            </div>
          ))}
        </section></details>
      ) : null}

      {/* SSE / Polled Execution Stages */}
      <section className="rounded-xl border border-[#131313]/12 bg-white p-5">
        <div className="mb-4 flex items-center justify-between gap-2">
          <h2 className="font-sans text-sm font-semibold text-[#131313]">
            Research activity
            {run.loop_termination_reason ? (
              <span className="ml-2 font-mono text-[11px] font-normal text-[#545454]">
                ({run.loop_termination_reason.replace(/_/g, " ")})
              </span>
            ) : null}
          </h2>
          {isActive ? (
            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-[#606060]">
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              <span>Research in progress…</span>
            </span>
          ) : null}
        </div>
        {displayStages.length === 0 ? (
          <p className="font-mono text-xs text-[#545454]">Queued for research orchestrator…</p>
        ) : (
          <ol className="research-stages space-y-3" aria-live="polite">
            {displayStages.map((stage) => (
              <li
                key={stage.seq}
                data-stage-status={stage.status} className="research-stage flex items-start justify-between gap-4 rounded-lg border border-[#131313]/8 bg-[#FAF9F5] px-4 py-3"
              >
                <div className="flex items-start gap-3">
                  {stage.status === "completed" ? (
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-[#1B7F5C]"
                      aria-hidden="true"
                    />
                  ) : stage.status === "running" ? (
                    <Loader2
                      className="mt-0.5 h-4 w-4 shrink-0 animate-spin text-[#606060]"
                      aria-hidden="true"
                    />
                  ) : (
                    <AlertCircle
                      className="mt-0.5 h-4 w-4 shrink-0 text-[#B45309]"
                      aria-hidden="true"
                    />
                  )}
                  <div>
                    <p className="font-sans text-xs font-semibold text-[#131313]">
                      {stage.label}
                    </p>
                    <p className="font-sans text-xs text-[#565656]">{stage.detail}</p>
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
        )}
      </section>

      {run.error_message ? (
        <div
          role="alert"
          className="rounded-xl border border-[#B91C1C]/35 bg-[#FEF2F2] p-4 font-sans text-xs text-[#991B1B]"
        >
          <strong>Run Failed:</strong> {run.error_message}
        </div>
      ) : null}

      {/* Grounded Synthesis Report */}
      {syn ? (
        <section className="space-y-5">
          {syn.ai_synthesis_available === false ? (
            <div
              role="status"
              className="flex items-start gap-2.5 rounded-xl border border-[#B45309]/35 bg-[#FFFBEB] p-4 font-sans text-xs text-[#92400E]"
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <div>
                <strong>AI Synthesis Unavailable:</strong> Missing credentials:{" "}
                <span className="font-mono">
                  {(syn.missing_credentials ?? ["GEMINI_API_KEY"]).join(", ")}
                </span>
                . Literature discovery and permitted document indexing remain operational.
              </div>
            </div>
          ) : null}

          {syn.provider_failures && syn.provider_failures.length > 0 ? (
            <div
              role="status"
              className="rounded-xl border border-[#B45309]/30 bg-[#FFFBEB] p-3.5 font-mono text-[11px] text-[#92400E]"
            >
              Partial provider failures: {syn.provider_failures.join(" · ")}
            </div>
          ) : null}

          {syn.insufficient_evidence ? (
            <div
              role="status"
              className="rounded-xl border border-[#B45309]/35 bg-[#FEF3C7]/60 p-4 font-sans text-xs text-[#92400E]"
            >
              <strong>Insufficient Grounded Evidence:</strong> {syn.summary_note}
            </div>
          ) : (
            <div className="rounded-xl border border-[#D9D7D0] bg-[#FCFBF8] p-6 sm:p-8">
              <p className="font-mono text-[10px] font-semibold tracking-[0.14em] text-[#28745B] uppercase">
                Research Summary
              </p>
              <p className="mt-3 max-w-[70ch] font-serif text-[17px] leading-[1.72] text-[#171717]">
                {syn.research_summary || syn.summary_note}
              </p>
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-[#131313]/12 bg-white p-5">
              <h3 className="font-mono text-xs font-semibold text-[#15694B] uppercase">
                Key &amp; Supporting Findings (
                {(syn.key_findings?.length ? syn.key_findings : syn.supporting_findings).length})
              </h3>
              <ul className="mt-3 list-disc space-y-2 pl-4 font-sans text-xs leading-relaxed text-[#131313]">
                {(syn.key_findings?.length ? syn.key_findings : syn.supporting_findings).map(
                  (finding, idx) => (
                    <li key={idx}>{finding}</li>
                  ),
                )}
                {(syn.key_findings?.length ? syn.key_findings : syn.supporting_findings).length ===
                0 ? (
                  <li className="list-none pl-0 text-[#626262]">No grounded findings available.</li>
                ) : null}
              </ul>
            </div>

            <div className="rounded-xl border border-[#131313]/12 bg-white p-5">
              <h3 className="font-mono text-xs font-semibold text-[#B45309] uppercase">
                Contradictions, Limitations &amp; Gaps
              </h3>
              <ul className="mt-3 list-disc space-y-2 pl-4 font-sans text-xs leading-relaxed text-[#464646]">
                {syn.contradictory_findings.map((c, idx) => (
                  <li key={`c-${idx}`}>{c}</li>
                ))}
                {syn.limitations.map((l, idx) => (
                  <li key={`l-${idx}`}>{l}</li>
                ))}
                {(syn.research_gaps ?? []).map((g, idx) => (
                  <li key={`g-${idx}`}>Gap: {g}</li>
                ))}
              </ul>
            </div>
          </div>

          {(syn.quantitative_results?.length || syn.methodology?.length) ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {syn.quantitative_results?.length ? (
                <div className="rounded-xl border border-[#131313]/12 bg-white p-5">
                  <h3 className="font-mono text-xs font-semibold text-[#606060] uppercase">
                    Quantitative Results
                  </h3>
                  <ul className="mt-3 list-disc space-y-2 pl-4 font-sans text-xs text-[#131313]">
                    {syn.quantitative_results.map((q, i) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
              {syn.methodology?.length ? (
                <div className="rounded-xl border border-[#131313]/12 bg-white p-5">
                  <h3 className="font-mono text-xs font-semibold text-[#545454] uppercase">
                    Methodology &amp; Conditions
                  </h3>
                  <ul className="mt-3 list-disc space-y-2 pl-4 font-sans text-xs text-[#464646]">
                    {syn.methodology.map((m, i) => (
                      <li key={i}>{m}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
          ) : null}

          <div className="rounded-xl border border-[#131313]/12 bg-white p-5">
            <h3 className="mb-3 font-sans text-sm font-semibold text-[#131313]">
              Verifiable Citations &amp; Supporting Passages ({syn.citations.length})
            </h3>
            {syn.citations.length === 0 ? (
              <p className="font-sans text-xs text-[#626262]">
                No verified passage citations linked to this run yet.
              </p>
            ) : (
              <ul className="space-y-3">
                {syn.citations.map((cit, idx) => (
                  <li
                    key={idx}
                    className="space-y-2 rounded-xl border border-[#131313]/10 bg-[#FAF9F5] p-4"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="space-y-1">
                        <Link
                          to={`/app/papers/${cit.paper_id}`}
                          className="font-sans text-xs font-semibold text-[#131313] hover:text-[#606060]"
                        >
                          {cit.paper_title}
                        </Link>
                        <p className="font-mono text-[11px] text-[#545454]">
                          {cit.location_label}
                          {cit.doi ? ` · DOI:${cit.doi}` : ""}
                          {cit.pmid ? ` · PMID:${cit.pmid}` : ""}
                          {cit.pmcid ? ` · PMCID:${cit.pmcid}` : ""}
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center gap-2">
                        <StatusBadge
                          tone={cit.evidence_type === "full_text" ? "jade" : "amber"}
                        >
                          {cit.evidence_type === "full_text" ? "Full Text" : "Abstract Only"}
                        </StatusBadge>
                        <StatusBadge tone={toneForReviewStatus(cit.verification_status)}>
                          {cit.verification_status.replace("_", " ")}
                        </StatusBadge>
                        {cit.source_url ? (
                          <a
                            href={cit.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 font-mono text-[11px] text-[#606060] hover:underline"
                          >
                            <span>Source</span>
                            <ExternalLink className="h-3 w-3" aria-hidden="true" />
                          </a>
                        ) : null}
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
                    </div>
                    {cit.supporting_passage ? (
                      <CitationPreview title={cit.paper_title} location={cit.location_label} passage={cit.supporting_passage} />
                    ) : null}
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
