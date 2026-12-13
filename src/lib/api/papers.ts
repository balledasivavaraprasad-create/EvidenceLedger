import { apiRequest } from "./client";
import type {
  EvidenceRecordDocument,
  EvidenceSearchParams,
  EvidenceTraceabilityResponse,
  IngestPaperResponse,
  PaginatedResponse,
  PaperDocument,
  PaperSearchParams,
  ReviewStatus,
} from "./contracts";

function buildQuery(params: Record<string, string | number | boolean | undefined>): string {
  const sp = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== "") {
      sp.set(key, String(val));
    }
  }
  const serialized = sp.toString();
  return serialized ? `?${serialized}` : "";
}

export const papersApi = {
  searchPapers(
    params: PaperSearchParams = {},
    signal?: AbortSignal,
  ): Promise<PaginatedResponse<PaperDocument>> {
    const query = buildQuery({
      q: params.q,
      year_from: params.year_from,
      year_to: params.year_to,
      include_retracted: params.include_retracted,
      limit: params.limit,
      offset: params.offset,
    });
    return apiRequest<PaginatedResponse<PaperDocument>>(`/api/v1/search/papers${query}`, { signal });
  },

  searchEvidence(
    params: EvidenceSearchParams = {},
    signal?: AbortSignal,
  ): Promise<PaginatedResponse<EvidenceRecordDocument>> {
    const query = buildQuery({
      q: params.q,
      model_name: params.model_name,
      precision: params.precision,
      hardware_sku: params.hardware_sku,
      metric_name: params.metric_name,
      claim_category: params.claim_category,
      status: params.status,
      batch_policy: params.batch_policy,
      limit: params.limit,
      offset: params.offset,
    });
    return apiRequest<PaginatedResponse<EvidenceRecordDocument>>(`/api/v1/search/evidence${query}`, {
      signal,
    });
  },

  resolvePaper(identifier: string, refresh = false): Promise<PaperDocument> {
    return apiRequest<PaperDocument>("/api/v1/papers/resolve", {
      method: "POST",
      body: { identifier, refresh },
    });
  },

  getPaper(paperId: string, signal?: AbortSignal): Promise<PaperDocument> {
    return apiRequest<PaperDocument>(`/api/v1/papers/${encodeURIComponent(paperId)}`, { signal });
  },

  ingestPaper(
    paperId: string,
    payload: { explicit_url?: string | null; user_notes?: string | null } = {},
  ): Promise<IngestPaperResponse> {
    return apiRequest<IngestPaperResponse>(`/api/v1/papers/${encodeURIComponent(paperId)}/ingest`, {
      method: "POST",
      body: payload,
      timeoutMs: 60000,
    });
  },

  getPaperEvidence(
    paperId: string,
    filters: {
      model_name?: string;
      precision?: string;
      hardware_sku?: string;
      status?: ReviewStatus;
    } = {},
    signal?: AbortSignal,
  ): Promise<EvidenceRecordDocument[]> {
    const query = buildQuery({
      model_name: filters.model_name,
      precision: filters.precision,
      hardware_sku: filters.hardware_sku,
      status: filters.status,
    });
    return apiRequest<EvidenceRecordDocument[]>(
      `/api/v1/papers/${encodeURIComponent(paperId)}/evidence${query}`,
      { signal },
    );
  },

  getEvidenceTraceability(
    recordId: string,
    signal?: AbortSignal,
  ): Promise<EvidenceTraceabilityResponse> {
    return apiRequest<EvidenceTraceabilityResponse>(
      `/api/v1/evidence/${encodeURIComponent(recordId)}`,
      { signal },
    );
  },

  submitCuratorReview(
    recordId: string,
    status: "schema_checked" | "flagged" | "curator_reviewed",
    reviewerNotes?: string,
  ): Promise<EvidenceRecordDocument> {
    return apiRequest<EvidenceRecordDocument>(
      `/api/v1/evidence/${encodeURIComponent(recordId)}/review`,
      {
        method: "POST",
        body: {
          status,
          reviewer_notes: reviewerNotes?.trim() || null,
        },
      },
    );
  },
};
