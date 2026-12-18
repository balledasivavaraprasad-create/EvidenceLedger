import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  ArrowUpRight,
  Bell,
  BookOpen,
  FileSearch,
  FolderKanban,
  Play,
  Plus,
  Search,
  Sparkles,
} from "lucide-react";
import { useLayoutEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { inputClassName } from "@/components/ui/FormField";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EvidenceSpineDiagram } from "@/components/workspace/EvidenceSpineDiagram";
import { EMPTY_PICO, PicoEditorCard } from "@/components/workspace/PicoEditorCard";
import { ApiClientError } from "@/lib/api/client";
import { watchlistsApi } from "@/lib/api/comparability";
import type { ExecutionProfile, PicoBreakdown } from "@/lib/api/contracts";
import { papersApi } from "@/lib/api/papers";
import { workspacesApi } from "@/lib/api/workspaces";
import { useAuth } from "@/lib/auth/AuthContext";
import { useCountUp, useFilamentTrace } from "@/motion/workspaceMotion";

const STARTER_QUERY_TEMPLATES = [
  {
    label: "Speculative Decoding TPOT",
    question: "How does speculative decoding affect TPOT p50 on Llama-3 8B FP8 H100?",
  },
  {
    label: "FP8 KV-Cache Memory",
    question: "What VRAM reduction does FP8 KV-cache quantization achieve at 32k context length?",
  },
  {
    label: "Continuous Batching P99",
    question: "How does continuous batching alter inter-token latency at 8x H100 high concurrency?",
  },
];

const CANONICAL_ARXIV_EXAMPLES = [
  { id: "2211.17192", tag: "Leviathan et al. · Speculative" },
  { id: "2309.06180", tag: "vLLM · PagedAttention" },
];

export function DashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const [question, setQuestion] = useState("");
  const [executionProfile, setExecutionProfile] = useState<ExecutionProfile>("quick");
  const [pico, setPico] = useState<PicoBreakdown>(EMPTY_PICO);
  const [showPico, setShowPico] = useState(false);
  const [runError, setRunError] = useState<string | null>(null);

  const [identifierInput, setIdentifierInput] = useState("");
  const [resolveError, setResolveError] = useState<string | null>(null);

  const projectsCountRef = useRef<HTMLParagraphElement>(null);
  const runsCountRef = useRef<HTMLParagraphElement>(null);
  const watchlistsCountRef = useRef<HTMLParagraphElement>(null);
  const emptySvgRef = useRef<SVGSVGElement>(null);
  const questionInputRef = useRef<HTMLTextAreaElement>(null);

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
        execution_profile: executionProfile,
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

  useCountUp(projectsCountRef, projects.length);
  useCountUp(runsCountRef, runs.length);
  useCountUp(watchlistsCountRef, watchlists.length);
  useFilamentTrace(emptySvgRef, runs.length === 0 ? "empty" : "populated");

  useLayoutEffect(() => {
    const input = questionInputRef.current;
    if (!input) return;
    input.style.height = "auto";
    input.style.height = Math.min(180, input.scrollHeight) + "px";
  }, [question]);

  const applyTemplate = (templateQuestion: string) => {
    setQuestion(templateQuestion);
    setRunError(null);
    questionInputRef.current?.focus();
  };

  return (
    <div className="space-y-7">
      {/* Band 1: Obsidian Editorial Command Console */}
      <section
        data-motion="rise"
        className="relative overflow-hidden rounded-2xl border border-[#454545]/50 bg-[#121212] p-6 text-[#F5F3EE] shadow-[0_20px_50px_-24px_rgba(16,18,21,0.5)] sm:p-8"
      >
        <div className="relative flex flex-wrap items-end justify-between gap-4">
          <div className="max-w-2xl">
            <p className="inline-flex items-center gap-2 font-mono text-[11px] font-medium tracking-[0.14em] text-[#acacac] uppercase">
              <span className="h-1.5 w-1.5 rounded-full bg-[#555555]" aria-hidden="true" />
              <span>Research Console · @{user?.username ?? "researcher"}</span>
            </p>
            <h1 className="mt-2 font-serif text-3xl font-normal tracking-[-0.02em] text-[#FCFBF8] sm:text-4xl">
              Good to see you, {user?.first_name || "Researcher"}.
            </h1>
            <p className="mt-2 font-sans text-sm leading-relaxed text-[#acacac]">
              Ask a question, explore relevant literature and inspect the evidence behind each finding.
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5">
            <Link
              to="/app/search"
              className="inline-flex min-h-[42px] items-center gap-2 rounded-xl border border-[#454545] bg-[#262626] px-4 font-sans text-xs font-medium text-[#F5F3EE] transition-colors duration-200 hover:border-[#898989] hover:bg-[#303030]"
            >
              <Search className="h-3.5 w-3.5 text-[#898989]" aria-hidden="true" />
              <span>Explore Papers</span>
            </Link>
            <Link
              to="/app/projects"
              className="inline-flex min-h-[42px] items-center gap-2 rounded-xl bg-[#FCFBF8] px-4 font-sans text-xs font-semibold text-[#171717] transition-colors duration-200 hover:bg-[#F5F3EE]"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              <span>New Project</span>
            </Link>
          </div>
        </div>

        {/* beUI-adapted Auto-Growing Research Composer */}
        <div className="relative mt-6 rounded-xl border border-[#454545]/70 bg-[#262626]/70 p-4 sm:p-5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (startRunMutation.isPending) return;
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
              className="block font-mono text-[11px] font-medium tracking-[0.12em] text-[#acacac] uppercase"
            >
              Research question
            </label>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
              <textarea
                ref={questionInputRef}
                id="dashboard-question"
                rows={2}
                value={question}
                onChange={(e) => {
                  setQuestion(e.target.value);
                  e.target.style.height = "auto";
                  e.target.style.height = `${Math.min(160, e.target.scrollHeight)}px`;
                  if (runError) setRunError(null);
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                    e.preventDefault();
                    e.currentTarget.form?.requestSubmit();
                  }
                }}
                placeholder="e.g., How does speculative decoding affect TPOT p50 on Llama-3 8B FP8 H100?"
                className="min-h-[52px] max-h-[160px] flex-1 resize-none rounded-xl border border-[#454545] bg-[#121212] px-4 py-3 font-sans text-sm leading-relaxed text-[#FCFBF8] placeholder:text-[#acacac]/60 transition-colors focus:border-[#898989] focus:outline-none"
              />
              <Button
                type="submit"
                variant="cobalt"
                size="md"
                loading={startRunMutation.isPending}
                leftIcon={<Play className="h-4 w-4" />}
                className="min-h-[46px] shrink-0 px-5"
              >
                Run Synthesis
              </Button>
            </div>

            {/* Starter Query Templates */}
            <div className="flex flex-wrap items-center gap-2 pt-0.5">
              <span className="inline-flex items-center gap-1 font-mono text-[10px] tracking-wider text-[#a1a1a1] uppercase">
                <Sparkles className="h-3 w-3 text-[#9c9c9c]" aria-hidden="true" />
                <span>Starter query templates:</span>
              </span>
              {STARTER_QUERY_TEMPLATES.map((tpl) => (
                <button
                  key={tpl.label}
                  type="button"
                  onClick={() => applyTemplate(tpl.question)}
                  className="rounded-full border border-white/14 bg-white/[0.04] px-3 py-1 font-mono text-[11px] text-[#d4d4d4] transition-all duration-200 hover:-translate-y-0.5 hover:border-[#9c9c9c]/50 hover:bg-[#606060]/20 hover:text-white"
                >
                  {tpl.label}
                </button>
              ))}
            </div>

            {runError ? (
              <p role="alert" className="font-sans text-xs text-[#FCA5A5]">
                {runError}
              </p>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/10 pt-3">
              <div className="flex flex-wrap items-center gap-3">
                <div
                  role="group"
                  aria-label="Research execution profile"
                  className="inline-flex rounded-lg border border-white/15 bg-white/[0.04] p-0.5"
                >
                  {(["quick", "deep"] as const).map((prof) => (
                    <button
                      key={prof}
                      type="button"
                      onClick={() => setExecutionProfile(prof)}
                      className={`rounded-md px-2.5 py-1 font-mono text-[11px] font-medium transition-colors ${
                        executionProfile === prof
                          ? "bg-[#606060] text-white"
                          : "text-[#d4d4d4] hover:text-white"
                      }`}
                    >
                      {prof === "quick" ? "Quick Research" : "Deep Research"}
                    </button>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => setShowPico((prev) => !prev)}
                  className="font-mono text-xs font-medium text-[#bebebe] transition-colors hover:text-white hover:underline"
                >
                  {showPico ? "Hide PICO breakdown editor −" : "Inspect & edit PICO structure +"}
                </button>
              </div>
              <span className="font-mono text-[11px] text-[#a1a1a1]">
                Sources and limitations accompany your results.
              </span>
            </div>

            {showPico ? (
              <div className="rounded-xl bg-[#F6F4EF] p-1 text-[#131313]">
                <PicoEditorCard
                  question={question}
                  pico={pico}
                  onChange={setPico}
                  disabled={startRunMutation.isPending}
                />
              </div>
            ) : null}
          </form>
        </div>
      </section>

      {/* Band 2: Interactive 5-Stage Evidence Verification Spine */}
      <details className="evidence-guide"><summary>How to read an evidence record</summary><EvidenceSpineDiagram /></details>

      {/* Band 3: Kinetic Telemetry Metrics */}
      <section
        aria-label="Workspace telemetry counters"
        className="grid grid-cols-1 gap-5 md:grid-cols-3"
      >
        {/* Projects Metric Card */}
        <div
          data-motion="stagger-item"
          data-hover-card="true"
          className="group relative overflow-hidden rounded-2xl border border-[#131313]/12 bg-white/95 p-5 shadow-xs transition-colors hover:border-[#606060]/40"
        >
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 opacity-[var(--card-glow-opacity,0)] transition-opacity duration-300"
            style={{
              background:
                "radial-gradient(320px circle at var(--card-mx, 50%) var(--card-my, 50%), rgba(125, 104, 71, 0.08), transparent 65%)",
            }}
          />
          <div className="relative flex items-center justify-between">
            <span className="font-mono text-[11px] font-medium tracking-wider text-[#626262] uppercase">
              Projects
            </span>
            <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#606060]/20 bg-[#606060]/8">
              <FolderKanban className="h-4 w-4 text-[#606060]" aria-hidden="true" />
            </span>
          </div>
          <p
            ref={projectsCountRef}
            className="relative mt-3 font-mono text-3xl font-semibold tracking-tight text-[#131313] tabular-nums"
          >
            {projects.length}
          </p>
          <div className="relative mt-3 h-1.5 w-full overflow-hidden rounded-full bg-[#EFECE4]">
            <div
              data-motion="bar-fill"
              className="h-full rounded-full bg-[#606060]"
              style={{ width: `${Math.min(100, Math.max(12, projects.length * 22))}%` }}
            />
          </div>
          <Link
            to="/app/projects"
            className="relative mt-3.5 inline-flex items-center gap-1 font-sans text-xs font-medium text-[#606060] hover:underline"
          >
            <span>Manage projects</span>
            <ArrowRight
              className="h-3.5 w-3.5 transition-transform duration-200 group-hover:translate-x-1"
              aria-hidden="true"
            />
          </Link>
        </div>

        {/* Research Runs Metric Card */}
        <div
          data-motion="stagger-item"
          data-hover-card="true"
          className="group relative overflow-hidden rounded-2xl border border-[#131313]/12 bg-white/95 p-5 shadow-xs transition-colors hover:border-[#1B7F5C]/45"
        >
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 opacity-[var(--card-glow-opacity,0)] transition-opacity duration-300"
            style={{
              background:
                "radial-gradient(320px circle at var(--card-mx, 50%) var(--card-my, 50%), rgba(27, 127, 92, 0.08), transparent 65%)",
            }}
          />
          <div className="relative flex items-center justify-between">
            <span className="font-mono text-[11px] font-medium tracking-wider text-[#626262] uppercase">
              Research Runs
            </span>
            <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#1B7F5C]/25 bg-[#1B7F5C]/10">
              <BookOpen className="h-4 w-4 text-[#1B7F5C]" aria-hidden="true" />
            </span>
          </div>
          <p
            ref={runsCountRef}
            className="relative mt-3 font-mono text-3xl font-semibold tracking-tight text-[#131313] tabular-nums"
          >
            {runs.length}
          </p>
          <div className="relative mt-3 h-1.5 w-full overflow-hidden rounded-full bg-[#EFECE4]">
            <div
              data-motion="bar-fill"
              className="h-full rounded-full bg-[#1B7F5C]"
              style={{ width: `${Math.min(100, Math.max(12, runs.length * 20))}%` }}
            />
          </div>
          <Link
            to="/app/history"
            className="relative mt-3.5 inline-flex items-center gap-1 font-sans text-xs font-medium text-[#606060] hover:underline"
          >
            <span>View run archive</span>
            <ArrowRight
              className="h-3.5 w-3.5 transition-transform duration-200 group-hover:translate-x-1"
              aria-hidden="true"
            />
          </Link>
        </div>

        {/* Watchlists Metric Card */}
        <div
          data-motion="stagger-item"
          data-hover-card="true"
          className="group relative overflow-hidden rounded-2xl border border-[#131313]/12 bg-white/95 p-5 shadow-xs transition-colors hover:border-[#B45309]/40"
        >
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 opacity-[var(--card-glow-opacity,0)] transition-opacity duration-300"
            style={{
              background:
                "radial-gradient(320px circle at var(--card-mx, 50%) var(--card-my, 50%), rgba(180, 83, 9, 0.08), transparent 65%)",
            }}
          />
          <div className="relative flex items-center justify-between">
            <span className="font-mono text-[11px] font-medium tracking-wider text-[#626262] uppercase">
              Watchlists
            </span>
            <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#B45309]/25 bg-[#B45309]/10">
              <Bell className="h-4 w-4 text-[#B45309]" aria-hidden="true" />
            </span>
          </div>
          <p
            ref={watchlistsCountRef}
            className="relative mt-3 font-mono text-3xl font-semibold tracking-tight text-[#131313] tabular-nums"
          >
            {watchlists.length}
          </p>
          <div className="relative mt-3 h-1.5 w-full overflow-hidden rounded-full bg-[#EFECE4]">
            <div
              data-motion="bar-fill"
              className="h-full rounded-full bg-[#B45309]"
              style={{ width: `${Math.min(100, Math.max(12, watchlists.length * 25))}%` }}
            />
          </div>
          <Link
            to="/app/evidence#watchlists"
            className="relative mt-3.5 inline-flex items-center gap-1 font-sans text-xs font-medium text-[#606060] hover:underline"
          >
            <span>Inspect retraction alerts</span>
            <ArrowRight
              className="h-3.5 w-3.5 transition-transform duration-200 group-hover:translate-x-1"
              aria-hidden="true"
            />
          </Link>
        </div>
      </section>

      {/* Band 4: Editorial Synthesis Feed + Canonical Paper Resolver */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="font-sans text-base font-semibold tracking-[-0.015em] text-[#131313]">
              Recent Research Syntheses
            </h2>
            <Link to="/app/history" className="font-sans text-xs font-medium text-[#606060] hover:underline">
              All runs →
            </Link>
          </div>

          {runsQuery.isLoading ? (
            <div className="space-y-3">
              <CardSkeleton />
              <CardSkeleton />
            </div>
          ) : runs.length === 0 ? (
            <div
              data-motion="stagger-item"
              className="flex flex-col items-center rounded-2xl border border-dashed border-[#131313]/20 bg-white/75 p-7 text-center"
            >
              <svg
                ref={emptySvgRef}
                width="140"
                height="48"
                viewBox="0 0 140 48"
                fill="none"
                aria-hidden="true"
                className="mb-3"
              >
                <path
                  d="M12 36 C 38 36, 44 12, 70 12 C 96 12, 102 36, 128 36"
                  stroke="#606060"
                  strokeWidth="2"
                  strokeLinecap="round"
                  data-filament-path="true"
                />
                <circle cx="12" cy="36" r="4" fill="#1B7F5C" data-filament-node="true" />
                <circle cx="70" cy="12" r="4.5" fill="#606060" data-filament-node="true" />
                <circle cx="128" cy="36" r="4" fill="#131313" data-filament-node="true" />
              </svg>
              <p className="font-sans text-sm font-semibold text-[#131313]">
                No research runs launched yet
              </p>
              <p className="mt-1 max-w-sm font-sans text-xs leading-relaxed text-[#626262]">
                Enter a research question above to run a streamed PICO-verified synthesis.
              </p>
              <button
                type="button"
                onClick={() => applyTemplate(STARTER_QUERY_TEMPLATES[0].question)}
                className="mt-4 inline-flex items-center gap-1.5 rounded-full border border-[#606060]/30 bg-[#606060]/8 px-3.5 py-1.5 font-mono text-[11px] font-medium text-[#606060] transition-colors hover:bg-[#606060] hover:text-white"
              >
                <span>Load starter question</span>
                <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
              </button>
            </div>
          ) : (
            <ul className="space-y-3">
              {runs.slice(0, 4).map((run) => (
                <li
                  key={run._id}
                  data-motion="stagger-item"
                  data-hover-card="true"
                  className="group relative overflow-hidden rounded-2xl border border-[#131313]/12 bg-white p-4 shadow-xs transition-colors hover:border-[#606060]/45"
                >
                  <Link to={`/app/research/${run._id}`} className="block space-y-2">
                    <div className="flex items-start justify-between gap-3">
                      <p className="font-sans text-sm font-semibold text-[#131313] transition-colors group-hover:text-[#606060]">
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
                    <div className="flex items-center justify-between font-mono text-[11px] text-[#626262]">
                      <span>
                        {run.paper_ids.length} papers · {run.evidence_record_ids.length} records ·{" "}
                        {new Date(run.created_at).toLocaleDateString()}
                      </span>
                      <ArrowRight
                        className="h-3.5 w-3.5 text-[#606060] transition-transform duration-200 group-hover:translate-x-1"
                        aria-hidden="true"
                      />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Resolve DOI / arXiv ID Directly */}
        <div className="space-y-4 lg:col-span-5">
          <div className="flex items-center justify-between">
            <h2 className="font-sans text-base font-semibold tracking-[-0.015em] text-[#131313]">
              Resolve &amp; Ingest Paper
            </h2>
            <FileSearch className="h-4 w-4 text-[#606060]" aria-hidden="true" />
          </div>
          <form
            data-motion="stagger-item"
            data-hover-card="true"
            onSubmit={(e) => {
              e.preventDefault();
              if (identifierInput.trim().length < 3) {
                setResolveError("Enter a valid DOI, arXiv ID (e.g., 2211.17192), or OpenAlex ID.");
                return;
              }
              resolvePaperMutation.mutate();
            }}
            className="space-y-3.5 rounded-2xl border border-[#131313]/12 bg-white/95 p-5 shadow-xs"
          >
            <label
              htmlFor="resolve-id-input"
              className="block font-sans text-xs font-medium text-[#464646]"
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

            {/* Quick-Load Public arXiv Specimens */}
            <div className="space-y-1.5 border-t border-[#131313]/8 pt-3">
              <p className="font-mono text-[10px] tracking-wider text-[#626262] uppercase">
                Public arXiv quick-load:
              </p>
              <div className="flex flex-wrap gap-2">
                {CANONICAL_ARXIV_EXAMPLES.map((ex) => (
                  <button
                    key={ex.id}
                    type="button"
                    onClick={() => {
                      setIdentifierInput(ex.id);
                      setResolveError(null);
                    }}
                    className="rounded-lg border border-[#131313]/12 bg-[#FAF8F4] px-2.5 py-1 font-mono text-[11px] text-[#131313] transition-colors hover:border-[#606060]/45 hover:bg-[#606060]/6 hover:text-[#606060]"
                  >
                    {ex.id} <span className="text-[#545454]">· {ex.tag}</span>
                  </button>
                ))}
              </div>
            </div>

            <p className="font-sans text-[11px] text-[#626262]">
              Verifies Crossref / arXiv / OpenAlex identifiers and checks retraction notices
              automatically.
            </p>
          </form>
        </div>
      </section>
    </div>
  );
}
