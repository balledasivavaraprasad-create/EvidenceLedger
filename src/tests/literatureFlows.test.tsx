import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AccessRightsPanel } from "@/components/literature/AccessRightsPanel";
import type {
  PaperAccessResponse,
  PaperDetailBundle,
  ProviderStatusItem,
} from "@/lib/api/contracts";
import { literatureApi } from "@/lib/api/literature";
import { papersApi } from "@/lib/api/papers";
import { workspacesApi } from "@/lib/api/workspaces";
import { PaperDetailPage } from "@/pages/app/PaperDetailPage";
import { ResearchHistoryPage } from "@/pages/app/ResearchHistoryPage";
import { SearchDiscoveryPage } from "@/pages/app/SearchDiscoveryPage";

vi.mock("@/lib/auth/AuthContext", () => ({
  useAuth: () => ({
    user: { id: "u1", role: "curator", username: "ada", email: "ada@example.org" },
    isAuthenticated: true,
    isLoading: false,
  }),
}));

function renderWithQuery(ui: React.ReactNode, initialEntry = "/") {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[initialEntry]}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

const SEVEN_PROVIDERS: ProviderStatusItem[] = [
  {
    provider_id: "openalex",
    name: "OpenAlex",
    base_url: "https://api.openalex.org",
    enabled: true,
    authenticated: true,
    auth_method: "api_key",
    capabilities: ["search", "doi_lookup"],
    attribution: "OpenAlex",
    status: "healthy",
    consecutive_failures: 0,
  },
  {
    provider_id: "crossref",
    name: "Crossref",
    base_url: "https://api.crossref.org/works",
    enabled: true,
    authenticated: true,
    auth_method: "mailto",
    capabilities: ["search", "doi_lookup"],
    attribution: "Crossref",
    status: "healthy",
    consecutive_failures: 0,
  },
  {
    provider_id: "pubmed",
    name: "PubMed / NCBI E-utilities",
    base_url: "https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
    enabled: true,
    authenticated: false,
    auth_method: "optional",
    capabilities: ["search"],
    attribution: "NCBI",
    status: "circuit_open",
    consecutive_failures: 5,
    last_error_type: "provider_outage",
  },
  {
    provider_id: "europe_pmc",
    name: "Europe PMC",
    base_url: "https://www.ebi.ac.uk/europepmc/webservices/rest",
    enabled: true,
    authenticated: false,
    auth_method: "public",
    capabilities: ["search", "fulltext_xml"],
    attribution: "Europe PMC",
    status: "healthy",
    consecutive_failures: 0,
  },
  {
    provider_id: "pmc",
    name: "PubMed Central (PMC)",
    base_url: "https://pmc.ncbi.nlm.nih.gov",
    enabled: false,
    authenticated: false,
    auth_method: "public",
    capabilities: ["fulltext_xml"],
    attribution: "PMC",
    status: "disabled",
    consecutive_failures: 0,
  },
  {
    provider_id: "unpaywall",
    name: "Unpaywall",
    base_url: "https://api.unpaywall.org/v2",
    enabled: true,
    authenticated: true,
    auth_method: "email",
    capabilities: ["oa_lookup"],
    attribution: "Unpaywall",
    status: "healthy",
    consecutive_failures: 0,
  },
  {
    provider_id: "semantic_scholar",
    name: "Semantic Scholar",
    base_url: "https://api.semanticscholar.org/graph/v1",
    enabled: true,
    authenticated: false,
    auth_method: "optional",
    capabilities: ["search"],
    attribution: "S2",
    status: "healthy",
    consecutive_failures: 0,
  },
];

describe("Unified Literature Frontend Integration", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders all 7 providers, executes unified search, and displays partial failure transparency", async () => {
    vi.spyOn(literatureApi, "listProviders").mockResolvedValue(SEVEN_PROVIDERS);
    vi.spyOn(literatureApi, "listHistory").mockResolvedValue([]);
    vi.spyOn(literatureApi, "search").mockResolvedValue({
      search_id: "srch_1",
      query: "physical activity blood pressure",
      domain: "biomedical",
      cache_hit: false,
      partial_failure: true,
      providers_queried: ["pubmed", "europe_pmc", "openalex"],
      providers_succeeded: ["europe_pmc", "openalex"],
      provider_failures: [
        { provider: "pubmed", error_type: "provider_outage", message: "Upstream 503" },
      ],
      total_results: 1,
      items: [
        {
          paper: {
            _id: "p_1",
            canonical_key: "doi:10.1001/jama.2024.0002",
            identifiers: {
              doi: "10.1001/jama.2024.0002",
              pmid: "39000002",
              pmcid: "PMC2220002",
            },
            title: "Aerobic Activity Effects on Hypertension",
            abstract: "Randomized study abstract.",
            authors: [{ name: "Ada Lovelace" }],
            year: 2024,
            venue: "JAMA",
            publication_type: "journal",
            sources: ["europe_pmc", "openalex"],
            source_urls: [],
            retraction: { is_retracted: false },
            oa_status: { is_oa: true, license: "cc-by" },
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
          access_rights: {
            _id: "ar_1",
            paper_id: "p_1",
            access_status: "open_access",
            license_name: "cc-by",
            oa_evidence: ["europe_pmc:isOpenAccess=Y"],
            oa_locations: [],
            fulltext_format: "jats_xml",
            tdm_permitted: "allowed",
            storage_permitted: "allowed",
            ai_processing_permitted: "allowed",
            checked_at: new Date().toISOString(),
          },
          relevance_score: 22.5,
          ranking_reasons: ["oa_available"],
          citations_by_provider: [
            { provider: "openalex", citation_count: 19 },
            { provider: "europe_pmc", citation_count: 17 },
          ],
        },
      ],
    });

    renderWithQuery(<SearchDiscoveryPage />, "/app/search");

    await waitFor(() => {
      expect(screen.getByText("OpenAlex")).toBeInTheDocument();
      expect(screen.getByText("PubMed Central (PMC)")).toBeInTheDocument();
      expect(screen.getByText("Disabled")).toBeInTheDocument();
      expect(screen.getByText("Temporarily unavailable")).toBeInTheDocument();
    });

    const input = screen.getByLabelText(/Ask a research question or search papers/i);
    fireEvent.change(input, { target: { value: "physical activity blood pressure" } });
    fireEvent.click(screen.getByRole("button", { name: /Search Providers/i }));

    await waitFor(() => {
      expect(screen.getByText("Aerobic Activity Effects on Hypertension")).toBeInTheDocument();
      expect(screen.getByText(/Partial provider results returned/i)).toBeInTheDocument();
      expect(screen.getByText(/openalex: 19 citations/i)).toBeInTheDocument();
      expect(screen.getByText(/europe_pmc: 17 citations/i)).toBeInTheDocument();
    });
  });

  it("blocks full-text retrieval when permissions are unknown and polls job when permitted", async () => {
    const unknownRights: PaperAccessResponse = {
      paper_id: "p_unknown",
      access_rights: {
        _id: "ar_u",
        paper_id: "p_unknown",
        access_status: "unknown",
        oa_evidence: [],
        oa_locations: [],
        fulltext_format: "none",
        tdm_permitted: "unknown",
        storage_permitted: "unknown",
        ai_processing_permitted: "unknown",
        checked_at: new Date().toISOString(),
      },
    };
    vi.spyOn(literatureApi, "getPaperAccess").mockResolvedValue(unknownRights);

    const { unmount } = renderWithQuery(
      <AccessRightsPanel paperId="p_unknown" initialRights={unknownRights.access_rights} />,
    );
    const blockedBtn = screen.getByRole("button", { name: /Retrieval Blocked by Rights/i });
    expect(blockedBtn).toBeDisabled();
    unmount();

    const bundle: PaperDetailBundle = {
      paper: {
        _id: "p_oa",
        canonical_key: "doi:10.1001/oa",
        identifiers: { doi: "10.1001/oa", pmcid: "PMC999" },
        title: "Open Access Paper",
        authors: [{ name: "Grace Hopper" }],
        year: 2024,
        publication_type: "journal",
        source_urls: [],
        retraction: { is_retracted: false },
        oa_status: { is_oa: true, license: "cc-by" },
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
      sources: [],
      access_rights: {
        _id: "ar_oa",
        paper_id: "p_oa",
        access_status: "open_access",
        license_name: "cc-by",
        oa_evidence: ["europe_pmc:isOpenAccess=Y"],
        oa_locations: [],
        fulltext_format: "jats_xml",
        retrieval_method: "europe_pmc",
        tdm_permitted: "allowed",
        storage_permitted: "allowed",
        ai_processing_permitted: "allowed",
        checked_at: new Date().toISOString(),
      },
      citations_by_provider: [],
      fulltext_chunks_count: 0,
    };
    vi.spyOn(literatureApi, "getPaper").mockResolvedValue(bundle);
    vi.spyOn(literatureApi, "getPaperAccess").mockResolvedValue({
      paper_id: "p_oa",
      access_rights: bundle.access_rights!,
    });
    vi.spyOn(papersApi, "getPaperEvidence").mockResolvedValue([]);
    vi.spyOn(literatureApi, "retrieveFulltext").mockResolvedValue({
      job: {
        _id: "job_12345678",
        idempotency_key: "u1:p_oa:0",
        owner_user_id: "u1",
        paper_id: "p_oa",
        processing_stage: "queued",
        status: "queued",
        retry_count: 0,
        chunks_created: 0,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    });
    vi.spyOn(literatureApi, "getJob").mockResolvedValue({
      _id: "job_12345678",
      idempotency_key: "u1:p_oa:0",
      owner_user_id: "u1",
      paper_id: "p_oa",
      processing_stage: "completed",
      status: "completed",
      retry_count: 0,
      chunks_created: 7,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });

    renderWithQuery(
      <Routes>
        <Route path="/app/papers/:paperId" element={<PaperDetailPage />} />
      </Routes>,
      "/app/papers/p_oa",
    );

    const retrieveBtn = await screen.findByRole("button", {
      name: /Retrieve Permitted Full Text/i,
    });
    expect(retrieveBtn).toBeEnabled();
    fireEvent.click(retrieveBtn);

    await waitFor(() => {
      expect(screen.getByText(/7 chunks persisted/i)).toBeInTheDocument();
      expect(screen.getByText(/COMPLETED/i)).toBeInTheDocument();
    });
  });

  it("displays literature search history with Reopen Search links", async () => {
    vi.spyOn(literatureApi, "listHistory").mockResolvedValue([
      {
        _id: "hist_1",
        query: "kv cache fp8 quantization",
        domain: "interdisciplinary",
        providers_succeeded: ["openalex", "semantic_scholar"],
        provider_failures: [],
        result_count: 8,
        created_at: new Date().toISOString(),
      },
    ]);
    vi.spyOn(workspacesApi, "listRuns").mockResolvedValue([]);

    renderWithQuery(<ResearchHistoryPage />, "/app/history");

    await waitFor(() => {
      expect(screen.getByText("kv cache fp8 quantization")).toBeInTheDocument();
      const link = screen.getByRole("link", { name: /Reopen Search/i });
      expect(link).toHaveAttribute("href", "/app/search?q=kv%20cache%20fp8%20quantization");
    });
  });
});
