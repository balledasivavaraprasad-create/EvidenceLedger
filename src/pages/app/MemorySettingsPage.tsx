import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Brain,
  Check,
  Edit3,
  Loader2,
  Plus,
  Search,
  ShieldCheck,
  Trash2,
  X,
} from "@/components/icons";
import { useState } from "react";
import { Link } from "react-router-dom";
import {
  memoriesApi,
  type MemoryCategory,
  type MemoryRecordPublic,
  type MemorySettingsUpdateRequest,
} from "@/lib/api/memories";

const CATEGORY_LABELS: Record<MemoryCategory, string> = {
  personal_preferences: "Preferences",
  research_history: "Research Continuity",
  saved_notes: "Saved Notes",
};

export function MemorySettingsPage() {
  const queryClient = useQueryClient();
  const [filterCategory, setFilterCategory] = useState<MemoryCategory | "all">("all");
  const [newCategory, setNewCategory] = useState<MemoryCategory>("personal_preferences");
  const [newContent, setNewContent] = useState("");
  const [newKey, setNewKey] = useState("");
  const [consentChecked, setConsentChecked] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingContent, setEditingContent] = useState("");
  const [searchQuery, setSearchQuery] = useState("");
  const [activeSearch, setActiveSearch] = useState("");
  const [confirmClearAll, setConfirmClearAll] = useState(false);
  const [bannerError, setBannerError] = useState<string | null>(null);

  const memoriesQuery = useQuery({
    queryKey: ["memories", filterCategory],
    queryFn: ({ signal }) =>
      memoriesApi.list(
        filterCategory === "all" ? undefined : { category: filterCategory },
        signal,
      ),
  });

  const searchResultQuery = useQuery({
    queryKey: ["memories-search", activeSearch],
    queryFn: ({ signal }) => memoriesApi.search(activeSearch, signal),
    enabled: activeSearch.trim().length > 0,
  });

  const invalidateMemories = async () => {
    await queryClient.invalidateQueries({ queryKey: ["memories"] });
    if (activeSearch) {
      await queryClient.invalidateQueries({ queryKey: ["memories-search", activeSearch] });
    }
  };

  const settingsMutation = useMutation({
    mutationFn: (payload: MemorySettingsUpdateRequest) => memoriesApi.updateSettings(payload),
    onSuccess: invalidateMemories,
    onError: (err: Error) => setBannerError(err.message),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      memoriesApi.create({
        category: newCategory,
        content: newContent.trim(),
        key: newKey.trim() || null,
        consent_source: "explicit_ui",
        confirm_consent: consentChecked,
      }),
    onSuccess: async () => {
      setNewContent("");
      setNewKey("");
      setConsentChecked(false);
      setBannerError(null);
      await invalidateMemories();
    },
    onError: (err: Error) => setBannerError(err.message),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, content }: { id: string; content: string }) =>
      memoriesApi.update(id, { content }),
    onSuccess: async () => {
      setEditingId(null);
      setEditingContent("");
      setBannerError(null);
      await invalidateMemories();
    },
    onError: (err: Error) => setBannerError(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => memoriesApi.remove(id),
    onSuccess: invalidateMemories,
    onError: (err: Error) => setBannerError(err.message),
  });

  const clearAllMutation = useMutation({
    mutationFn: () => memoriesApi.clearAll(),
    onSuccess: async () => {
      setConfirmClearAll(false);
      setActiveSearch("");
      setSearchQuery("");
      setBannerError(null);
      await invalidateMemories();
    },
    onError: (err: Error) => setBannerError(err.message),
  });

  const data = memoriesQuery.data;
  const settings = data?.settings;
  const displayedItems: MemoryRecordPublic[] = activeSearch
    ? (searchResultQuery.data?.items ?? [])
    : (data?.items ?? []);

  return (
    <div className="mx-auto max-w-5xl space-y-6 pb-12">
      <header className="flex flex-col gap-3 border-b border-[#E5E0D5] pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#4d4d4d]">
            Governed Personal Memory · Mem0 + MongoDB
          </p>
          <h1 className="mt-1 font-serif text-3xl font-medium tracking-tight text-[#161616]">
            Memory &amp; Research Continuity
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-[#525252]">
            Explicitly manage personal preferences, saved research notes, and cross-session
            continuity. Scientific evidence and verified citations are never stored in personal
            memory.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-[11px] ${
              data?.mem0_active
                ? "border-[#0F766E]/30 bg-[#0F766E]/10 text-[#0F766E]"
                : "border-[#D97706]/30 bg-[#D97706]/10 text-[#B45309]"
            }`}
          >
            <Brain className="h-3.5 w-3.5" aria-hidden="true" />
            {data?.mem0_active ? "Mem0 Semantic Index Active" : "MongoDB Fallback Mode"}
          </span>
        </div>
      </header>

      {bannerError && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-lg border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-900"
        >
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{bannerError}</span>
          </div>
          <button
            type="button"
            onClick={() => setBannerError(null)}
            className="rounded p-1 hover:bg-red-100"
            aria-label="Dismiss error"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Governance & Consent Controls */}
      <section className="rounded-xl border border-[#E5E0D5] bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="h-5 w-5 text-[#4d4d4d]" aria-hidden="true" />
            <div>
              <h2 className="text-sm font-semibold text-[#161616]">
                Consent &amp; Retention Governance
              </h2>
              <p className="text-xs text-[#636363]">
                Memories are written only on explicit action. PII and secrets are redacted before
                storage.
              </p>
            </div>
          </div>

          <label className="inline-flex cursor-pointer items-center gap-2.5 text-sm font-medium text-[#161616]">
            <input
              type="checkbox"
              checked={settings?.memory_enabled ?? true}
              disabled={settingsMutation.isPending || !settings}
              onChange={(e) =>
                settingsMutation.mutate({ memory_enabled: e.target.checked })
              }
              className="h-4 w-4 rounded border-[#d4d4d4] text-[#4d4d4d] focus:ring-[#4d4d4d]"
            />
            <span>Enable Personal Memory</span>
          </label>
        </div>

        {settings && (
          <div className="mt-4 grid gap-3 border-t border-[#F0ECE3] pt-4 sm:grid-cols-4">
            <label className="flex items-center gap-2 text-xs text-[#3f3f3f]">
              <input
                type="checkbox"
                checked={settings.allow_preference_memory}
                disabled={!settings.memory_enabled || settingsMutation.isPending}
                onChange={(e) =>
                  settingsMutation.mutate({ allow_preference_memory: e.target.checked })
                }
                className="h-3.5 w-3.5 rounded border-[#d4d4d4] text-[#4d4d4d]"
              />
              <span>Preferences</span>
            </label>
            <label className="flex items-center gap-2 text-xs text-[#3f3f3f]">
              <input
                type="checkbox"
                checked={settings.allow_research_continuity}
                disabled={!settings.memory_enabled || settingsMutation.isPending}
                onChange={(e) =>
                  settingsMutation.mutate({ allow_research_continuity: e.target.checked })
                }
                className="h-3.5 w-3.5 rounded border-[#d4d4d4] text-[#4d4d4d]"
              />
              <span>Research Continuity</span>
            </label>
            <label className="flex items-center gap-2 text-xs text-[#3f3f3f]">
              <input
                type="checkbox"
                checked={settings.allow_saved_notes}
                disabled={!settings.memory_enabled || settingsMutation.isPending}
                onChange={(e) =>
                  settingsMutation.mutate({ allow_saved_notes: e.target.checked })
                }
                className="h-3.5 w-3.5 rounded border-[#d4d4d4] text-[#4d4d4d]"
              />
              <span>Saved Notes</span>
            </label>
            <label className="flex items-center gap-2 text-xs text-[#3f3f3f]">
              <span>Retention:</span>
              <select
                value={settings.retention_days}
                disabled={settingsMutation.isPending}
                onChange={(e) =>
                  settingsMutation.mutate({ retention_days: Number(e.target.value) })
                }
                className="rounded border border-[#D8D2C5] bg-[#FAF8F4] px-2 py-1 font-mono text-xs text-[#161616]"
              >
                <option value={30}>30 days</option>
                <option value={90}>90 days</option>
                <option value={180}>180 days</option>
                <option value={365}>365 days</option>
              </select>
            </label>
          </div>
        )}
      </section>

      {/* Explicit Memory Creation */}
      <section className="rounded-xl border border-[#E5E0D5] bg-white p-5 shadow-xs">
        <h2 className="text-sm font-semibold text-[#161616]">Save Explicit Preference or Note</h2>
        <form
          className="mt-3 space-y-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (!newContent.trim() || !consentChecked) return;
            createMutation.mutate();
          }}
        >
          <div className="grid gap-3 sm:grid-cols-3">
            <select
              aria-label="Memory category"
              value={newCategory}
              onChange={(e) => setNewCategory(e.target.value as MemoryCategory)}
              className="rounded-lg border border-[#D8D2C5] bg-[#FAF8F4] px-3 py-2 text-sm text-[#161616]"
            >
              <option value="personal_preferences">Preference</option>
              <option value="saved_notes">Saved Note</option>
              <option value="research_history">Research Continuity Note</option>
            </select>
            <input
              type="text"
              value={newKey}
              onChange={(e) => setNewKey(e.target.value)}
              placeholder="Optional key (e.g., preferred_metric)"
              className="rounded-lg border border-[#D8D2C5] bg-[#FAF8F4] px-3 py-2 text-sm text-[#161616] sm:col-span-2"
            />
          </div>
          <textarea
            rows={2}
            value={newContent}
            onChange={(e) => setNewContent(e.target.value)}
            placeholder="e.g., Prefer TPOT p50 and TTFT p95 comparisons on H100 FP8..."
            className="w-full rounded-lg border border-[#D8D2C5] bg-[#FAF8F4] px-3 py-2 text-sm text-[#161616]"
          />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-[#525252]">
              <input
                type="checkbox"
                checked={consentChecked}
                onChange={(e) => setConsentChecked(e.target.checked)}
                className="h-4 w-4 rounded border-[#d4d4d4] text-[#4d4d4d]"
              />
              <span>I explicitly consent to storing this personal memory for my workspace.</span>
            </label>
            <button
              type="submit"
              disabled={
                createMutation.isPending ||
                !newContent.trim() ||
                !consentChecked ||
                settings?.memory_enabled === false
              }
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#4d4d4d] px-4 py-2 text-xs font-medium text-white transition hover:bg-[#414141] disabled:cursor-not-allowed disabled:opacity-50"
            >
              {createMutation.isPending ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Plus className="h-3.5 w-3.5" />
              )}
              <span>Save Memory</span>
            </button>
          </div>
        </form>
      </section>

      {/* Filter, Semantic Search & Ledger List */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5">
            {(["all", "personal_preferences", "research_history", "saved_notes"] as const).map(
              (cat) => (
                <button
                  key={cat}
                  type="button"
                  onClick={() => {
                    setFilterCategory(cat);
                    setActiveSearch("");
                  }}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    filterCategory === cat && !activeSearch
                      ? "bg-[#161616] text-white"
                      : "border border-[#D8D2C5] bg-white text-[#525252] hover:bg-[#FAF8F4]"
                  }`}
                >
                  {cat === "all" ? "All" : CATEGORY_LABELS[cat]}
                </button>
              ),
            )}
          </div>

          <div className="flex items-center gap-2">
            <form
              className="relative"
              onSubmit={(e) => {
                e.preventDefault();
                setActiveSearch(searchQuery.trim());
              }}
            >
              <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-[#727272]" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                  if (!e.target.value.trim()) setActiveSearch("");
                }}
                placeholder="Search memories..."
                className="rounded-lg border border-[#D8D2C5] bg-white py-1.5 pl-8 pr-3 text-xs text-[#161616]"
              />
            </form>

            {!confirmClearAll ? (
              <button
                type="button"
                disabled={(data?.total ?? 0) === 0}
                onClick={() => setConfirmClearAll(true)}
                className="inline-flex items-center gap-1 rounded-lg border border-red-200 bg-white px-3 py-1.5 text-xs font-medium text-red-700 hover:bg-red-50 disabled:opacity-40"
              >
                <Trash2 className="h-3.5 w-3.5" />
                <span>Clear All</span>
              </button>
            ) : (
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => clearAllMutation.mutate()}
                  disabled={clearAllMutation.isPending}
                  className="rounded-lg bg-red-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-red-700"
                >
                  Confirm Clear
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmClearAll(false)}
                  className="rounded-lg border border-[#D8D2C5] bg-white px-2.5 py-1.5 text-xs text-[#525252]"
                >
                  Cancel
                </button>
              </div>
            )}
          </div>
        </div>

        {memoriesQuery.isLoading ? (
          <div className="flex items-center gap-2 rounded-xl border border-[#E5E0D5] bg-white p-6 text-sm text-[#636363]">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Loading governed memories…</span>
          </div>
        ) : displayedItems.length === 0 ? (
          <div className="rounded-xl border border-dashed border-[#D8D2C5] bg-[#FAF8F4] p-8 text-center">
            <p className="text-sm font-medium text-[#161616]">No memories stored</p>
            <p className="mt-1 text-xs text-[#636363]">
              {activeSearch
                ? "No memories matched your search query."
                : "Personal memory is opt-in and empty until you explicitly save a preference or note."}
            </p>
          </div>
        ) : (
          <ul className="space-y-2.5">
            {displayedItems.map((item) => {
              const isEditing = editingId === item.memory_id;
              return (
                <li
                  key={item.memory_id}
                  className="rounded-xl border border-[#E5E0D5] bg-white p-4 shadow-xs"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded bg-[#f5f5f5] px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-[#4d4d4d]">
                          {CATEGORY_LABELS[item.category]}
                        </span>
                        {item.key && (
                          <span className="rounded bg-[#f4f4f4] px-2 py-0.5 font-mono text-[10px] text-[#3f3f3f]">
                            {item.key}
                          </span>
                        )}
                        {item.pii_redacted && (
                          <span className="rounded bg-amber-50 px-2 py-0.5 font-mono text-[10px] text-amber-800">
                            PII/Secret Redacted ({item.redaction_count})
                          </span>
                        )}
                        {item.source_run_id && (
                          <Link
                            to={`/app/research/${item.source_run_id}`}
                            className="font-mono text-[10px] text-[#0F766E] underline"
                          >
                            Run {item.source_run_id.slice(0, 8)}
                          </Link>
                        )}
                      </div>

                      {isEditing ? (
                        <div className="mt-2 flex items-center gap-2">
                          <input
                            type="text"
                            value={editingContent}
                            onChange={(e) => setEditingContent(e.target.value)}
                            className="w-full min-w-[260px] rounded border border-[#d4d4d4] px-2.5 py-1.5 text-sm text-[#161616]"
                          />
                          <button
                            type="button"
                            onClick={() =>
                              updateMutation.mutate({
                                id: item.memory_id,
                                content: editingContent.trim(),
                              })
                            }
                            className="rounded bg-[#0F766E] p-1.5 text-white"
                            aria-label="Save edit"
                          >
                            <Check className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditingId(null)}
                            className="rounded border border-[#D8D2C5] p-1.5 text-[#525252]"
                            aria-label="Cancel edit"
                          >
                            <X className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      ) : (
                        <p className="text-sm text-[#161616]">{item.content}</p>
                      )}
                    </div>

                    <div className="flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => {
                          setEditingId(item.memory_id);
                          setEditingContent(item.content);
                        }}
                        className="rounded p-1.5 text-[#727272] hover:bg-[#f4f4f4] hover:text-[#161616]"
                        aria-label={`Edit memory ${item.memory_id}`}
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => deleteMutation.mutate(item.memory_id)}
                        className="rounded p-1.5 text-[#727272] hover:bg-red-50 hover:text-red-700"
                        aria-label={`Delete memory ${item.memory_id}`}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </div>
  );
}
