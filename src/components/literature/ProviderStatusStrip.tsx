import { AlertCircle, CheckCircle2, PauseCircle, RefreshCw, ShieldAlert } from "@/components/icons";
import type { ProviderStatusItem } from "@/lib/api/contracts";

interface ProviderStatusStripProps {
  providers: ProviderStatusItem[];
  selectedSources: string[];
  onToggleSource: (providerId: string) => void;
  failedProviders?: Record<string, string>;
  isLoading?: boolean;
  onRefresh?: () => void;
}

function getStatusVisual(
  p: ProviderStatusItem,
  requestFailureMsg?: string,
): {
  label: string;
  dotClass: string;
  borderClass: string;
  Icon: typeof CheckCircle2;
} {
  if (!p.enabled || p.status === "disabled") {
    return {
      label: "Disabled",
      dotClass: "text-[#727272]",
      borderClass: "border-[#131313]/10 bg-[#F6F4EF] text-[#545454]",
      Icon: PauseCircle,
    };
  }
  if (requestFailureMsg) {
    return {
      label: "Request failed",
      dotClass: "text-[#B91C1C]",
      borderClass: "border-[#B91C1C]/35 bg-[#FEF2F2] text-[#991B1B]",
      Icon: AlertCircle,
    };
  }
  if (p.last_error_type === "authentication_failure") {
    return {
      label: "Auth / Config issue",
      dotClass: "text-[#B45309]",
      borderClass: "border-[#B45309]/35 bg-[#FFFBEB] text-[#92400E]",
      Icon: ShieldAlert,
    };
  }
  if (p.status === "circuit_open" || p.status === "unhealthy") {
    return {
      label: "Temporarily unavailable",
      dotClass: "text-[#B91C1C]",
      borderClass: "border-[#B91C1C]/30 bg-[#FEF2F2] text-[#991B1B]",
      Icon: AlertCircle,
    };
  }
  if (p.status === "degraded") {
    return {
      label: "Degraded",
      dotClass: "text-[#B45309]",
      borderClass: "border-[#B45309]/30 bg-[#FFFBEB] text-[#92400E]",
      Icon: AlertCircle,
    };
  }
  return {
    label: p.authenticated ? "Enabled · Authenticated" : "Enabled · Public",
    dotClass: "text-[#1B7F5C]",
    borderClass: "border-[#1B7F5C]/25 bg-white text-[#131313]",
    Icon: CheckCircle2,
  };
}

/**
 * Displays all 7 scholarly literature providers with live backend health,
 * explicit failure/disabled states, capability tags, and source filtering (no secrets).
 */
export function ProviderStatusStrip({
  providers,
  selectedSources,
  onToggleSource,
  failedProviders = {},
  isLoading = false,
  onRefresh,
}: ProviderStatusStripProps) {
  return (
    <section
      aria-label="Scientific literature provider registry"
      className="rounded-2xl border border-[#131313]/12 bg-white/95 p-4 shadow-xs sm:p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-mono text-[10px] font-semibold tracking-[0.14em] text-[#606060] uppercase">
            Federated Provider Registry (7 Sources)
          </p>
          <p className="mt-0.5 font-sans text-xs text-[#545454]">
            Click a source to scope unified search, or leave unselected to route automatically by
            query domain.
          </p>
        </div>
        {onRefresh ? (
          <button
            type="button"
            onClick={onRefresh}
            disabled={isLoading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#131313]/14 bg-[#FAF8F4] px-2.5 py-1.5 font-mono text-[11px] font-medium text-[#131313] transition-colors hover:border-[#606060]/40 hover:text-[#606060] disabled:opacity-50"
          >
            <RefreshCw className={`h-3 w-3 ${isLoading ? "animate-spin" : ""}`} aria-hidden="true" />
            <span>Refresh status</span>
          </button>
        ) : null}
      </div>

      <div className="mt-3 grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
        {providers.map((p) => {
          const isSelected = selectedSources.includes(p.provider_id);
          const failureMsg = failedProviders[p.provider_id];
          const vis = getStatusVisual(p, failureMsg);
          const Icon = vis.Icon;
          const canSearch = p.enabled && p.capabilities.includes("search");

          return (
            <button
              key={p.provider_id}
              type="button"
              aria-pressed={isSelected}
              disabled={!canSearch}
              onClick={() => onToggleSource(p.provider_id)}
              title={
                failureMsg
                  ? `${p.name}: ${failureMsg}`
                  : `${p.name} — ${p.attribution} (${p.capabilities.join(", ")})`
              }
              className={`group flex flex-col justify-between rounded-xl border p-3 text-left transition-all duration-200 ${
                isSelected
                  ? "border-[#606060] bg-[#606060]/[0.06] ring-1 ring-[#606060]/30"
                  : vis.borderClass
              } ${canSearch ? "cursor-pointer hover:-translate-y-0.5 hover:border-[#606060]/45" : "cursor-default opacity-85"}`}
            >
              <div className="flex items-start justify-between gap-1.5">
                <span className="font-sans text-xs font-semibold text-[#131313]">{p.name}</span>
                <Icon className={`h-3.5 w-3.5 shrink-0 ${vis.dotClass}`} aria-hidden="true" />
              </div>

              <div className="mt-2 space-y-1">
                <p className="font-mono text-[10px] font-medium text-[#545454]">{vis.label}</p>
                <p className="truncate font-mono text-[9px] text-[#626262]">
                  {canSearch ? "Searchable" : "Enrichment / Resolver"}
                  {p.last_latency_ms !== null && p.last_latency_ms !== undefined
                    ? ` · ${Math.round(p.last_latency_ms)}ms`
                    : ""}
                </p>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
