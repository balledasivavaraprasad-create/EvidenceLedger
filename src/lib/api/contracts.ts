export type UserRole = "researcher" | "curator";

export interface UserPublic {
  id: string;
  email: string;
  username: string | null;
  first_name: string;
  last_name: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  email_verified: boolean;
  totp_enabled: boolean;
  needs_username_onboarding: boolean;
  google_linked: boolean;
  created_at: string;
}

export interface UsernameAvailabilityResponse {
  available: boolean;
  normalized: string;
  reason?: string | null;
}

export interface RegisterRequest {
  first_name: string;
  last_name: string;
  username: string;
  email: string;
  password: string;
}

export interface RegisterResponse {
  id: string;
  email: string;
  username: string;
  email_verified: boolean;
  next_step: string;
  message: string;
  email_delivery_status?: "sent" | "dev_fallback" | "smtp_error";
  email_delivery_note?: string | null;
  debug_verification_token?: string | null;
}

export interface AuthCapabilitiesResponse {
  google_oauth_enabled: boolean;
  smtp_configured: boolean;
  smtp_from_email: string;
}

export interface LoginResponse {
  token_type: string;
  expires_in_seconds: number;
  mfa_required: boolean;
  challenge_token?: string | null;
  user?: UserPublic | null;
}

export interface MfaSetupResponse {
  secret: string;
  otpauth_uri: string;
}

export interface MfaConfirmResponse {
  totp_enabled: boolean;
  backup_codes: string[];
}

export interface RecoverAccountResponse {
  message: string;
  debug_reset_token?: string | null;
}

export interface GoogleOAuthStartResponse {
  authorization_url: string;
}

export interface GoogleOAuthCallbackResponse {
  status: "authenticated" | "onboarding_required" | "mfa_required";
  onboarding_token?: string | null;
  suggested_username?: string | null;
  challenge_token?: string | null;
  user?: UserPublic | null;
}

export interface AuthorInfo {
  name: string;
  orcid?: string | null;
  affiliation?: string | null;
}

export interface PaperIdentifiers {
  doi?: string | null;
  arxiv_id?: string | null;
  pmid?: string | null;
  pmcid?: string | null;
  openalex_id?: string | null;
  semantic_scholar_id?: string | null;
}

export interface RetractionStatus {
  is_retracted: boolean;
  notice_source?: string | null;
  checked_at?: string | null;
}

export interface OpenAccessInfo {
  is_oa: boolean;
  oa_url?: string | null;
  license?: string | null;
}

export interface PaperDocument {
  _id: string;
  canonical_key: string;
  identifiers: PaperIdentifiers;
  title: string;
  abstract?: string | null;
  authors: AuthorInfo[];
  year?: number | null;
  publication_date?: string | null;
  venue?: string | null;
  publisher?: string | null;
  publication_type: "journal" | "conference" | "preprint" | "other";
  study_type?: string | null;
  mesh_terms?: string[];
  keywords?: string[];
  sources?: string[];
  canonical_url?: string | null;
  source_urls: string[];
  retraction: RetractionStatus;
  oa_status: OpenAccessInfo;
  full_text_status?:
    | "not_checked"
    | "available_xml"
    | "available_pdf"
    | "retrieved"
    | "abstract_only"
    | "restricted"
    | "unavailable";
  created_at: string;
  updated_at: string;
}

export type PrecisionOption = "BF16" | "FP8" | "INT4" | "FP16" | "INT8" | "unspecified";
export type BatchPolicyOption = "continuous" | "static" | "bs=1" | "unspecified";
export type ReviewStatus = "extracted" | "schema_checked" | "flagged" | "curator_reviewed";

export interface ExecutionConditionEnvelope {
  model_name: string;
  model_params_b?: number | null;
  draft_model?: string | null;
  precision: PrecisionOption;
  hardware_sku?: string | null;
  gpu_count?: number | null;
  interconnect?: string | null;
  isl?: number | null;
  osl?: number | null;
  batch_size?: number | null;
  batch_policy: BatchPolicyOption;
  kv_cache_precision?: string | null;
  warmup_iters?: number | null;
  serving_engine?: string | null;
  engine_version?: string | null;
}

export interface EvidenceRecordDocument {
  _id: string;
  paper_id: string;
  extraction_run_id: string;
  claim: {
    verbatim_quote: string;
    chunk_id: string;
    char_span: number[];
    claim_category: "latency" | "throughput" | "memory" | "quality_tradeoff" | "other";
  };
  measurement: {
    metric_name: string;
    numeric_value: number;
    unit: string;
    aggregation: "p50" | "p95" | "p99" | "mean" | "unspecified";
    speedup_multiplier?: number | null;
    baseline_description?: string | null;
  };
  conditions: ExecutionConditionEnvelope;
  source_evidence: {
    artifact_id: string;
    chunk_id: string;
    page_number: number;
    location_label: string;
    cell_id?: string | null;
    bbox?: number[] | null;
    raw_cell_text?: string | null;
  };
  review_history: {
    status: ReviewStatus;
    disclosed_fields: string[];
    missing_fields: string[];
    grounding_checks: {
      value_found_in_source: boolean;
      quote_found_in_source: boolean;
    };
    completeness_flags: string[];
    reviewer_notes?: string | null;
    extraction_run_id: string;
    updated_at: string;
  };
}

export interface DocumentChunkDocument {
  _id: string;
  paper_id: string;
  artifact_id: string;
  chunk_index: number;
  kind: "section_text" | "table" | "caption" | "footnote" | "abstract";
  section_path: string[];
  page_number: number;
  bbox?: number[] | null;
  table_data?: {
    table_label?: string | null;
    headers: string[];
    rows: string[][];
    cell_coords: Record<string, number[]>;
  } | null;
  text: string;
  char_offset_start: number;
  char_offset_end: number;
}

export interface EvidenceTraceabilityResponse {
  record: EvidenceRecordDocument;
  chunk?: DocumentChunkDocument | null;
}

export interface IngestPaperResponse {
  paper_id: string;
  run_id: string;
  artifact_id: string;
  status: "running" | "completed" | "failed";
  records_count: number;
  schema_checked_count: number;
  flagged_count: number;
  stage_timings_ms: Record<string, number>;
}

export interface PaginatedResponse<T> {
  total: number;
  limit: number;
  offset: number;
  items: T[];
}

export interface CompatibilityAssessment {
  baseline_record_id: string;
  candidate_record_id: string;
  compatible: boolean;
  mismatch_reasons: string[];
  undisclosed_warnings: string[];
  delta_value?: number | null;
  ratio_vs_baseline?: number | null;
}

export interface ParetoPointResult {
  label: string;
  x_record_id: string;
  y_record_id: string;
  x_value: number;
  y_value: number;
  conditions: ExecutionConditionEnvelope;
  compatible: boolean;
  on_frontier: boolean;
  mismatch_reasons: string[];
  undisclosed_warnings: string[];
}

export interface ParetoFrontierResponse {
  x_metric: string;
  y_metric: string;
  reference_conditions: ExecutionConditionEnvelope;
  compatible_points: ParetoPointResult[];
  excluded_points: ParetoPointResult[];
}

export type PicoSource = "user" | "ai_extracted" | "uncertain";

export interface PicoField {
  value: string;
  source: PicoSource;
}

export interface PicoBreakdown {
  population: PicoField;
  intervention: PicoField;
  comparison: PicoField;
  outcome: PicoField;
}

export interface ResearchProjectDocument {
  _id: string;
  owner_user_id: string;
  title: string;
  description: string;
  research_question: string;
  pico: PicoBreakdown;
  paper_ids: string[];
  evidence_record_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface ResearchRunStageEvent {
  seq: number;
  step_key:
    | "parsing_question"
    | "understanding_query"
    | "extracting_pico"
    | "searching_sources"
    | "searching_literature"
    | "ranking_papers"
    | "resolving_access"
    | "retrieving_documents"
    | "processing_papers"
    | "processing_documents"
    | "retrieving_evidence"
    | "comparing_studies"
    | "generating_synthesis"
    | "verifying_citations"
    | "preparing_synthesis";
  label: string;
  status: "waiting" | "running" | "completed" | "failed" | "cancelled";
  detail: string;
  timestamp: string;
}

export interface ResearchCitation {
  paper_id: string;
  paper_title: string;
  doi?: string | null;
  pmid?: string | null;
  pmcid?: string | null;
  source_url?: string | null;
  evidence_record_id?: string | null;
  chunk_id?: string | null;
  supporting_passage?: string;
  location_label: string;
  section?: string;
  page_number?: number | null;
  evidence_type?: "full_text" | "abstract";
  verified?: boolean;
  verification_status: ReviewStatus;
}

export type ExecutionProfile = "quick" | "deep";

export interface ResearchRunMetrics {
  papers_discovered: number;
  duplicates_removed: number;
  papers_shortlisted: number;
  access_resolved: number;
  fulltext_retrieved: number;
  abstract_only_count: number;
  restricted_count: number;
  chunks_indexed: number;
  passages_retrieved: number;
  claims_verified: number;
  claims_repaired?: number;
  claims_removed?: number;
  iterations_executed?: number;
  model_calls?: number;
  duration_ms: number;
  prompt_tokens: number;
  output_tokens: number;
  total_tokens?: number;
  estimated_cost_usd?: number;
  tokens_measured?: boolean;
}

export interface ResearchSynthesisSummary {
  research_summary?: string;
  key_findings?: string[];
  evidence_comparison?: string[];
  quantitative_results?: string[];
  methodology?: string[];
  supporting_findings: string[];
  contradictory_findings: string[];
  limitations: string[];
  research_gaps?: string[];
  citations: ResearchCitation[];
  insufficient_evidence: boolean;
  ai_synthesis_available?: boolean;
  missing_credentials?: string[];
  provider_failures?: string[];
  metrics?: ResearchRunMetrics;
  summary_note: string;
}

export type ResearchRunStatus =
  | "queued"
  | "waiting"
  | "understanding_query"
  | "searching_literature"
  | "ranking_papers"
  | "resolving_access"
  | "retrieving_documents"
  | "processing_documents"
  | "retrieving_evidence"
  | "generating_synthesis"
  | "verifying_citations"
  | "running"
  | "completed"
  | "insufficient_evidence"
  | "partially_completed"
  | "failed"
  | "cancelled";

export interface ResearchRunDocument {
  _id: string;
  owner_user_id: string;
  project_id?: string | null;
  question: string;
  domain?: "biomedical" | "ai_cs" | "interdisciplinary";
  execution_profile?: ExecutionProfile;
  search_queries?: string[];
  pico: PicoBreakdown;
  status: ResearchRunStatus;
  stages: ResearchRunStageEvent[];
  paper_ids: string[];
  evidence_record_ids: string[];
  current_iteration?: number;
  loop_termination_reason?: string;
  knowledge_gaps?: string[];
  synthesis?: ResearchSynthesisSummary | null;
  error_message?: string | null;
  created_at: string;
  updated_at: string;
  completed_at?: string | null;
}

/** List rows intentionally omit synthesis, stages and worker execution state. */
export type ResearchRunSummary = Pick<ResearchRunDocument,
  "_id" | "owner_user_id" | "project_id" | "question" | "domain" | "execution_profile" |
  "status" | "paper_ids" | "evidence_record_ids" | "created_at" | "updated_at" | "completed_at"
>;

export interface WatchlistDocument {
  _id: string;
  owner_user_id: string;
  name: string;
  paper_ids: string[];
  model_names: string[];
  keywords: string[];
  precision_filter?: PrecisionOption | null;
  alert_on_retraction: boolean;
  alert_on_new_evidence: boolean;
  last_evaluated_at?: string | null;
  created_at: string;
}

export interface WatchlistEventDocument {
  _id: string;
  watchlist_id: string;
  owner_user_id: string;
  event_type: "retraction_detected" | "new_evidence" | "new_paper_match";
  dedupe_key: string;
  paper_id?: string | null;
  evidence_record_id?: string | null;
  summary: string;
  acknowledged: boolean;
  created_at: string;
}

export interface WatchlistEvaluationResponse {
  watchlist_id: string;
  new_events_count: number;
  events: WatchlistEventDocument[];
}

export interface CompareEvidenceRequest {
  baseline_record_id: string;
  candidate_record_ids: string[];
  require_same_hardware: boolean;
  require_same_precision: boolean;
  max_seq_len_delta_ratio: number;
}

export interface CompareEvidenceResponse {
  baseline_record_id: string;
  assessments: CompatibilityAssessment[];
}

export interface ParetoFrontierRequest {
  record_ids: string[];
  x_metric?: string;
  y_metric?: string;
  reference_record_id?: string | null;
  require_same_hardware?: boolean;
  allow_mixed_precision?: boolean;
}

export interface PaperSearchParams {
  q?: string;
  year_from?: number;
  year_to?: number;
  include_retracted?: boolean;
  limit?: number;
  offset?: number;
}

export interface EvidenceSearchParams {
  q?: string;
  model_name?: string;
  precision?: PrecisionOption;
  hardware_sku?: string;
  metric_name?: string;
  claim_category?: "latency" | "throughput" | "memory" | "quality_tradeoff" | "other";
  status?: ReviewStatus;
  batch_policy?: BatchPolicyOption;
  limit?: number;
  offset?: number;
}

export interface CreateProjectRequest {
  title: string;
  description?: string;
  research_question?: string;
  pico?: PicoBreakdown;
  paper_ids?: string[];
}

export interface UpdateProjectRequest {
  title?: string;
  description?: string;
  research_question?: string;
  pico?: PicoBreakdown;
  paper_ids?: string[];
  evidence_record_ids?: string[];
}

export interface StartResearchRunRequest {
  project_id?: string | null;
  question: string;
  pico?: PicoBreakdown | null;
  execution_profile?: ExecutionProfile;
}

export interface CreateWatchlistRequest {
  name: string;
  paper_ids?: string[];
  model_names?: string[];
  keywords?: string[];
  precision_filter?: PrecisionOption | null;
  alert_on_retraction?: boolean;
  alert_on_new_evidence?: boolean;
}

export type TriStatePermission = "allowed" | "denied" | "unknown";

export type AccessStatus =
  | "open_access"
  | "repository_copy_available"
  | "licensed_access"
  | "abstract_only"
  | "restricted"
  | "unavailable"
  | "unknown";

export interface OALocationRecord {
  url: string;
  pdf_url?: string | null;
  xml_url?: string | null;
  host_type: "publisher" | "repository" | "unknown";
  version?: string | null;
  license?: string | null;
  source_provider: string;
}

export interface PaperAccessRightsDocument {
  _id: string;
  paper_id: string;
  access_status: AccessStatus;
  license_name?: string | null;
  license_url?: string | null;
  license_source?: string | null;
  oa_evidence: string[];
  oa_locations: OALocationRecord[];
  fulltext_url?: string | null;
  fulltext_format: "jats_xml" | "bioc_xml" | "pdf" | "html" | "none";
  article_version?: string | null;
  retrieval_method?: string | null;
  usage_terms?: string | null;
  tdm_permitted: TriStatePermission;
  storage_permitted: TriStatePermission;
  ai_processing_permitted: TriStatePermission;
  checked_at: string;
}

export interface PaperSourceDocument {
  _id: string;
  paper_id: string;
  provider: string;
  external_id: string;
  title: string;
  doi?: string | null;
  pmid?: string | null;
  pmcid?: string | null;
  openalex_id?: string | null;
  semantic_scholar_id?: string | null;
  citation_count?: number | null;
  reference_count?: number | null;
  is_oa_reported?: boolean | null;
  license_reported?: string | null;
  provider_url?: string | null;
  supplied_fields: Record<string, unknown>;
  retrieved_at: string;
}

export interface CitationStat {
  provider: string;
  citation_count?: number | null;
  reference_count?: number | null;
}

export interface ProviderFailureRecord {
  provider: string;
  error_type: string;
  message: string;
}

export interface ProviderStatusItem {
  provider_id: string;
  name: string;
  base_url: string;
  enabled: boolean;
  authenticated: boolean;
  auth_method: string;
  capabilities: string[];
  attribution: string;
  status: "healthy" | "degraded" | "unhealthy" | "disabled" | "circuit_open";
  consecutive_failures: number;
  last_latency_ms?: number | null;
  last_error_type?: string | null;
}

export interface LiteratureSearchRequest {
  query: string;
  pico?: Record<string, unknown> | null;
  year_from?: number | null;
  year_to?: number | null;
  study_type?: string | null;
  sources?: string[];
  open_access_only?: boolean;
  limit?: number;
  bypass_cache?: boolean;
}

export interface UnifiedRankedPaper {
  paper: PaperDocument;
  access_rights: PaperAccessRightsDocument;
  relevance_score: number;
  ranking_reasons: string[];
  citations_by_provider: CitationStat[];
}

export interface LiteratureSearchResponse {
  search_id: string;
  query: string;
  domain: "biomedical" | "interdisciplinary";
  cache_hit: boolean;
  partial_failure: boolean;
  providers_queried: string[];
  providers_succeeded: string[];
  provider_failures: ProviderFailureRecord[];
  total_results: number;
  items: UnifiedRankedPaper[];
}

export interface PaperAccessResponse {
  paper_id: string;
  doi?: string | null;
  pmcid?: string | null;
  access_rights: PaperAccessRightsDocument;
}

export interface PaperDetailBundle {
  paper: PaperDocument;
  sources: PaperSourceDocument[];
  access_rights?: PaperAccessRightsDocument | null;
  citations_by_provider: CitationStat[];
  fulltext_chunks_count: number;
}

export interface RetrieveFulltextRequest {
  run_rag_extraction?: boolean;
  preferred_provider?: string | null;
}

export interface LiteratureIngestionJobDocument {
  _id: string;
  idempotency_key: string;
  owner_user_id: string;
  paper_id: string;
  source_provider?: string | null;
  processing_stage: string;
  status: "queued" | "running" | "completed" | "partially_completed" | "failed" | "cancelled";
  retry_count: number;
  failure_classification?: string | null;
  error_message?: string | null;
  artifact_id?: string | null;
  extraction_run_id?: string | null;
  chunks_created: number;
  created_at: string;
  updated_at: string;
}

export interface RetrieveJobCreatedResponse {
  job: LiteratureIngestionJobDocument;
}

export interface LiteratureSearchHistoryItem {
  _id: string;
  query: string;
  domain: "biomedical" | "interdisciplinary";
  providers_succeeded: string[];
  provider_failures: ProviderFailureRecord[];
  result_count: number;
  created_at: string;
}
