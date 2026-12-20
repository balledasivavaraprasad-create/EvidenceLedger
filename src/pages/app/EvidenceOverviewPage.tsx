import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Check, GitCompare, Plus, RefreshCw, Trash2 } from "@/components/icons";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/Button";
import { FormField, inputClassName } from "@/components/ui/FormField";
import { ModalDialog } from "@/components/ui/ModalDialog";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { ParetoFrontierChart } from "@/components/workspace/ParetoFrontierChart";
import { TraceabilityDrawer } from "@/components/workspace/TraceabilityDrawer";
import { ApiClientError } from "@/lib/api/client";
import { comparabilityApi, watchlistsApi } from "@/lib/api/comparability";
import type { ParetoFrontierResponse, WatchlistDocument, WatchlistEventDocument } from "@/lib/api/contracts";
import { papersApi } from "@/lib/api/papers";

export function EvidenceOverviewPage() {
  const queryClient = useQueryClient();

  const [selectedRecordIds, setSelectedRecordIds] = useState<string[]>([]);
  const [referenceRecordId, setReferenceRecordId] = useState<string>("");
  const [xMetric, setXMetric] = useState("TPOT_p50");
  const [yMetric, setYMetric] = useState("throughput_per_gpu");
  const [requireSameHardware, setRequireSameHardware] = useState(true);
  const [allowMixedPrecision, setAllowMixedPrecision] = useState(true);
  const [frontierResult, setFrontierResult] = useState<ParetoFrontierResponse | null>(null);
  const [compareError, setCompareError] = useState<string | null>(null);

  const [inspectRecordId, setInspectRecordId] = useState<string | null>(null);

  // Watchlist creation state
  const [watchlistOpen, setWatchlistOpen] = useState(false);
  const [wlName, setWlName] = useState("");
  const [wlModels, setWlModels] = useState("");
  const [wlKeywords, setWlKeywords] = useState("");
  const [selectedWatchlistId, setSelectedWatchlistId] = useState<string | null>(null);

  const evidenceQuery = useQuery({
    queryKey: ["evidence-catalog"],
    queryFn: ({ signal }) => papersApi.searchEvidence({ limit: 50 }, signal),
  });

  const watchlistsQuery = useQuery({
    queryKey: ["watchlists"],
    queryFn: ({ signal }) => watchlistsApi.list(signal),
  });

  const eventsQuery = useQuery({
    queryKey: ["watchlist-events", selectedWatchlistId],
    queryFn: ({ signal }) => watchlistsApi.listEvents(selectedWatchlistId ?? "", signal),
    enabled: Boolean(selectedWatchlistId),
  });

  const records = evidenceQuery.data?.items ?? [];

  useEffect(() => {
    if (records.length >= 2 && selectedRecordIds.length === 0) {
      const defaults = records.slice(0, Math.min(8, records.length)).map((r) => r._id);
      setSelectedRecordIds(defaults);
      setReferenceRecordId(defaults[0]);
    }
  }, [records, selectedRecordIds.length]);

  useEffect(() => {
    const firstWl = watchlistsQuery.data?.[0];
    if (firstWl && !selectedWatchlistId) {
      setSelectedWatchlistId(firstWl._id);
    }
  }, [watchlistsQuery.data, selectedWatchlistId]);

  const paretoMutation = useMutation({
    mutationFn: () =>
      comparabilityApi.computeParetoFrontier({
        record_ids: selectedRecordIds,
        x_metric: xMetric,
        y_metric: yMetric,
        reference_record_id: referenceRecordId || null,
        require_same_hardware: requireSameHardware,
        allow_mixed_precision: allowMixedPrecision,
      }),
    onSuccess: (res) => {
      setCompareError(null);
      setFrontierResult(res);
    },
    onError: (err) => {
      setCompareError(
        err instanceof ApiClientError ? err.detail : "Could not compute Pareto comparability.",
      );
    },
  });

  const createWatchlistMutation = useMutation({
    mutationFn: () =>
      watchlistsApi.create({
        name: wlName.trim(),
        model_names: wlModels
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        keywords: wlKeywords
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        alert_on_retraction: true,
        alert_on_new_evidence: true,
      }),
    onSuccess: (created) => {
      setWatchlistOpen(false);
      setWlName("");
      setWlModels("");
      setWlKeywords("");
      setSelectedWatchlistId(created._id);
      void queryClient.invalidateQueries({ queryKey: ["watchlists"] });
    },
  });

  const evaluateWatchlistMutation = useMutation({
    mutationFn: (id: string) => watchlistsApi.evaluate(id),
    onSuccess: (_res, id) => {
      void queryClient.invalidateQueries({ queryKey: ["watchlists"] });
      void queryClient.invalidateQueries({ queryKey: ["watchlist-events", id] });
    },
  });

  const deleteWatchlistMutation = useMutation({
    mutationFn: (id: string) => watchlistsApi.remove(id),
    onSuccess: () => {
      setSelectedWatchlistId(null);
      void queryClient.invalidateQueries({ queryKey: ["watchlists"] });
    },
  });

  const ackMutation = useMutation({
    mutationFn: (eventId: string) => watchlistsApi.acknowledgeEvent(eventId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["watchlist-events", selectedWatchlistId] });
    },
  });

  const toggleRecordSelection = (id: string) => {
    setSelectedRecordIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  return (
    <div className="space-y-10">
      {/* Condition-Gated Comparability & Pareto Frontier */}
      <section className="space-y-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#606060] uppercase">
              Comparability Engine
            </p>
            <h1 className="mt-1 font-sans text-2xl font-semibold tracking-[-0.025em] text-[#131313]">
              Evidence &amp; Condition-Gated Pareto Frontier
            </h1>
            <p className="mt-1 font-sans text-sm text-[#565656]">
              Select extracted records to verify hardware, precision, and workload envelope matching
              before plotting comparisons.
            </p>
          </div>
        </div>

        <div className="rounded-xl border border-[#131313]/12 bg-white p-5 shadow-2xs space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <FormField label="X-axis metric">
              {(a11y) => (
                <input
                  {...a11y}
                  type="text"
                  value={xMetric}
                  onChange={(e) => setXMetric(e.target.value)}
                  className={`${inputClassName("light")} font-mono text-xs!`}
                />
              )}
            </FormField>

            <FormField label="Y-axis metric">
              {(a11y) => (
                <input
                  {...a11y}
                  type="text"
                  value={yMetric}
                  onChange={(e) => setYMetric(e.target.value)}
                  className={`${inputClassName("light")} font-mono text-xs!`}
                />
              )}
            </FormField>

            <FormField label="Reference envelope record">
              {(a11y) => (
                <select
                  {...a11y}
                  value={referenceRecordId}
                  onChange={(e) => setReferenceRecordId(e.target.value)}
                  className={`${inputClassName("light")} font-mono text-xs!`}
                >
                  <option value="">Auto-select first compatible</option>
                  {records.map((rec) => (
                    <option key={rec._id} value={rec._id}>
                      {rec.conditions.model_name} ({rec.conditions.precision},{" "}
                      {rec.conditions.hardware_sku || "?"})
                    </option>
                  ))}
                </select>
              )}
            </FormField>

            <div className="flex flex-col justify-end gap-2">
              <label className="inline-flex items-center gap-2 font-sans text-xs text-[#464646]">
                <input
                  type="checkbox"
                  checked={requireSameHardware}
                  onChange={(e) => setRequireSameHardware(e.target.checked)}
                  className="h-4 w-4 accent-[#606060]"
                />
                <span>Enforce same GPU SKU</span>
              </label>
              <label className="inline-flex items-center gap-2 font-sans text-xs text-[#464646]">
                <input
                  type="checkbox"
                  checked={allowMixedPrecision}
                  onChange={(e) => setAllowMixedPrecision(e.target.checked)}
                  className="h-4 w-4 accent-[#606060]"
                />
                <span>Allow mixed precision (flag delta)</span>
              </label>
            </div>
          </div>

          {compareError ? (
            <p role="alert" className="font-sans text-xs text-[#B91C1C]">
              {compareError}
            </p>
          ) : null}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#131313]/8 pt-3">
            <span className="font-mono text-xs text-[#626262]">
              {selectedRecordIds.length} records selected for comparison
            </span>
            <Button
              type="button"
              variant="cobalt"
              size="md"
              disabled={selectedRecordIds.length < 2}
              loading={paretoMutation.isPending}
              leftIcon={<GitCompare className="h-4 w-4" />}
              onClick={() => paretoMutation.mutate()}
            >
              Compute Condition Frontier
            </Button>
          </div>
        </div>

        {frontierResult ? <ParetoFrontierChart frontier={frontierResult} /> : null}

        {/* Selectable Catalog Table */}
        <div className="rounded-xl border border-[#131313]/12 bg-white overflow-hidden">
          <div className="border-b border-[#131313]/10 bg-[#FAF9F5] px-5 py-3 flex items-center justify-between">
            <h2 className="font-sans text-xs font-semibold tracking-wide text-[#131313] uppercase">
              Persisted Evidence Ledger ({records.length})
            </h2>
            <Link to="/app/search" className="font-sans text-xs text-[#606060] hover:underline">
              Ingest additional papers →
            </Link>
          </div>
          {evidenceQuery.isLoading ? (
            <div className="p-4">
              <CardSkeleton />
            </div>
          ) : records.length === 0 ? (
            <div className="p-8 text-center font-sans text-xs text-[#626262]">
              No extracted evidence records found yet. Resolve and ingest a paper via{" "}
              <Link to="/app/search" className="text-[#606060] underline">
                Search &amp; Discover
              </Link>
              .
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#131313]/10 bg-[#FAF9F5] font-mono text-[11px] text-[#626262] uppercase">
                    <th className="px-4 py-2.5">Compare</th>
                    <th className="px-4 py-2.5">Metric</th>
                    <th className="px-4 py-2.5">Model / Precision / GPU</th>
                    <th className="px-4 py-2.5">Traceability</th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((rec) => {
                    const checked = selectedRecordIds.includes(rec._id);
                    return (
                      <tr key={rec._id} className="border-b border-[#131313]/6 last:border-b-0">
                        <td className="px-4 py-3">
                          <input
                            type="checkbox"
                            aria-label={`Select ${rec.conditions.model_name} ${rec.measurement.metric_name}`}
                            checked={checked}
                            onChange={() => toggleRecordSelection(rec._id)}
                            className="h-4 w-4 accent-[#606060]"
                          />
                        </td>
                        <td className="px-4 py-3 font-mono font-semibold text-[#131313] tabular-nums">
                          {rec.measurement.metric_name}: {rec.measurement.numeric_value}{" "}
                          <span className="font-normal text-[#626262]">{rec.measurement.unit}</span>
                        </td>
                        <td className="px-4 py-3 font-mono text-[#464646]">
                          {rec.conditions.model_name} · {rec.conditions.precision} ·{" "}
                          {rec.conditions.hardware_sku || "?"}
                        </td>
                        <td className="px-4 py-3">
                          <Button
                            type="button"
                            variant="secondary"
                            size="sm"
                            onClick={() => setInspectRecordId(rec._id)}
                          >
                            Inspect
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </section>

      {/* Watchlists & Retraction Alerts */}
      <section id="watchlists" className="space-y-4 border-t border-[#131313]/12 pt-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-[11px] font-medium tracking-[0.14em] text-[#B45309] uppercase">
              Continuous Monitoring
            </p>
            <h2 className="mt-1 font-sans text-xl font-semibold text-[#131313]">
              Watchlists &amp; Retraction Alerts
            </h2>
          </div>
          <Button
            type="button"
            variant="primary"
            size="sm"
            leftIcon={<Plus className="h-3.5 w-3.5" />}
            onClick={() => setWatchlistOpen(true)}
          >
            New Watchlist
          </Button>
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="space-y-3 lg:col-span-5">
            {(watchlistsQuery.data ?? []).length === 0 ? (
              <div className="rounded-xl border border-dashed border-[#131313]/20 bg-white p-6 text-center font-sans text-xs text-[#626262]">
                No active watchlists. Monitor models or keywords for retraction notices and new
                measurements.
              </div>
            ) : (
              (watchlistsQuery.data ?? []).map((wl: WatchlistDocument) => (
                <div
                  key={wl._id}
                  className={`rounded-xl border p-4 transition-colors ${
                    selectedWatchlistId === wl._id
                      ? "border-[#606060] bg-[#f5f5f5]/60"
                      : "border-[#131313]/12 bg-white"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedWatchlistId(wl._id)}
                      className="text-left font-sans text-sm font-semibold text-[#131313] hover:text-[#606060]"
                    >
                      {wl.name}
                    </button>
                    <div className="flex items-center gap-1">
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        loading={
                          evaluateWatchlistMutation.isPending &&
                          evaluateWatchlistMutation.variables === wl._id
                        }
                        onClick={() => evaluateWatchlistMutation.mutate(wl._id)}
                        aria-label={`Evaluate watchlist ${wl.name}`}
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => deleteWatchlistMutation.mutate(wl._id)}
                        aria-label={`Delete watchlist ${wl.name}`}
                      >
                        <Trash2 className="h-3.5 w-3.5 text-[#991B1B]" />
                      </Button>
                    </div>
                  </div>
                  <p className="mt-1 font-mono text-[11px] text-[#626262]">
                    Models: {wl.model_names.join(", ") || "any"} · Keywords:{" "}
                    {wl.keywords.join(", ") || "none"}
                  </p>
                </div>
              ))
            )}
          </div>

          <div className="rounded-xl border border-[#131313]/12 bg-white p-5 lg:col-span-7">
            <div className="mb-3 flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 font-sans text-sm font-semibold text-[#131313]">
                <Bell className="h-4 w-4 text-[#B45309]" aria-hidden="true" />
                Detected Events
              </span>
              {selectedWatchlistId ? (
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  loading={evaluateWatchlistMutation.isPending}
                  onClick={() => evaluateWatchlistMutation.mutate(selectedWatchlistId)}
                >
                  Evaluate Now
                </Button>
              ) : null}
            </div>

            {(eventsQuery.data ?? []).length === 0 ? (
              <p className="py-6 text-center font-sans text-xs text-[#626262]">
                No events recorded for this watchlist yet.
              </p>
            ) : (
              <ul className="space-y-2.5">
                {(eventsQuery.data ?? []).map((ev: WatchlistEventDocument) => (
                  <li
                    key={ev._id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#131313]/10 bg-[#FAF9F5] p-3"
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <StatusBadge
                          tone={ev.event_type === "retraction_detected" ? "crimson" : "cobalt"}
                        >
                          {ev.event_type.replace("_", " ")}
                        </StatusBadge>
                        {ev.acknowledged ? <StatusBadge tone="jade">Acknowledged</StatusBadge> : null}
                      </div>
                      <p className="font-sans text-xs text-[#131313]">{ev.summary}</p>
                    </div>
                    {!ev.acknowledged ? (
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        leftIcon={<Check className="h-3.5 w-3.5" />}
                        onClick={() => ackMutation.mutate(ev._id)}
                      >
                        Acknowledge
                      </Button>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      <ModalDialog
        open={watchlistOpen}
        onClose={() => setWatchlistOpen(false)}
        title="Create Retraction & Evidence Watchlist"
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!wlName.trim()) return;
            createWatchlistMutation.mutate();
          }}
          className="space-y-4"
        >
          <FormField label="Watchlist name" required>
            {(a11y) => (
              <input
                {...a11y}
                type="text"
                value={wlName}
                onChange={(e) => setWlName(e.target.value)}
                placeholder="e.g., Llama-3 70B FP8 Regressions"
                className={inputClassName("light")}
              />
            )}
          </FormField>
          <FormField label="Model names (comma-separated)">
            {(a11y) => (
              <input
                {...a11y}
                type="text"
                value={wlModels}
                onChange={(e) => setWlModels(e.target.value)}
                placeholder="Llama-3-70B, Qwen2.5-72B"
                className={inputClassName("light")}
              />
            )}
          </FormField>
          <FormField label="Keywords (comma-separated)">
            {(a11y) => (
              <input
                {...a11y}
                type="text"
                value={wlKeywords}
                onChange={(e) => setWlKeywords(e.target.value)}
                placeholder="speculative decoding, vLLM, paged attention"
                className={inputClassName("light")}
              />
            )}
          </FormField>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setWatchlistOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="cobalt" loading={createWatchlistMutation.isPending}>
              Create Watchlist
            </Button>
          </div>
        </form>
      </ModalDialog>

      <TraceabilityDrawer
        recordId={inspectRecordId}
        onClose={() => setInspectRecordId(null)}
      />
    </div>
  );
}
