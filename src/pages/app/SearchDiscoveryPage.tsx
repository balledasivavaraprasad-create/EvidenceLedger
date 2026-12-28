import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowUpRight,
  BookOpen,
  ExternalLink,
  Filter,
  ResearchOrchestration as Play,
  Search,
  HybridRetrieval as ClaimEvidence,
} from "@/components/icons";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { AccessRightsBadge } from "@/components/literature/AccessRightsBadge";
import { ProviderStatusStrip } from "@/components/literature/ProviderStatusStrip";
import { Button } from "@/components/ui/Button";
import { inputClassName } from "@/components/ui/FormField";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge, toneForReviewStatus } from "@/components/ui/StatusBadge";
import { EMPTY_PICO, PicoEditorCard } from "@/components/workspace/PicoEditorCard";
import { TraceabilityDrawer } from "@/components/workspace/TraceabilityDrawer";
import { ApiClientError } from "@/lib/api/client";
import type {
  LiteratureSearchRequest,
  PicoBreakdown,
  PrecisionOption,
  UnifiedRankedPaper,
} from "@/lib/api/contracts";
import { literatureApi } from "@/lib/api/literature";
import { papersApi } from "@/lib/api/papers";
import { workspacesApi } from "@/lib/api/workspaces";

type SearchTab = "literature" | "papers" | "evidence";
type SortMode = "relevance" | "year_desc" | "citations_desc" | "oa_first";

function maxCitationCount(item: UnifiedRankedPaper): number {
  let maxVal = -1;
  for (const c of item.citations_by_provider) {
    if (typeof c.citation_count === "number" && c.citation_count > maxVal) {
      maxVal = c.citation_count;
    }
  }
  return maxVal;
}

export function SearchDiscoveryPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQuery = searchParams.get("q") ?? "";

  const [tab, setTab] = useState<SearchTab>("literature");
  const [queryText, setQueryText] = useState(initialQuery);
  const [submittedQuery, setSubmittedQuery] = useState(initialQuery);

  // Unified literature filters
  const [yearFrom, setYearFrom] = useState("");
  const [yearTo, setYearTo] = useState("");
  const [studyType, setStudyType] = useState("");
  const [openAccessOnly, setOpenAccessOnly] = useState(false);
  const [selectedSources, setSelectedSources] = useState<string[]>([]);
  const [sortBy, setSortBy] = useState<SortMode>("relevance");

  // Local catalog & evidence filters
  const [includeRetracted, setIncludeRetracted] = useState(false);
  const [modelFilter, setModelFilter] = useState("");
  const [precisionFilter, setPrecisionFilter] = useState<PrecisionOption | "">("");
  const [hardwareFilter, setHardwareFilter] = useState("");

  const [showPico, setShowPico] = useState(false);
  const [pico, setPico] = useState<PicoBreakdown>(EMPTY_PICO);

  const [selectedRecordId, setSelectedRecordId] = useState<string | null>(null);
  const [resolveInput, setResolveInput] = useState("");
  const [resolveError, setResolveError] = useState<string | null>(null);

  const providersQuery = useQuery({
    queryKey: ["literature-providers"],
    queryFn: ({ signal }) => literatureApi.listProviders(signal),
    staleTime: 30_000,
  });

  const unifiedSearchMutation = useMutation({
    mutationFn: (payload: LiteratureSearchRequest) => literatureApi.search(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["literature-providers"] });
      void queryClient.invalidateQueries({ queryKey: ["literature-history"] });
    },
  });

  // Auto-run search if reopened from History via `/app/search?q=...`
  useEffect(() => {
    const qParam = searchParams.get("q")?.trim();
    if (qParam && qParam.length >= 2 && !unifiedSearchMutation.data && !unifiedSearchMutation.isPending) {
      unifiedSearchMutation.mutate({
        query: qParam,
        limit: 20,
      });
    }
    // Run intentionally once on mount for deep-linked history queries
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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
    mutationFn: () => literatureApi.resolve({ identifier: resolveInput.trim() }),
    onSuccess: (bundle) => {
      setResolveInput("");
      setResolveError(null);
      void queryClient.invalidateQueries({ queryKey: ["papers-search"] });
      navigate(`/app/papers/${bundle.paper._id}`);
    },
    onError: (err) => {
      setResolveError(
        err instanceof ApiClientError ? err.detail : "Unable to resolve scholarly identifier.",
      );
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

  const handleToggleSource = (providerId: string) => {
    setSelectedSources((prev) =>
      prev.includes(providerId) ? prev.filter((id) => id !== providerId) : [...prev, providerId],
    );
  };

  const triggerUnifiedSearch = (q: string) => {
    const cleaned = q.trim();
    if (cleaned.length < 2) return;
    setSubmittedQuery(cleaned);
    setSearchParams({ q: cleaned }, { replace: true });
    const parsedYearFrom = yearFrom.trim() ? Number(yearFrom) : null;
    const parsedYearTo = yearTo.trim() ? Number(yearTo) : null;

    unifiedSearchMutation.mutate({
      query: cleaned,
      pico: showPico ? (pico as unknown as Record<string, unknown>) : null,
      year_from: parsedYearFrom && !Number.isNaN(parsedYearFrom) ? parsedYearFrom : null,
      year_to: parsedYearTo && !Number.isNaN(parsedYearTo) ? parsedYearTo : null,
      study_type: studyType.trim() || null,
      sources: selectedSources,
      open_access_only: openAccessOnly,
      limit: 20,
    });
  };

  const sortedUnifiedItems = useMemo(() => {
    const items = [...(unifiedSearchMutation.data?.items ?? [])];
    if (sortBy === "year_desc") {
      items.sort((a, b) => (b.paper.year ?? 0) - (a.paper.year ?? 0));
    } else if (sortBy === "citations_desc") {
      items.sort((a, b) => maxCitationCount(b) - maxCitationCount(a));
    } else if (sortBy === "oa_first") {
      items.sort(
        (a, b) => Number(b.paper.oa_status.is_oa) - Number(a.paper.oa_status.is_oa),
      );
    }
    return items;
  }, [unifiedSearchMutation.data?.items, sortBy]);

  const failedProviderMap = useMemo(() => {
    const map: Record<string, string> = {};
    for (const f of unifiedSearchMutation.data?.provider_failures ?? []) {
      map[f.provider] = `${f.error_type}: ${f.message}`;
    }
    return map;
  }, [unifiedSearchMutation.data?.provider_failures]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#606060] uppercase">
            Federated Literature Discovery
          </p>
          <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#131313]">
            Search Papers &amp; Condition-Scoped Evidence
          </h1>
        </div>
        <Button
          type="button"
          variant="secondary"
          size="sm"
          leftIcon={<Play className="h-3.5 w-3.5 text-[#606060]" />}
          loading={launchRunMutation.isPending}
          onClick={() => launchRunMutation.mutate()}
        >
          Synthesize Query
        </Button>
      </div>

      {/* Live 7-Provider Registry Status Strip */}
      <ProviderStatusStrip
        providers={providersQuery.data ?? []}
        selectedSources={selectedSources}
        onToggleSource={handleToggleSource}
        failedProviders={failedProviderMap}
        isLoading={providersQuery.isFetching}
        onRefresh={() => void providersQuery.refetch()}
      />

      {/* Unified Research Question Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (tab === "literature") {
            triggerUnifiedSearch(queryText);
          } else {
            setSubmittedQuery(queryText.trim());
          }
        }}
        className="space-y-4 rounded-2xl border border-[#131313]/12 bg-white p-5 shadow-2xs"
      >
        <div className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search
              aria-hidden="true"
              className="pointer-events-none absolute top-3.5 left-3.5 h-4 w-4 text-[#868686]"
            />
            <input
              type="search"
              aria-label="Ask a research question or search papers"
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
              placeholder="Ask a research question (e.g., How does speculative decoding affect TPOT p50 or physical activity on hypertension?)…"
              className={`${inputClassName("light")} pl-10`}
            />
          </div>
          <Button
            type="submit"
            variant="cobalt"
            size="md"
            loading={unifiedSearchMutation.isPending}
          >
            {tab === "literature" ? "Search Providers" : "Search Catalog"}
          </Button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#131313]/8 pt-3">
          <div role="tablist" aria-label="Search workspace view" className="flex flex-wrap gap-2">
            <button
              type="button"
              role="tab"
              aria-selected={tab === "literature"}
              onClick={() => setTab("literature")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-1.5 font-sans text-xs font-medium transition-colors ${
                tab === "literature"
                  ? "bg-[#131313] text-[#F4F2ED]"
                  : "bg-[#F4F2ED] text-[#464646] hover:bg-[#E7E3D8]"
              }`}
            >
              <ClaimEvidence className="h-3.5 w-3.5 text-[#9c9c9c]" aria-hidden="true" />
              <span>
                Unified Literature (
                {unifiedSearchMutation.data ? unifiedSearchMutation.data.total_results : "7 sources"})
              </span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "papers"}
              onClick={() => setTab("papers")}
              className={`rounded-lg px-3.5 py-1.5 font-sans text-xs font-medium transition-colors ${
                tab === "papers"
                  ? "bg-[#131313] text-[#F4F2ED]"
                  : "bg-[#F4F2ED] text-[#464646] hover:bg-[#E7E3D8]"
              }`}
            >
              Local Papers ({papersQuery.data?.total ?? "—"})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "evidence"}
              onClick={() => setTab("evidence")}
              className={`rounded-lg px-3.5 py-1.5 font-sans text-xs font-medium transition-colors ${
                tab === "evidence"
                  ? "bg-[#131313] text-[#F4F2ED]"
                  : "bg-[#F4F2ED] text-[#464646] hover:bg-[#E7E3D8]"
              }`}
            >
              Evidence Records ({evidenceQuery.data?.total ?? "—"})
            </button>
          </div>

          <button
            type="button"
            onClick={() => setShowPico((prev) => !prev)}
            className="inline-flex items-center gap-1.5 font-mono text-xs font-medium text-[#606060] hover:underline"
          >
            <Filter className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{showPico ? "Hide PICO Filters" : "Add PICO Criteria"}</span>
          </button>
        </div>

        {/* Tab-specific filters */}
        {tab === "literature" ? (
          <div className="grid grid-cols-1 gap-3 border-t border-[#131313]/8 pt-3 sm:grid-cols-2 lg:grid-cols-5">
            <input
              type="number"
              aria-label="Year from"
              min={1900}
              max={2100}
              value={yearFrom}
              onChange={(e) => setYearFrom(e.target.value)}
              placeholder="Year from (e.g. 2020)"
              className={`${inputClassName("light")} font-mono text-xs`}
            />
            <input
              type="number"
              aria-label="Year to"
              min={1900}
              max={2100}
              value={yearTo}
              onChange={(e) => setYearTo(e.target.value)}
              placeholder="Year to (e.g. 2026)"
              className={`${inputClassName("light")} font-mono text-xs`}
            />
            <input
              type="text"
              aria-label="Study design filter"
              value={studyType}
              onChange={(e) => setStudyType(e.target.value)}
              placeholder="Study design (e.g. trial, benchmark)"
              className={`${inputClassName("light")} text-xs`}
            />
            <select
              aria-label="Sort literature results"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortMode)}
              className="rounded-xl border border-[#131313]/16 bg-white px-3 py-2 font-mono text-xs text-[#131313]"
            >
              <option value="relevance">Sort: Relevance</option>
              <option value="year_desc">Sort: Newest first</option>
              <option value="citations_desc">Sort: Most cited (provider stat)</option>
              <option value="oa_first">Sort: Open Access first</option>
            </select>
            <label className="inline-flex items-center gap-2 rounded-xl border border-[#131313]/12 bg-[#FAF8F4] px-3 py-2 font-sans text-xs text-[#131313]">
              <input
                type="checkbox"
                checked={openAccessOnly}
                onChange={(e) => setOpenAccessOnly(e.target.checked)}
                className="h-4 w-4 rounded accent-[#606060]"
              />
              <span>Open Access only</span>
            </label>
          </div>
        ) : tab === "papers" ? (
          <label className="inline-flex items-center gap-2 font-sans text-xs text-[#464646]">
            <input
              type="checkbox"
              checked={includeRetracted}
              onChange={(e) => setIncludeRetracted(e.target.checked)}
              className="h-4 w-4 rounded accent-[#606060]"
            />
            <span>Include retracted notices in catalog results</span>
          </label>
        ) : (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              type="text"
              aria-label="Filter by model name"
              value={modelFilter}
              onChange={(e) => setModelFilter(e.target.value)}
              placeholder="Model (e.g. Llama-3 8B)"
              className={inputClassName("light")}
            />
            <select
              aria-label="Filter by precision"
              value={precisionFilter}
              onChange={(e) => setPrecisionFilter(e.target.value as PrecisionOption | "")}
              className="rounded-xl border border-[#131313]/16 bg-white px-3.5 py-2.5 font-sans text-sm text-[#131313]"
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
              placeholder="Hardware (e.g. H100)"
              className={inputClassName("light")}
            />
          </div>
        )}

        {showPico ? (
          <PicoEditorCard
            question={queryText}
            pico={pico}
            onChange={setPico}
            disabled={launchRunMutation.isPending || unifiedSearchMutation.isPending}
          />
        ) : null}
      </form>

      {/* Resolve DOI / PMID / PMCID / OpenAlex / S2 Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (resolveInput.trim().length < 2) {
            setResolveError("Enter a valid DOI, PMID, PMCID, OpenAlex ID, or Semantic Scholar ID.");
            return;
          }
          resolveMutation.mutate();
        }}
        className="flex flex-col gap-3 rounded-xl border border-[#131313]/10 bg-[#F9F7F1] p-4 sm:flex-row sm:items-center"
      >
        <div className="flex-1 space-y-1">
          <input
            type="text"
            aria-label="Resolve identifier across literature providers"
            value={resolveInput}
            onChange={(e) => {
              setResolveInput(e.target.value);
              if (resolveError) setResolveError(null);
            }}
            placeholder="Resolve DOI (10.1001/...), PMID (38000001), PMCID (PMC...), OpenAlex (W...), or S2 ID"
            className={`${inputClassName("light", Boolean(resolveError))} font-mono`}
          />
          {resolveError ? (
            <p role="alert" className="font-sans text-xs text-[#B91C1C]">
              {resolveError}
            </p>
          ) : null}
        </div>
        <Button type="submit" variant="primary" size="md" loading={resolveMutation.isPending}>
          Resolve Identifier
        </Button>
      </form>

      {/* Results View */}
      {tab === "literature" ? (
        <div className="space-y-4">
          {unifiedSearchMutation.isError ? (
            <div
              role="alert"
              className="rounded-xl border border-[#B91C1C]/35 bg-[#FEF2F2] p-4 font-sans text-xs text-[#991B1B]"
            >
              {unifiedSearchMutation.error instanceof ApiClientError
                ? unifiedSearchMutation.error.detail
                : "Unified literature search failed. Check provider connectivity or retry."}
            </div>
          ) : null}

          {unifiedSearchMutation.data ? (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#131313]/12 bg-white px-4 py-3 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge tone="cobalt">
                  Domain: {unifiedSearchMutation.data.domain}
                </StatusBadge>
                <StatusBadge tone={unifiedSearchMutation.data.cache_hit ? "jade" : "neutral"}>
                  {unifiedSearchMutation.data.cache_hit ? "Cache Hit" : "Live Provider Query"}
                </StatusBadge>
                <span className="font-mono text-[11px] text-[#545454]">
                  Succeeded: {unifiedSearchMutation.data.providers_succeeded.join(", ") || "none"}
                </span>
              </div>
              <span className="font-mono text-[11px] font-semibold text-[#131313]">
                {unifiedSearchMutation.data.total_results} deduplicated papers
              </span>
            </div>
          ) : null}

          {unifiedSearchMutation.data?.partial_failure ? (
            <div
              role="status"
              className="flex items-start gap-2.5 rounded-xl border border-[#B45309]/35 bg-[#FFFBEB] p-3.5 text-xs text-[#92400E]"
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <div>
                <p className="font-sans font-semibold">
                  Partial provider results returned
                </p>
                <p className="mt-0.5 font-mono text-[11px]">
                  Unavailable providers:{" "}
                  {unifiedSearchMutation.data.provider_failures
                    .map((f) => `${f.provider} (${f.error_type})`)
                    .join(" · ")}
                </p>
              </div>
            </div>
          ) : null}

          {unifiedSearchMutation.isPending ? (
            <div className="grid grid-cols-1 gap-4">
              <CardSkeleton />
              <CardSkeleton />
            </div>
          ) : !unifiedSearchMutation.data ? (
            <div className="rounded-2xl border border-dashed border-[#131313]/20 bg-white/80 p-10 text-center">
              <BookOpen className="mx-auto h-7 w-7 text-[#606060]" aria-hidden="true" />
              <p className="mt-3 font-sans text-sm font-semibold text-[#131313]">
                Query 7 scientific literature registries simultaneously
              </p>
              <p className="mx-auto mt-1 max-w-lg font-sans text-xs text-[#626262]">
                Enter a biomedical or ML research question above to retrieve deduplicated papers
                with source provenance, open-access license checks, and full-text rights verification.
              </p>
            </div>
          ) : sortedUnifiedItems.length === 0 ? (
            <div className="rounded-xl border border-dashed border-[#131313]/20 bg-white p-10 text-center">
              <p className="font-sans text-sm font-medium text-[#131313]">
                No papers matched your search and active filters
              </p>
            </div>
          ) : (
            <ul className="space-y-3.5">
              {sortedUnifiedItems.map(({ paper, access_rights, relevance_score, citations_by_provider }) => (
                <li
                  key={paper._id}
                  className="rounded-2xl border border-[#131313]/12 bg-white p-5 transition-all hover:border-[#606060]/45 hover:shadow-xs"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="min-w-0 flex-1 space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        {paper.year ? <StatusBadge>{paper.year}</StatusBadge> : null}
                        <StatusBadge tone="cobalt">{paper.study_type || paper.publication_type}</StatusBadge>
                        <AccessRightsBadge status={access_rights.access_status} />
                        {paper.retraction.is_retracted ? (
                          <StatusBadge tone="crimson">
                            <AlertTriangle className="mr-1 h-3 w-3" aria-hidden="true" />
                            Retracted
                          </StatusBadge>
                        ) : null}
                        <span className="font-mono text-[10px] text-[#626262]">
                          Score {relevance_score.toFixed(1)}
                        </span>
                      </div>

                      <Link
                        to={`/app/papers/${paper._id}`}
                        className="block font-sans text-base font-semibold leading-snug text-[#131313] hover:text-[#606060]"
                      >
                        {paper.title}
                      </Link>

                      <p className="font-sans text-xs text-[#565656]">
                        {paper.authors
                          .slice(0, 5)
                          .map((a) => a.name)
                          .join(", ")}
                        {paper.authors.length > 5 ? " et al." : ""}
                        {paper.venue ? ` · ${paper.venue}` : ""}
                      </p>

                      {paper.abstract ? (
                        <p className="line-clamp-3 font-sans text-xs leading-relaxed text-[#464646]">
                          {paper.abstract}
                        </p>
                      ) : (
                        <p className="font-mono text-[11px] italic text-[#727272]">
                          Abstract not supplied by queried providers.
                        </p>
                      )}

                      <div className="flex flex-wrap items-center gap-2 pt-1 font-mono text-[10px] text-[#545454]">
                        {paper.identifiers.doi ? <span>DOI: {paper.identifiers.doi}</span> : null}
                        {paper.identifiers.pmid ? <span>· PMID: {paper.identifiers.pmid}</span> : null}
                        {paper.identifiers.pmcid ? <span>· PMCID: {paper.identifiers.pmcid}</span> : null}
                        {paper.sources?.length ? (
                          <span>· Sources: {paper.sources.join(", ")}</span>
                        ) : null}
                        {citations_by_provider.map((c) =>
                          typeof c.citation_count === "number" ? (
                            <span
                              key={c.provider}
                              className="rounded bg-[#F6F4EF] px-1.5 py-0.5 text-[#131313]"
                            >
                              {c.provider}: {c.citation_count} citations
                            </span>
                          ) : null,
                        )}
                      </div>
                    </div>

                    <div className="flex shrink-0 flex-col items-end gap-2">
                      <Link
                        to={`/app/papers/${paper._id}`}
                        className="inline-flex items-center gap-1 rounded-lg bg-[#131313] px-3 py-1.5 font-sans text-xs font-medium text-white hover:bg-[#606060]"
                      >
                        <span>Inspect Paper</span>
                        <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                      {paper.canonical_url ? (
                        <a
                          href={paper.canonical_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 font-mono text-[11px] text-[#606060] hover:underline"
                        >
                          <span>Source</span>
                          <ExternalLink className="h-3 w-3" aria-hidden="true" />
                        </a>
                      ) : null}
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      ) : tab === "papers" ? (
        papersQuery.isLoading ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <CardSkeleton />
            <CardSkeleton />
          </div>
        ) : (papersQuery.data?.items ?? []).length === 0 ? (
          <div className="rounded-xl border border-dashed border-[#131313]/20 bg-white p-10 text-center">
            <BookOpen className="mx-auto h-7 w-7 text-[#868686]" aria-hidden="true" />
            <p className="mt-3 font-sans text-sm font-medium text-[#131313]">
              No matching local papers found
            </p>
            <p className="mt-1 font-sans text-xs text-[#626262]">
              Switch to <strong>Unified Literature</strong> or resolve any DOI/PMID above.
            </p>
          </div>
        ) : (
          <ul className="space-y-3">
            {papersQuery.data?.items.map((paper) => (
              <li
                key={paper._id}
                className="rounded-xl border border-[#131313]/12 bg-white p-5 transition-colors hover:border-[#606060]/45"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      {paper.year ? <StatusBadge>{paper.year}</StatusBadge> : null}
                      <StatusBadge tone="cobalt">{paper.publication_type}</StatusBadge>
                      {paper.retraction.is_retracted ? (
                        <StatusBadge tone="crimson">
                          <AlertTriangle className="mr-1 h-3 w-3" aria-hidden="true" />
                          Retracted
                        </StatusBadge>
                      ) : null}
                      {paper.oa_status.is_oa ? (
                        <StatusBadge tone="jade">Open Access</StatusBadge>
                      ) : null}
                    </div>
                    <Link
                      to={`/app/papers/${paper._id}`}
                      className="block font-sans text-base font-semibold text-[#131313] hover:text-[#606060]"
                    >
                      {paper.title}
                    </Link>
                    <p className="font-sans text-xs text-[#565656]">
                      {paper.authors
                        .slice(0, 4)
                        .map((a) => a.name)
                        .join(", ")}
                      {paper.authors.length > 4 ? " et al." : ""}
                      {paper.venue ? ` · ${paper.venue}` : ""}
                    </p>
                    <p className="font-mono text-[11px] text-[#626262]">
                      {paper.identifiers.doi ? `DOI: ${paper.identifiers.doi}` : paper.canonical_key}
                    </p>
                  </div>
                  <Link
                    to={`/app/papers/${paper._id}`}
                    className="rounded-lg border border-[#131313]/14 px-3 py-1.5 font-sans text-xs font-medium text-[#131313] hover:border-[#606060] hover:text-[#606060]"
                  >
                    Inspect Evidence →
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        )
      ) : evidenceQuery.isLoading ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <CardSkeleton />
          <CardSkeleton />
        </div>
      ) : (evidenceQuery.data?.items ?? []).length === 0 ? (
        <div className="rounded-xl border border-dashed border-[#131313]/20 bg-white p-10 text-center">
          <p className="font-sans text-sm font-medium text-[#131313]">
            No evidence records matched those execution conditions
          </p>
        </div>
      ) : (
        <ul className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {evidenceQuery.data?.items.map((rec) => (
            <li
              key={rec._id}
              className="flex flex-col justify-between space-y-3 rounded-xl border border-[#131313]/12 bg-white p-5 transition-colors hover:border-[#606060]/45"
            >
              <div className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <StatusBadge tone={toneForReviewStatus(rec.review_history.status)}>
                    {rec.review_history.status.replace("_", " ")}
                  </StatusBadge>
                  <span className="font-mono text-[11px] text-[#626262]">
                    {rec.conditions.precision} · {rec.conditions.hardware_sku || "Hardware?"}
                  </span>
                </div>
                <p className="font-mono text-lg font-semibold text-[#131313] tabular-nums">
                  {rec.measurement.metric_name}: {rec.measurement.numeric_value}{" "}
                  <span className="text-xs font-normal text-[#565656]">{rec.measurement.unit}</span>
                </p>
                <p className="font-serif text-sm italic text-[#464646]">
                  “{rec.claim.verbatim_quote}”
                </p>
              </div>
              <div className="flex items-center justify-between border-t border-[#131313]/8 pt-3">
                <Link
                  to={`/app/papers/${rec.paper_id}`}
                  className="font-sans text-xs font-medium text-[#464646] hover:text-[#131313]"
                >
                  Open Paper →
                </Link>
                <button
                  type="button"
                  onClick={() => setSelectedRecordId(rec._id)}
                  className="font-mono text-xs font-medium text-[#606060] hover:underline"
                >
                  Trace Lineage
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}

      <TraceabilityDrawer
        recordId={selectedRecordId}
        onClose={() => setSelectedRecordId(null)}
      />
    </div>
  );
}
