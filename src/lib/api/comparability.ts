import { apiRequest } from "./client";
import type {
  CompareEvidenceRequest,
  CompareEvidenceResponse,
  CreateWatchlistRequest,
  ParetoFrontierRequest,
  ParetoFrontierResponse,
  WatchlistDocument,
  WatchlistEvaluationResponse,
  WatchlistEventDocument,
} from "./contracts";

export const comparabilityApi = {
  compareRecords(payload: CompareEvidenceRequest): Promise<CompareEvidenceResponse> {
    return apiRequest<CompareEvidenceResponse>("/api/v1/compare", {
      method: "POST",
      body: payload,
    });
  },

  computeParetoFrontier(payload: ParetoFrontierRequest): Promise<ParetoFrontierResponse> {
    return apiRequest<ParetoFrontierResponse>("/api/v1/compare/pareto", {
      method: "POST",
      body: payload,
    });
  },
};

export const watchlistsApi = {
  list(signal?: AbortSignal): Promise<WatchlistDocument[]> {
    return apiRequest<WatchlistDocument[]>("/api/v1/watchlists", { signal });
  },

  create(payload: CreateWatchlistRequest): Promise<WatchlistDocument> {
    return apiRequest<WatchlistDocument>("/api/v1/watchlists", {
      method: "POST",
      body: payload,
    });
  },

  remove(watchlistId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/watchlists/${encodeURIComponent(watchlistId)}`, {
      method: "DELETE",
    });
  },

  evaluate(watchlistId: string): Promise<WatchlistEvaluationResponse> {
    return apiRequest<WatchlistEvaluationResponse>(
      `/api/v1/watchlists/${encodeURIComponent(watchlistId)}/evaluate`,
      { method: "POST" },
    );
  },

  listEvents(watchlistId: string, signal?: AbortSignal): Promise<WatchlistEventDocument[]> {
    return apiRequest<WatchlistEventDocument[]>(
      `/api/v1/watchlists/${encodeURIComponent(watchlistId)}/events`,
      { signal },
    );
  },

  acknowledgeEvent(eventId: string): Promise<void> {
    return apiRequest<void>(`/api/v1/watchlists/events/${encodeURIComponent(eventId)}/ack`, {
      method: "POST",
    });
  },
};
