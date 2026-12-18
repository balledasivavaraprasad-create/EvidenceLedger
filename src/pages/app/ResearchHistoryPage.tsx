import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, History, Search } from "lucide-react";
import { lazy, Suspense, useState } from "react";
import { Link } from "react-router-dom";
import { inputClassName } from "@/components/ui/FormField";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { literatureApi } from "@/lib/api/literature";
import { workspacesApi } from "@/lib/api/workspaces";

const ArchiveAnalyticsChart = lazy(() =>
  import("@/components/workspace/ArchiveAnalyticsChart").then((m) => ({
    default: m.ArchiveAnalyticsChart,
  })),
);

export function ResearchHistoryPage() {
  const [filterText, setFilterText] = useState("");

  const litHistoryQuery = useQuery({
    queryKey: ["literature-history"],
    queryFn: ({ signal }) => literatureApi.listHistory(30, signal),
  });

  const runsQuery = useQuery({
    queryKey: ["research-runs"],
    queryFn: ({ signal }) => workspacesApi.listRuns(signal),
  });

  const q = filterText.trim().toLowerCase();
  const filteredSearches = (litHistoryQuery.data ?? []).filter((item) =>
    item.query.toLowerCase().includes(q),
  );
  const filteredRuns = (runsQuery.data ?? []).filter((run) =>
    run.question.toLowerCase().includes(q),
  );

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#2563EB] uppercase">
            Audit Log
          </p>
          <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#0E141B]">
            Research &amp; Literature Search History
          </h1>
        </div>
        <input
          type="search"
          aria-label="Filter research history"
          value={filterText}
          onChange={(e) => setFilterText(e.target.value)}
          placeholder="Filter by question…"
          className={`${inputClassName("light")} max-w-xs`}
        />
      </div>

      <Suspense fallback={<CardSkeleton />}>
        <ArchiveAnalyticsChart runs={runsQuery.data ?? []} />
      </Suspense>

      {/* Unified Literature Searches (`GET /api/v1/literature/history`) */}
      <section className="space-y-3">
        <h2 className="font-sans text-base font-semibold text-[#0E141B]">
          Unified Literature Searches ({filteredSearches.length})
        </h2>
        {litHistoryQuery.isLoading ? (
          <CardSkeleton />
        ) : filteredSearches.length === 0 ? (
          <div className="rounded-xl border border-dashed border-[#0E141B]/20 bg-white p-7 text-center">
            <Search className="mx-auto h-6 w-6 text-[#7D8796]" aria-hidden="true" />
            <p className="mt-2 font-sans text-sm font-medium text-[#0E141B]">
              No literature searches recorded yet
            </p>
            <Link
              to="/app/search"
              className="mt-1.5 inline-block font-sans text-xs text-[#2563EB] hover:underline"
            >
              Run a federated search in Search &amp; Discover →
            </Link>
          </div>
        ) : (
          <ul className="space-y-3">
            {filteredSearches.map((item) => (
              <li
                key={item._id}
                className="rounded-xl border border-[#0E141B]/12 bg-white p-5 transition-colors hover:border-[#2563EB]/45"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge tone="cobalt">{item.domain}</StatusBadge>
                      {item.provider_failures.length > 0 ? (
                        <StatusBadge tone="amber">
                          Partial ({item.provider_failures.length} failed)
                        </StatusBadge>
                      ) : (
                        <StatusBadge tone="jade">Complete</StatusBadge>
                      )}
                    </div>
                    <p className="font-sans text-base font-semibold text-[#0E141B]">
                      {item.query}
                    </p>
                    <p className="font-mono text-xs text-[#586375]">
                      {item.result_count} papers · Providers:{" "}
                      {item.providers_succeeded.join(", ") || "none"} ·{" "}
                      {new Date(item.created_at).toLocaleString()}
                    </p>
                  </div>

                  <Link
                    to={`/app/search?q=${encodeURIComponent(item.query)}`}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#0E141B] px-3 py-1.5 font-sans text-xs font-medium text-white hover:bg-[#2563EB]"
                  >
                    <span>Reopen Search</span>
                    <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* PICO Synthesis Runs */}
      <section className="space-y-3">
        <h2 className="font-sans text-base font-semibold text-[#0E141B]">
          PICO Research Synthesis Runs ({filteredRuns.length})
        </h2>
        {runsQuery.isLoading ? (
          <div className="space-y-3">
            <CardSkeleton />
          </div>
        ) : filteredRuns.length === 0 ? (
          <div className="rounded-xl border border-dashed border-[#0E141B]/20 bg-white p-7 text-center">
            <History className="mx-auto h-6 w-6 text-[#7D8796]" aria-hidden="true" />
            <p className="mt-2 font-sans text-sm font-medium text-[#0E141B]">
              No matching synthesis runs
            </p>
            <Link
              to="/app"
              className="mt-1.5 inline-block font-sans text-xs text-[#2563EB] hover:underline"
            >
              Launch a synthesis from Dashboard →
            </Link>
          </div>
        ) : (
          <ul className="space-y-3">
            {filteredRuns.map((run) => (
              <li
                key={run._id}
                className="rounded-xl border border-[#0E141B]/12 bg-white p-5 transition-colors hover:border-[#2563EB]/45"
              >
                <Link
                  to={`/app/research/${run._id}`}
                  className="flex flex-wrap items-start justify-between gap-3"
                >
                  <div className="space-y-1">
                    <p className="font-sans text-base font-semibold text-[#0E141B]">
                      {run.question}
                    </p>
                    <p className="font-mono text-xs text-[#586375]">
                      {run.paper_ids.length} papers · {run.evidence_record_ids.length} evidence
                      records · {new Date(run.created_at).toLocaleString()}
                    </p>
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
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
