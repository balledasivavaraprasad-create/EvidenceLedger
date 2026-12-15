import { apiRequest } from "./client";

export type MemoryCategory = "personal_preferences" | "research_history" | "saved_notes";
export type MemoryConsentSource = "explicit_ui" | "explicit_api" | "explicit_prompt_command";
export type MemoryStatus = "active" | "superseded" | "deleted";

export interface MemoryRecordPublic {
  memory_id: string;
  category: MemoryCategory;
  key?: string | null;
  content: string;
  source_run_id?: string | null;
  project_id?: string | null;
  consent_source: MemoryConsentSource;
  status: MemoryStatus;
  superseded_by?: string | null;
  pii_redacted: boolean;
  redaction_count: number;
  created_at: string;
  updated_at: string;
  expires_at?: string | null;
}

export interface MemorySettingsPublic {
  memory_enabled: boolean;
  allow_research_continuity: boolean;
  allow_preference_memory: boolean;
  allow_saved_notes: boolean;
  retention_days: number;
  updated_at: string;
}

export interface MemoryListResponse {
  items: MemoryRecordPublic[];
  total: number;
  settings: MemorySettingsPublic;
  mem0_active: boolean;
}

export interface MemoryCreateRequest {
  category: MemoryCategory;
  content: string;
  key?: string | null;
  source_run_id?: string | null;
  project_id?: string | null;
  consent_source?: MemoryConsentSource;
  confirm_consent: boolean;
}

export interface MemoryUpdateRequest {
  content: string;
  key?: string | null;
}

export interface MemorySettingsUpdateRequest {
  memory_enabled?: boolean;
  allow_research_continuity?: boolean;
  allow_preference_memory?: boolean;
  allow_saved_notes?: boolean;
  retention_days?: number;
}

export interface MemorySearchResponse {
  query: string;
  items: MemoryRecordPublic[];
  provider: string;
  latency_ms: number;
}

export const memoriesApi = {
  list(
    params?: { category?: MemoryCategory; includeSuperseded?: boolean; limit?: number },
    signal?: AbortSignal,
  ): Promise<MemoryListResponse> {
    const qs = new URLSearchParams();
    if (params?.category) qs.set("category", params.category);
    if (params?.includeSuperseded) qs.set("include_superseded", "true");
    if (params?.limit) qs.set("limit", String(params.limit));
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return apiRequest<MemoryListResponse>(`/api/v1/memories${suffix}`, { signal });
  },

  create(payload: MemoryCreateRequest): Promise<MemoryRecordPublic> {
    return apiRequest<MemoryRecordPublic>("/api/v1/memories", {
      method: "POST",
      body: payload,
    });
  },

  update(memoryId: string, payload: MemoryUpdateRequest): Promise<MemoryRecordPublic> {
    return apiRequest<MemoryRecordPublic>(`/api/v1/memories/${encodeURIComponent(memoryId)}`, {
      method: "PATCH",
      body: payload,
    });
  },

  remove(memoryId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/memories/${encodeURIComponent(memoryId)}`, {
      method: "DELETE",
    });
  },

  clearAll(): Promise<{ deleted_count: number }> {
    return apiRequest<{ deleted_count: number }>("/api/v1/memories", {
      method: "DELETE",
    });
  },

  updateSettings(payload: MemorySettingsUpdateRequest): Promise<MemorySettingsPublic> {
    return apiRequest<MemorySettingsPublic>("/api/v1/memories/settings", {
      method: "PATCH",
      body: payload,
    });
  },

  search(query: string, signal?: AbortSignal): Promise<MemorySearchResponse> {
    const qs = new URLSearchParams({ q: query });
    return apiRequest<MemorySearchResponse>(`/api/v1/memories/search?${qs.toString()}`, {
      signal,
    });
  },
};
