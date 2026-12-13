import { useQuery } from "@tanstack/react-query";
import { History } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { inputClassName } from "@/components/ui/FormField";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { workspacesApi } from "@/lib/api/workspaces";

export function ResearchHistoryPage() {
  const [filterText, setFilterText] = useState("");
  const runsQuery = useQuery({
    queryKey: ["research-runs"],
    queryFn: ({ signal }) => workspacesApi.listRuns(signal),
  });

  const filteredRuns = (runsQuery.data ?? []).filter((run) =>
    run.question.toLowerCase().includes(filterText.trim().toLowerCase()),
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#2563EB] uppercase">
            Audit Log
          </p>
          <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#0E141B]">
            Research Run History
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

      {runsQuery.isLoading ? (
        <div className="space-y-3">
          <CardSkeleton />
          <CardSkeleton />
        </div>
      ) : filteredRuns.length === 0 ? (
        <div className="rounded-xl border border-dashed border-[#0E141B]/20 bg-white p-10 text-center">
          <History className="mx-auto h-7 w-7 text-[#7D8796]" aria-hidden="true" />
          <p className="mt-3 font-sans text-sm font-medium text-[#0E141B]">
            No matching research runs
          </p>
          <Link to="/app" className="mt-2 inline-block font-sans text-xs text-[#2563EB] hover:underline">
            Launch a query from Dashboard →
          </Link>
        </div>
      ) : (
        <ul className="space-y-3">
          {filteredRuns.map((run) => (
            <li
              key={run._id}
              className="rounded-xl border border-[#0E141B]/12 bg-white p-5 transition-colors hover:border-[#2563EB]/45"
            >
              <Link to={`/app/research/${run._id}`} className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1">
                  <p className="font-sans text-base font-semibold text-[#0E141B]">
                    {run.question}
                  </p>
                  <p className="font-mono text-xs text-[#586375]">
                    {run.paper_ids.length} papers · {run.evidence_record_ids.length} evidence records ·{" "}
                    {new Date(run.created_at).toLocaleString()}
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
    </div>
  );
}
