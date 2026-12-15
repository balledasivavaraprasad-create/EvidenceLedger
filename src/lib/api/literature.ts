import { apiRequest } from "./client";
import type {
  LiteratureIngestionJobDocument,
  LiteratureSearchHistoryItem,
  LiteratureSearchRequest,
  LiteratureSearchResponse,
  PaperAccessResponse,
  PaperDetailBundle,
  ProviderStatusItem,
  RetrieveFulltextRequest,
  RetrieveJobCreatedResponse,
} from "./contracts";

export const literatureApi = {
  search(
    payload: LiteratureSearchRequest,
    signal?: AbortSignal,
  ): Promise<LiteratureSearchResponse> {
    return apiRequest<LiteratureSearchResponse>("/api/v1/literature/search", {
      method: "POST",
      body: payload,
      signal,
      timeoutMs: 45_000,
    });
  },

  resolve(
    params: { doi?: string; identifier?: string },
    signal?: AbortSignal,
  ): Promise<PaperDetailBundle> {
    const sp = new URLSearchParams();
    if (params.doi?.trim()) sp.set("doi", params.doi.trim());
    if (params.identifier?.trim()) sp.set("identifier", params.identifier.trim());
    return apiRequest<PaperDetailBundle>(`/api/v1/literature/resolve?${sp.toString()}`, {
      signal,
      timeoutMs: 30_000,
    });
  },

  getPaper(paperId: string, signal?: AbortSignal): Promise<PaperDetailBundle> {
    return apiRequest<PaperDetailBundle>(
      `/api/v1/literature/papers/${encodeURIComponent(paperId)}`,
      { signal },
    );
  },

  getPaperAccess(paperId: string, signal?: AbortSignal): Promise<PaperAccessResponse> {
    return apiRequest<PaperAccessResponse>(
      `/api/v1/literature/papers/${encodeURIComponent(paperId)}/access`,
      { signal },
    );
  },

  retrieveFulltext(
    paperId: string,
    payload: RetrieveFulltextRequest = {},
  ): Promise<RetrieveJobCreatedResponse> {
    return apiRequest<RetrieveJobCreatedResponse>(
      `/api/v1/literature/papers/${encodeURIComponent(paperId)}/retrieve`,
      {
        method: "POST",
        body: payload,
      },
    );
  },

  getJob(jobId: string, signal?: AbortSignal): Promise<LiteratureIngestionJobDocument> {
    return apiRequest<LiteratureIngestionJobDocument>(
      `/api/v1/literature/jobs/${encodeURIComponent(jobId)}`,
      { signal },
    );
  },

  listProviders(signal?: AbortSignal): Promise<ProviderStatusItem[]> {
    return apiRequest<ProviderStatusItem[]>("/api/v1/literature/providers", { signal });
  },

  listHistory(limit = 20, signal?: AbortSignal): Promise<LiteratureSearchHistoryItem[]> {
    return apiRequest<LiteratureSearchHistoryItem[]>(
      `/api/v1/literature/history?limit=${encodeURIComponent(String(limit))}`,
      { signal },
    );
  },
};
