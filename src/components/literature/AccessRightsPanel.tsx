import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  FileDown,
  Lock,
  RefreshCw,
  ShieldCheck,
  ShieldQuestion,
} from "@/components/icons";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ApiClientError } from "@/lib/api/client";
import type {
  AccessStatus,
  PaperAccessRightsDocument,
  TriStatePermission,
} from "@/lib/api/contracts";
import { literatureApi } from "@/lib/api/literature";

interface AccessRightsPanelProps {
  paperId: string;
  initialRights?: PaperAccessRightsDocument | null;
}

function accessStatusBadge(status: AccessStatus): {
  label: string;
  tone: "jade" | "cobalt" | "amber" | "crimson" | "neutral";
} {
  switch (status) {
    case "open_access":
      return { label: "Open Access", tone: "jade" };
    case "repository_copy_available":
      return { label: "Repository Copy Available", tone: "cobalt" };
    case "licensed_access":
      return { label: "Licensed Access", tone: "amber" };
    case "abstract_only":
      return { label: "Abstract Only", tone: "amber" };
    case "restricted":
      return { label: "Restricted", tone: "crimson" };
    case "unavailable":
      return { label: "Unavailable", tone: "crimson" };
    default:
      return { label: "Permissions Unknown", tone: "neutral" };
  }
}

function PermissionPill({ label, value }: { label: string; value: TriStatePermission }) {
  const tone =
    value === "allowed"
      ? "border-[#1B7F5C]/30 bg-[#1B7F5C]/8 text-[#15694B]"
      : value === "denied"
        ? "border-[#B91C1C]/30 bg-[#FEF2F2] text-[#991B1B]"
        : "border-[#B45309]/30 bg-[#FFFBEB] text-[#92400E]";
  const Icon =
    value === "allowed" ? ShieldCheck : value === "denied" ? Lock : ShieldQuestion;

  return (
    <div className={`flex items-center justify-between rounded-lg border px-3 py-2 ${tone}`}>
      <span className="font-mono text-[11px] font-medium">{label}</span>
      <span className="inline-flex items-center gap-1 font-mono text-[11px] font-semibold uppercase">
        <Icon className="h-3.5 w-3.5" aria-hidden="true" />
        <span>{value}</span>
      </span>
    </div>
  );
}

/**
 * Displays tri-state licensing & full-text rights returned by `GET .../access`,
 * gates `POST .../retrieve` cleanly (never treats `unknown` as allowed), and
 * polls `GET /api/v1/literature/jobs/{job_id}` until completion or failure.
 */
export function AccessRightsPanel({ paperId, initialRights }: AccessRightsPanelProps) {
  const queryClient = useQueryClient();
  const [runRagExtraction, setRunRagExtraction] = useState(false);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [retrieveError, setRetrieveError] = useState<string | null>(null);

  const accessQuery = useQuery({
    queryKey: ["paper-access", paperId],
    queryFn: ({ signal }) => literatureApi.getPaperAccess(paperId, signal),
    initialData: initialRights
      ? { paper_id: paperId, access_rights: initialRights }
      : undefined,
    enabled: Boolean(paperId),
  });

  const jobQuery = useQuery({
    queryKey: ["literature-job", activeJobId],
    queryFn: ({ signal }) => literatureApi.getJob(activeJobId!, signal),
    enabled: Boolean(activeJobId),
    refetchInterval: (query) => {
      const st = query.state.data?.status;
      if (!st || st === "queued" || st === "running") {
        return 1200;
      }
      return false;
    },
  });

  const rights = accessQuery.data?.access_rights ?? initialRights ?? null;
  const activeJob = jobQuery.data;

  useEffect(() => {
    if (activeJob?.status === "completed") {
      void queryClient.invalidateQueries({ queryKey: ["literature-paper", paperId] });
      void queryClient.invalidateQueries({ queryKey: ["paper", paperId] });
      void queryClient.invalidateQueries({ queryKey: ["paper-evidence", paperId] });
    }
  }, [activeJob?.status, paperId, queryClient]);

  const retrieveMutation = useMutation({
    mutationFn: () =>
      literatureApi.retrieveFulltext(paperId, {
        run_rag_extraction: runRagExtraction,
        preferred_provider: rights?.retrieval_method ?? null,
      }),
    onSuccess: (res) => {
      setRetrieveError(null);
      setActiveJobId(res.job._id);
    },
    onError: (err) => {
      setRetrieveError(
        err instanceof ApiClientError
          ? err.detail
          : "Full-text retrieval could not be queued.",
      );
    },
  });

  if (!rights) return null;

  const badge = accessStatusBadge(rights.access_status);
  const retrievalAllowed =
    rights.tdm_permitted === "allowed" && rights.storage_permitted === "allowed";
  const aiAllowed = rights.ai_processing_permitted === "allowed";
  const isJobRunning =
    activeJob?.status === "queued" || activeJob?.status === "running";

  return (
    <section
      aria-label="Full-text access rights and retrieval"
      className="space-y-4 rounded-2xl border border-[#131313]/12 bg-white/95 p-5 shadow-xs"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-mono text-[10px] font-semibold tracking-[0.14em] text-[#606060] uppercase">
            Full-Text Access &amp; Licensing
          </p>
          <h2 className="mt-0.5 font-sans text-sm font-semibold text-[#131313]">
            Rights Verification &amp; Permitted Retrieval
          </h2>
        </div>
        <StatusBadge tone={badge.tone}>{badge.label}</StatusBadge>
      </div>

      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
        <PermissionPill label="TDM / Retrieval" value={rights.tdm_permitted} />
        <PermissionPill label="Artifact Storage" value={rights.storage_permitted} />
        <PermissionPill label="AI / RAG Processing" value={rights.ai_processing_permitted} />
      </div>

      <div className="space-y-1.5 rounded-xl border border-[#131313]/10 bg-[#FAF8F4] p-3.5 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="font-mono text-[11px] text-[#545454]">
            License:{" "}
            <strong className="text-[#131313]">
              {rights.license_name || "Unverified / Not disclosed"}
            </strong>
            {rights.license_source ? ` (via ${rights.license_source})` : ""}
          </span>
          {rights.license_url ? (
            <a
              href={rights.license_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 font-mono text-[11px] text-[#606060] hover:underline"
            >
              <span>License terms</span>
              <ExternalLink className="h-3 w-3" aria-hidden="true" />
            </a>
          ) : null}
        </div>
        {rights.usage_terms ? (
          <p className="font-sans text-xs text-[#464646]">{rights.usage_terms}</p>
        ) : null}
        {rights.fulltext_format !== "none" ? (
          <p className="font-mono text-[11px] text-[#545454]">
            Preferred format: <span className="text-[#131313] uppercase">{rights.fulltext_format}</span>
            {rights.article_version ? ` · Version: ${rights.article_version}` : ""}
          </p>
        ) : null}
      </div>

      {/* OA Locations */}
      {rights.oa_locations.length > 0 ? (
        <div className="space-y-1.5">
          <p className="font-mono text-[10px] font-semibold tracking-wider text-[#545454] uppercase">
            Resolved Open-Access Locations ({rights.oa_locations.length})
          </p>
          <ul className="space-y-1">
            {rights.oa_locations.slice(0, 4).map((loc) => (
              <li
                key={`${loc.source_provider}-${loc.url}`}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[#131313]/8 bg-white px-3 py-1.5 font-mono text-[11px]"
              >
                <span className="text-[#545454]">
                  {loc.source_provider} · {loc.host_type}
                  {loc.license ? ` · ${loc.license}` : ""}
                </span>
                <a
                  href={loc.xml_url || loc.pdf_url || loc.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[#606060] hover:underline"
                >
                  <span>{loc.xml_url ? "XML" : loc.pdf_url ? "PDF" : "Source"}</span>
                  <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </a>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

      {/* Retrieval Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#131313]/10 pt-3">
        <label
          className={`flex items-center gap-2 font-sans text-xs ${
            aiAllowed ? "text-[#131313]" : "cursor-not-allowed text-[#727272]"
          }`}
        >
          <input
            type="checkbox"
            checked={runRagExtraction}
            disabled={!aiAllowed || isJobRunning}
            onChange={(e) => setRunRagExtraction(e.target.checked)}
            className="h-4 w-4 rounded border-[#131313]/25 text-[#606060]"
          />
          <span>
            Run Gemini evidence extraction after retrieval{" "}
            {!aiAllowed ? "(blocked until AI license confirmed)" : ""}
          </span>
        </label>

        <Button
          type="button"
          variant={retrievalAllowed ? "cobalt" : "secondary"}
          size="sm"
          disabled={!retrievalAllowed || isJobRunning}
          loading={retrieveMutation.isPending || isJobRunning}
          leftIcon={<FileDown className="h-3.5 w-3.5" />}
          onClick={() => retrieveMutation.mutate()}
        >
          {isJobRunning
            ? `Retrieving (${activeJob?.processing_stage ?? "running"})…`
            : retrievalAllowed
              ? "Retrieve Permitted Full Text"
              : "Retrieval Blocked by Rights"}
        </Button>
      </div>

      {retrieveError ? (
        <p role="alert" className="font-sans text-xs text-[#B91C1C]">
          {retrieveError}
        </p>
      ) : null}

      {/* Real Backend Job Status */}
      {activeJob ? (
        <div
          aria-live="polite"
          className={`rounded-xl border p-3.5 text-xs ${
            activeJob.status === "completed"
              ? "border-[#1B7F5C]/35 bg-[#ECFDF5] text-[#065F46]"
              : activeJob.status === "failed"
                ? "border-[#B91C1C]/35 bg-[#FEF2F2] text-[#991B1B]"
                : "border-[#606060]/30 bg-[#f5f5f5] text-[#3a3a3a]"
          }`}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 font-mono font-semibold">
              {activeJob.status === "completed" ? (
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              ) : activeJob.status === "failed" ? (
                <AlertTriangle className="h-4 w-4" aria-hidden="true" />
              ) : (
                <RefreshCw className="h-4 w-4 animate-spin" aria-hidden="true" />
              )}
              <span>
                Job {activeJob._id.slice(0, 8)} · {activeJob.status.toUpperCase()} (
                {activeJob.processing_stage})
              </span>
            </span>
            <span className="font-mono text-[11px]">
              {activeJob.chunks_created} chunks persisted
            </span>
          </div>
          {activeJob.error_message ? (
            <div className="mt-2 flex items-center justify-between gap-2">
              <p className="font-sans text-xs">{activeJob.error_message}</p>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => retrieveMutation.mutate()}
              >
                Retry
              </Button>
            </div>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
