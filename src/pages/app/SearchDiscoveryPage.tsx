import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BookOpen, Filter, Play, Search } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { inputClassName } from "@/components/ui/FormField";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge, toneForReviewStatus } from "@/components/ui/StatusBadge";
import { EMPTY_PICO, PicoEditorCard } from "@/components/workspace/PicoEditorCard";
import { TraceabilityDrawer } from "@/components/workspace/TraceabilityDrawer";
import { ApiClientError } from "@/lib/api/client";
import type { PicoBreakdown, PrecisionOption } from "@/lib/api/contracts";
import { papersApi } from "@/lib/api/papers";
import { workspacesApi } from "@/lib/api/workspaces";

export function SearchDiscoveryPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [tab, setTab] = useState<"papers" | "evidence">("papers");
  const [queryText, setQueryText] = useState("");
  const [submittedQuery, setSubmittedQuery] = useState("");
  const [includeRetracted, setIncludeRetracted] = useState(false);

  const [modelFilter, setModelFilter] = useState("");
  const [precisionFilter, setPrecisionFilter] = useState<PrecisionOption | "">("");
  const [hardwareFilter, setHardwareFilter] = useState("");

  const [showPico, setShowPico] = useState(false);
  const [pico, setPico] = useState<PicoBreakdown>(EMPTY_PICO);

  const [selectedRecordId, setSelectedRecordId] = useState<string | null>(null);
  const [resolveInput, setResolveInput] = useState("");
  const [resolveError, setResolveError] = useState<string | null>(null);

  const papersQuery = useQuery({
    queryKey: ["papers-search", submittedQuery, includeRetracted],
    queryFn: ({ signal }) =>
      papersApi.searchPapers(
        {
          q: submittedQuery || undefined,
          include_retracted: includeRetracted,
          limit: 30,
        },
        signal,
      ),
    enabled: tab === "papers",
  });

  const evidenceQuery = useQuery({
    queryKey: ["evidence-search", submittedQuery, modelFilter, precisionFilter, hardwareFilter],
    queryFn: ({ signal }) =>
      papersApi.searchEvidence(
        {
          q: submittedQuery || undefined,
          model_name: modelFilter || undefined,
          precision: precisionFilter || undefined,
          hardware_sku: hardwareFilter || undefined,
          limit: 40,
        },
        signal,
      ),
    enabled: tab === "evidence",
  });

  const resolveMutation = useMutation({
    mutationFn: () => papersApi.resolvePaper(resolveInput.trim()),
    onSuccess: (paper) => {
      setResolveInput("");
      setResolveError(null);
      void queryClient.invalidateQueries({ queryKey: ["papers-search"] });
      navigate(`/app/papers/${paper._id}`);
    },
    onError: (err) => {
      setResolveError(err instanceof ApiClientError ? err.detail : "Unable to resolve paper.");
    },
  });

  const launchRunMutation = useMutation({
    mutationFn: () =>
      workspacesApi.createRun({
        question: submittedQuery || queryText || "LLM inference efficiency comparison",
        pico: showPico ? pico : null,
      }),
    onSuccess: (run) => {
      navigate(`/app/research/${run._id}`);
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#2563EB] uppercase">
            Catalog Discovery
          </p>
          <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#0E141B]">
            Search Papers &amp; Condition-Scoped Evidence
          </h1>
        </div>
        <Button
          type="button"
          variant="secondary"
          size="sm"
          leftIcon={<Play className="h-3.5 w-3.5 text-[#2563EB]" />}
          loading={launchRunMutation.isPending}
          onClick={() => launchRunMutation.mutate()}
        >
          Synthesize Query
        </Button>
      </div>

      {/* Unified Search Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          setSubmittedQuery(queryText.trim());
        }}
        className="space-y-4 rounded-xl border border-[#0E141B]/12 bg-white p-5 shadow-2xs"
      >
        <div className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search
              aria-hidden="true"
              className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-[#7D8796]"
            />
            <input
              type="search"
              aria-label="Search papers or experimental evidence"
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
              placeholder="Search speculative decoding, vLLM continuous batching, TPOT p50, Llama-3…"
              className={`${inputClassName("light")} pl-10`}
            />
          </div>
          <Button type="submit" variant="cobalt" size="md">
            Search
          </Button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#0E141B]/8 pt-3">
          <div role="tablist" aria-label="Search result view" className="flex gap-2">
            <button
              type="button"
              role="tab"
              aria-selected={tab === "papers"}
              onClick={() => setTab("papers")}
              className={`rounded-lg px-3.5 py-1.5 font-sans text-xs font-medium transition-colors ${
                tab === "papers"
                  ? "bg-[#0E141B] text-[#F4F2ED]"
                  : "bg-[#F4F2ED] text-[#3D4756] hover:bg-[#E7E3D8]"
              }`}
            >
              Papers ({papersQuery.data?.total ?? "—"})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "evidence"}
              onClick={() => setTab("evidence")}
              className={`rounded-lg px-3.5 py-1.5 font-sans text-xs font-medium transition-colors ${
                tab === "evidence"
                  ? "bg-[#0E141B] text-[#F4F2ED]"
                  : "bg-[#F4F2ED] text-[#3D4756] hover:bg-[#E7E3D8]"
              }`}
            >
              Evidence Records ({evidenceQuery.data?.total ?? "—"})
            </button>
          </div>

          <button
            type="button"
            onClick={() => setShowPico((prev) => !prev)}
            className="inline-flex items-center gap-1.5 font-mono text-xs font-medium text-[#2563EB] hover:underline"
          >
            <Filter className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{showPico ? "Hide PICO Editor" : "Inspect PICO Decomposition"}</span>
          </button>
        </div>

        {tab === "papers" ? (
          <label className="inline-flex items-center gap-2 font-sans text-xs text-[#3D4756]">
            <input
              type="checkbox"
              checked={includeRetracted}
              onChange={(e) => setIncludeRetracted(e.target.checked)}
              className="h-4 w-4 rounded accent-[#2563EB]"
            />
            <span>Include retracted notices in search results</span>
          </label>
        ) : (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              type="text"
              aria-label="Filter by model name"
              value={modelFilter}
              onChange={(e) => setModelFilter(e.target.value)}
              placeholder="Model (e.g., Llama-3-8B)"
              className={`${inputClassName("light")} font-mono text-xs!`}
            />
            <select
              aria-label="Filter by quantization precision"
              value={precisionFilter}
              onChange={(e) => setPrecisionFilter(e.target.value as PrecisionOption | "")}
              className={`${inputClassName("light")} font-mono text-xs!`}
            >
              <option value="">All precisions</option>
              <option value="BF16">BF16</option>
              <option value="FP16">FP16</option>
              <option value="FP8">FP8</option>
              <option value="INT8">INT8</option>
              <option value="INT4">INT4</option>
            </select>
            <input
              type="text"
              aria-label="Filter by hardware SKU"
              value={hardwareFilter}
              onChange={(e) => setHardwareFilter(e.target.value)}
              placeholder="Hardware SKU (e.g., H100)"
              className={`${inputClassName("light")} font-mono text-xs!`}
            />
          </div>
        )}
      </form>

      {showPico ? (
        <PicoEditorCard question={queryText || submittedQuery} pico={pico} onChange={setPico} />
      ) : null}

      {/* Resolve Paper Inline Banner */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (resolveInput.trim().length < 3) {
            setResolveError("Enter a DOI, arXiv ID, or OpenAlex ID.");
            return;
          }
          resolveMutation.mutate();
        }}
        className="flex flex-col gap-3 rounded-xl border border-[#0E141B]/10 bg-[#FAF9F5] p-4 sm:flex-row sm:items-center"
      >
        <div className="flex-1 space-y-0.5">
          <p className="font-sans text-xs font-semibold text-[#0E141B]">
            Missing a paper from the registry?
          </p>
          <p className="font-sans text-xs text-[#586375]">
            Fetch live metadata and check retraction status by DOI or arXiv ID.
          </p>
        </div>
        <div className="flex flex-1 flex-col gap-2 sm:flex-row">
          <input
            type="text"
            aria-label="Paper identifier to resolve"
            value={resolveInput}
            onChange={(e) => setResolveInput(e.target.value)}
            placeholder="2211.17192 or 10.48550/arXiv..."
            className={`${inputClassName("light", Boolean(resolveError))} font-mono text-xs!`}
          />
          <Button type="submit" variant="primary" size="sm" loading={resolveMutation.isPending}>
            Resolve
          </Button>
        </div>
        {resolveError ? (
          <p role="alert" className="font-sans text-xs text-[#B91C1C]">
            {resolveError}
          </p>
        ) : null}
      </form>

      {/* Results List */}
      {tab === "papers" ? (
        papersQuery.isLoading ? (
          <div className="space-y-3">
            <CardSkeleton />
            <CardSkeleton />
          </div>
        ) : (papersQuery.data?.items.length ?? 0) === 0 ? (
          <div className="rounded-xl border border-dashed border-[#0E141B]/20 bg-white p-8 text-center">
            <BookOpen className="mx-auto h-7 w-7 text-[#7D8796]" aria-hidden="true" />
            <p className="mt-3 font-sans text-sm font-medium text-[#0E141B]">No matching papers</p>
            <p className="mt-1 font-sans text-xs text-[#586375]">
              Resolve an arXiv ID or DOI above to register a study cleanly in MongoDB.
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {papersQuery.data?.items.map((paper) => (
              <article
                key={paper._id}
                className="rounded-xl border border-[#0E141B]/12 bg-white p-5 transition-colors hover:border-[#2563EB]/45"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      {paper.retraction.is_retracted ? (
                        <StatusBadge tone="crimson">
                          <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                          Retracted Notice
                        </StatusBadge>
                      ) : null}
                      {paper.year ? <StatusBadge tone="neutral">{paper.year}</StatusBadge> : null}
                      {paper.identifiers.arxiv_id ? (
                        <StatusBadge tone="cobalt">arXiv:{paper.identifiers.arxiv_id}</StatusBadge>
                      ) : null}
                      {paper.oa_status.is_oa ? (
                        <StatusBadge tone="jade">Open Access</StatusBadge>
                      ) : null}
                    </div>
                    <h2 className="font-sans text-base font-semibold text-[#0E141B]">
                      <Link to={`/app/papers/${paper._id}`} className="hover:text-[#2563EB]">
                        {paper.title}
                      </Link>
                    </h2>
                    <p className="font-sans text-xs text-[#586375]">
                      {paper.authors.map((a) => a.name).join(", ") || "Unknown authors"}
                      {paper.venue ? ` · ${paper.venue}` : ""}
                    </p>
                  </div>

                  <Link
                    to={`/app/papers/${paper._id}`}
                    className="inline-flex min-h-[36px] items-center rounded-lg border border-[#0E141B]/16 bg-[#FAF9F5] px-3 font-sans text-xs font-medium text-[#0E141B] hover:border-[#2563EB] hover:text-[#2563EB]"
                  >
                    Inspect Evidence →
                  </Link>
                </div>
                {paper.abstract ? (
                  <p className="mt-3 line-clamp-2 font-sans text-xs leading-relaxed text-[#4D5768]">
                    {paper.abstract}
                  </p>
                ) : null}
              </article>
            ))}
          </div>
        )
      ) : evidenceQuery.isLoading ? (
        <div className="space-y-3">
          <CardSkeleton />
          <CardSkeleton />
        </div>
      ) : (evidenceQuery.data?.items.length ?? 0) === 0 ? (
        <div className="rounded-xl border border-dashed border-[#0E141B]/20 bg-white p-8 text-center">
          <p className="font-sans text-sm font-medium text-[#0E141B]">
            No evidence records matched these execution condition filters
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {evidenceQuery.data?.items.map((rec) => (
            <article
              key={rec._id}
              className="rounded-xl border border-[#0E141B]/12 bg-white p-5 transition-colors hover:border-[#2563EB]/45"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <StatusBadge tone={toneForReviewStatus(rec.review_history.status)}>
                      {rec.review_history.status.replace("_", " ")}
                    </StatusBadge>
                    <StatusBadge tone="obsidian">{rec.conditions.precision}</StatusBadge>
                    <span className="font-mono text-xs text-[#4D5768]">
                      {rec.conditions.model_name} · {rec.conditions.hardware_sku || "Hardware?"}
                    </span>
                  </div>
                  <p className="font-mono text-lg font-semibold text-[#0E141B] tabular-nums">
                    {rec.measurement.metric_name}: {rec.measurement.numeric_value}{" "}
                    {rec.measurement.unit}
                  </p>
                  <p className="font-serif text-sm italic text-[#3D4756]">
                    “{rec.claim.verbatim_quote}”
                  </p>
                </div>

                <div className="flex flex-col items-end gap-2">
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => setSelectedRecordId(rec._id)}
                  >
                    Inspect Provenance
                  </Button>
                  <Link
                    to={`/app/papers/${rec.paper_id}`}
                    className="font-mono text-[11px] text-[#2563EB] hover:underline"
                  >
                    Open Source Paper →
                  </Link>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      <TraceabilityDrawer
        recordId={selectedRecordId}
        onClose={() => setSelectedRecordId(null)}
      />
    </div>
  );
}
