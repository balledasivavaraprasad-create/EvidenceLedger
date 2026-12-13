import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Bell, BookOpen, FolderKanban, Play, Plus, Search } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { inputClassName } from "@/components/ui/FormField";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EMPTY_PICO, PicoEditorCard } from "@/components/workspace/PicoEditorCard";
import { ApiClientError } from "@/lib/api/client";
import { watchlistsApi } from "@/lib/api/comparability";
import type { PicoBreakdown } from "@/lib/api/contracts";
import { papersApi } from "@/lib/api/papers";
import { workspacesApi } from "@/lib/api/workspaces";
import { useAuth } from "@/lib/auth/AuthContext";

export function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [question, setQuestion] = useState("");
  const [pico, setPico] = useState<PicoBreakdown>(EMPTY_PICO);
  const [showPico, setShowPico] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const [identifierInput, setIdentifierInput] = useState("");
  const [resolveError, setResolveError] = useState<string | null>(null);

  const projectsQuery = useQuery({
    queryKey: ["projects"],
    queryFn: ({ signal }) => workspacesApi.listProjects(signal),
  });

  const runsQuery = useQuery({
    queryKey: ["research-runs"],
    queryFn: ({ signal }) => workspacesApi.listRuns(signal),
  });

  const watchlistsQuery = useQuery({
    queryKey: ["watchlists"],
    queryFn: ({ signal }) => watchlistsApi.list(signal),
  });

  const startRunMutation = useMutation({
    mutationFn: () =>
      workspacesApi.createRun({
        question: question.trim(),
        pico: showPico ? pico : null,
      }),
    onSuccess: (run) => {
      void queryClient.invalidateQueries({ queryKey: ["research-runs"] });
      navigate(`/app/research/${run._id}`);
    },
    onError: (err) => {
      setRunError(
        err instanceof ApiClientError ? err.detail : "Could not launch research run cleanly.",
      );
    },
  });

  const resolvePaperMutation = useMutation({
    mutationFn: () => papersApi.resolvePaper(identifierInput.trim()),
    onSuccess: (paper) => {
      setIdentifierInput("");
      setResolveError(null);
      void queryClient.invalidateQueries({ queryKey: ["papers-search"] });
      navigate(`/app/papers/${paper._id}`);
    },
    onError: (err) => {
      setResolveError(
        err instanceof ApiClientError ? err.detail : "Could not resolve paper identifier.",
      );
    },
  });

  const projects = projectsQuery.data ?? [];
  const runs = runsQuery.data ?? [];
  const watchlists = watchlistsQuery.data ?? [];

  return (
    <div className="space-y-8">
      {/* Header & Quick Research Composer */}
      <section data-motion="rise" className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#2563EB] uppercase">
              Research Console · @{user?.username ?? "researcher"}
            </p>
            <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#0E141B] sm:text-3xl">
              Good to see you, {user?.first_name || "Researcher"}.
            </h1>
            <p className="mt-1 font-sans text-sm text-[#4D5768]">
              Query verified experimental evidence, decompose research questions with editable PICO,
              or resolve canonical papers by DOI / arXiv ID.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/app/search"
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg border border-[#0E141B]/16 bg-white px-3.5 font-sans text-xs font-medium text-[#0E141B] hover:bg-[#EFECE4]"
            >
              <Search className="h-3.5 w-3.5 text-[#2563EB]" aria-hidden="true" />
              <span>Explore Papers</span>
            </Link>
            <Link
              to="/app/projects"
              className="inline-flex min-h-[40px] items-center gap-1.5 rounded-lg bg-[#0E141B] px-3.5 font-sans text-xs font-medium text-[#F4F2ED] hover:bg-[#1D2838]"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              <span>New Project</span>
            </Link>
          </div>
        </div>

        {/* Interactive Research Question Composer */}
        <div className="rounded-2xl border border-[#0E141B]/14 bg-white p-5 shadow-xs sm:p-6">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              setRunError(null);
              if (question.trim().length < 5) {
                setRunError("Enter at least 5 characters to launch a tracked research synthesis.");
                return;
              }
              startRunMutation.mutate();
            }}
            className="space-y-4"
          >
            <label
              htmlFor="dashboard-question"
              className="block font-sans text-xs font-semibold tracking-wide text-[#0E141B] uppercase"
            >
              Ask a verifiable LLM inference efficiency question
            </label>
            <div className="flex flex-col gap-3 sm:flex-row">
              <input
                id="dashboard-question"
                type="text"
                value={question}
                onChange={(e) => {
                  setQuestion(e.target.value);
                  if (runError) setRunError(null);
                }}
                placeholder="e.g., How does speculative decoding affect TPOT p50 on Llama-3 8B FP8 H100?"
                className={`${inputClassName("light", Boolean(runError))} flex-1`}
              />
              <Button
                type="submit"
                variant="cobalt"
                size="md"
                loading={startRunMutation.isPending}
                leftIcon={<Play className="h-4 w-4" />}
              >
                Run Synthesis
              </Button>
            </div>

            {runError ? (
              <p role="alert" className="font-sans text-xs text-[#B91C1C]">
                {runError}
              </p>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-2">
              <button
                type="button"
                onClick={() => setShowPico((prev) => !prev)}
                className="font-mono text-xs font-medium text-[#2563EB] hover:underline"
              >
                {showPico ? "Hide PICO breakdown editor −" : "Inspect & edit PICO structure +"}
              </button>
              <span className="font-mono text-[11px] text-[#586375]">
                Grounded strictly to persisted MongoDB evidence records
              </span>
            </div>

            {showPico ? (
              <PicoEditorCard
                question={question}
                pico={pico}
                onChange={setPico}
                disabled={startRunMutation.isPending}
              />
            ) : null}
          </form>
        </div>
      </section>

      {/* 3-Column Metrics & Paper Quick-Resolve */}
      <section data-motion="stagger-item" className="grid grid-cols-1 gap-5 md:grid-cols-3">
        <div className="rounded-xl border border-[#0E141B]/12 bg-white p-5">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] text-[#586375] uppercase">Projects</span>
            <FolderKanban className="h-4 w-4 text-[#2563EB]" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-3xl font-semibold text-[#0E141B] tabular-nums">
            {projects.length}
          </p>
          <Link
            to="/app/projects"
            className="mt-3 inline-flex items-center gap-1 font-sans text-xs font-medium text-[#2563EB] hover:underline"
          >
            Manage projects <ArrowRight className="h-3 w-3" aria-hidden="true" />
          </Link>
        </div>

        <div className="rounded-xl border border-[#0E141B]/12 bg-white p-5">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] text-[#586375] uppercase">Research Runs</span>
            <BookOpen className="h-4 w-4 text-[#1B7F5C]" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-3xl font-semibold text-[#0E141B] tabular-nums">
            {runs.length}
          </p>
          <Link
            to="/app/history"
            className="mt-3 inline-flex items-center gap-1 font-sans text-xs font-medium text-[#2563EB] hover:underline"
          >
            View run archive <ArrowRight className="h-3 w-3" aria-hidden="true" />
          </Link>
        </div>

        <div className="rounded-xl border border-[#0E141B]/12 bg-white p-5">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] text-[#586375] uppercase">Watchlists</span>
            <Bell className="h-4 w-4 text-[#B45309]" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-3xl font-semibold text-[#0E141B] tabular-nums">
            {watchlists.length}
          </p>
          <Link
            to="/app/evidence#watchlists"
            className="mt-3 inline-flex items-center gap-1 font-sans text-xs font-medium text-[#2563EB] hover:underline"
          >
            Inspect retraction alerts <ArrowRight className="h-3 w-3" aria-hidden="true" />
          </Link>
        </div>
      </section>

      {/* Recent Runs + Quick Resolve Identifier */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="font-sans text-base font-semibold text-[#0E141B]">
              Recent Research Syntheses
            </h2>
            <Link to="/app/history" className="font-sans text-xs font-medium text-[#2563EB] hover:underline">
              All runs →
            </Link>
          </div>

          {runsQuery.isLoading ? (
            <div className="space-y-3">
              <CardSkeleton />
              <CardSkeleton />
            </div>
          ) : runs.length === 0 ? (
            <div className="rounded-xl border border-dashed border-[#0E141B]/20 bg-white/60 p-6 text-center">
              <p className="font-sans text-sm font-medium text-[#0E141B]">
                No research runs launched yet
              </p>
              <p className="mt-1 font-sans text-xs text-[#586375]">
                Enter a research question above to run a streamed PICO-verified synthesis.
              </p>
            </div>
          ) : (
            <ul className="space-y-3">
              {runs.slice(0, 4).map((run) => (
                <li
                  key={run._id}
                  className="rounded-xl border border-[#0E141B]/12 bg-white p-4 transition-colors hover:border-[#2563EB]/45"
                >
                  <Link to={`/app/research/${run._id}`} className="block space-y-2">
                    <div className="flex items-start justify-between gap-3">
                      <p className="font-sans text-sm font-semibold text-[#0E141B]">
                        {run.question}
                      </p>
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
                    <p className="font-mono text-[11px] text-[#586375]">
                      {run.paper_ids.length} papers · {run.evidence_record_ids.length} records ·{" "}
                      {new Date(run.created_at).toLocaleDateString()}
                    </p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Resolve DOI / arXiv ID Directly */}
        <div className="space-y-4 lg:col-span-5">
          <h2 className="font-sans text-base font-semibold text-[#0E141B]">
            Resolve &amp; Ingest Paper
          </h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (identifierInput.trim().length < 3) {
                setResolveError("Enter a valid DOI, arXiv ID (e.g., 2211.17192), or OpenAlex ID.");
                return;
              }
              resolvePaperMutation.mutate();
            }}
            className="space-y-3 rounded-xl border border-[#0E141B]/12 bg-white p-5"
          >
            <label
              htmlFor="resolve-id-input"
              className="block font-sans text-xs font-medium text-[#3D4756]"
            >
              DOI, arXiv ID, or OpenAlex identifier
            </label>
            <input
              id="resolve-id-input"
              type="text"
              value={identifierInput}
              onChange={(e) => {
                setIdentifierInput(e.target.value);
                if (resolveError) setResolveError(null);
              }}
              placeholder="e.g., 2211.17192 or 10.48550/arXiv.2211.17192"
              className={`${inputClassName("light", Boolean(resolveError))} font-mono`}
            />
            {resolveError ? (
              <p role="alert" className="font-sans text-xs text-[#B91C1C]">
                {resolveError}
              </p>
            ) : null}
            <Button
              type="submit"
              variant="primary"
              size="md"
              loading={resolvePaperMutation.isPending}
              className="w-full"
            >
              Resolve Canonical Metadata
            </Button>
            <p className="font-sans text-[11px] text-[#586375]">
              Verifies Crossref / arXiv / OpenAlex identifiers and checks retraction notices
              automatically.
            </p>
          </form>
        </div>
      </section>
    </div>
  );
}
