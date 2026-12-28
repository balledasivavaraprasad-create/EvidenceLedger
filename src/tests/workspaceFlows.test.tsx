import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import QRCode from "qrcode";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { LiveAnnouncerProvider } from "@/components/ui/LiveAnnouncer";
import { AppShellLayout } from "@/components/workspace/AppShellLayout";
import { PicoEditorCard, EMPTY_PICO } from "@/components/workspace/PicoEditorCard";
import type { EvidenceRecordDocument, ParetoFrontierResponse, ResearchRunDocument, UserPublic } from "@/lib/api/contracts";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { EvidenceOverviewPage } from "@/pages/app/EvidenceOverviewPage";
import { workspacesApi, type StreamRunHandlers } from "@/lib/api/workspaces";
import { ResearchSynthesisPage } from "@/pages/app/ResearchSynthesisPage";
import { SecuritySettingsPage } from "@/pages/app/SecuritySettingsPage";

const RESEARCHER: UserPublic = {
  id: "usr-77",
  email: "turing@lab.org",
  username: "alan_turing",
  first_name: "Alan",
  last_name: "Turing",
  full_name: "Alan Turing",
  role: "researcher",
  is_active: true,
  email_verified: true,
  totp_enabled: false,
  needs_username_onboarding: false,
  google_linked: false,
  created_at: "2026-01-01T00:00:00Z",
};

const SAMPLE_RECORD_A: EvidenceRecordDocument = {
  _id: "rec-a",
  paper_id: "pap-1",
  extraction_run_id: "ing-1",
  claim: {
    verbatim_quote: "Speculative decoding achieved 11.4 ms TPOT p50 at batch=32.",
    chunk_id: "chk-1",
    char_span: [0, 60],
    claim_category: "latency",
  },
  measurement: {
    metric_name: "TPOT_p50",
    numeric_value: 11.4,
    unit: "ms/token",
    aggregation: "p50",
    speedup_multiplier: 2.1,
    baseline_description: "BF16 autoregressive",
  },
  conditions: {
    model_name: "Llama-3-8B",
    precision: "FP8",
    hardware_sku: "H100-80GB",
    isl: 512,
    osl: 128,
    batch_policy: "continuous",
  },
  source_evidence: {
    artifact_id: "art-1",
    chunk_id: "chk-1",
    page_number: 6,
    location_label: "Table 2",
    cell_id: "r0c1",
    raw_cell_text: "11.4",
  },
  review_history: {
    status: "schema_checked",
    disclosed_fields: ["model_name", "precision", "hardware_sku"],
    missing_fields: [],
    grounding_checks: { value_found_in_source: true, quote_found_in_source: true },
    completeness_flags: [],
    extraction_run_id: "ing-1",
    updated_at: "2026-01-02T00:00:00Z",
  },
};

const SAMPLE_RECORD_B: EvidenceRecordDocument = {
  ...SAMPLE_RECORD_A,
  _id: "rec-b",
  measurement: {
    ...SAMPLE_RECORD_A.measurement,
    metric_name: "throughput_per_gpu",
    numeric_value: 1840,
    unit: "tok/s",
  },
  conditions: {
    ...SAMPLE_RECORD_A.conditions,
    hardware_sku: "A100-80GB",
  },
};

const SAMPLE_PARETO: ParetoFrontierResponse = {
  x_metric: "TPOT_p50",
  y_metric: "throughput_per_gpu",
  reference_conditions: SAMPLE_RECORD_A.conditions,
  compatible_points: [
    {
      label: "SpecDecode FP8 H100",
      x_record_id: "rec-a",
      y_record_id: "rec-a",
      x_value: 11.4,
      y_value: 2450,
      conditions: SAMPLE_RECORD_A.conditions,
      compatible: true,
      on_frontier: true,
      mismatch_reasons: [],
      undisclosed_warnings: [],
    },
  ],
  excluded_points: [
    {
      label: "Draft Model A100",
      x_record_id: "rec-b",
      y_record_id: "rec-b",
      x_value: 18.2,
      y_value: 1840,
      conditions: SAMPLE_RECORD_B.conditions,
      compatible: false,
      on_frontier: false,
      mismatch_reasons: ["Hardware SKU differs: A100-80GB vs H100-80GB"],
      undisclosed_warnings: [],
    },
  ],
};

function makeJsonResponse(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function renderWorkspace(initialEntry: string) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[initialEntry]}>
        <LiveAnnouncerProvider>
          <AuthProvider initialUser={RESEARCHER}>
            <Routes>
              <Route
                path="/app"
                element={
                  <ProtectedRoute>
                    <AppShellLayout />
                  </ProtectedRoute>
                }
              >
                <Route path="evidence" element={<EvidenceOverviewPage />} />
                <Route path="research/:researchId" element={<ResearchSynthesisPage />} />
                <Route path="settings/security" element={<SecuritySettingsPage />} />
              </Route>
            </Routes>
          </AuthProvider>
        </LiveAnnouncerProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Research workspace flows", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("analyzes PICO structure and switches provenance to user when manually edited", async () => {
    const user = userEvent.setup({ delay: null });
    const onChangeSpy = vi.fn();

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      makeJsonResponse({
        population: { value: "Llama-3-8B", source: "ai_extracted" },
        intervention: { value: "Speculative decoding", source: "ai_extracted" },
        comparison: { value: "", source: "uncertain" },
        outcome: { value: "TPOT p50", source: "ai_extracted" },
      }),
    );

    render(
      <PicoEditorCard
        question="How does speculative decoding impact Llama-3-8B TPOT?"
        pico={EMPTY_PICO}
        onChange={onChangeSpy}
      />,
    );

    await user.click(screen.getByRole("button", { name: /Analyze Structure/i }));
    await waitFor(() => expect(onChangeSpy).toHaveBeenCalledTimes(1));
    expect(onChangeSpy.mock.calls[0][0].population.source).toBe("ai_extracted");

    const comparisonInput = screen.getByLabelText(/Baseline Condition/i);
    await user.type(comparisonInput, "B");
    expect(onChangeSpy).toHaveBeenLastCalledWith(
      expect.objectContaining({
        comparison: expect.objectContaining({ value: "B", source: "user" }),
      }),
    );
  });

  it("computes condition-gated Pareto frontier and explains incompatible exclusions", async () => {
    const user = userEvent.setup({ delay: null });
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/watchlists")) return makeJsonResponse([]);
      if (url.includes("/api/v1/search/evidence")) {
        return makeJsonResponse({
          total: 2,
          limit: 50,
          offset: 0,
          items: [SAMPLE_RECORD_A, SAMPLE_RECORD_B],
        });
      }
      if (url.endsWith("/api/v1/compare/pareto")) {
        return makeJsonResponse(SAMPLE_PARETO);
      }
      return makeJsonResponse({ detail: "Not found" }, 404);
    });

    renderWorkspace("/app/evidence");

    const compareBtn = await screen.findByRole("button", { name: /Compute Condition Frontier/i });
    await waitFor(() => expect(compareBtn).toBeEnabled());
    await user.click(compareBtn);

    await waitFor(() =>
      expect(screen.getByText(/Condition-Checked Frontier/i)).toBeInTheDocument(),
    );

    await user.click(screen.getByRole("button", { name: "Draft Model A100" }));
    expect(
      screen.getByText(/Hardware SKU differs: A100-80GB vs H100-80GB/i),
    ).toBeInTheDocument();
  });

  it("renders synthesis findings and opens 5-stage source traceability drawer", async () => {
    const user = userEvent.setup({ delay: null });
    const runDoc: ResearchRunDocument = {
      _id: "run-55",
      owner_user_id: "usr-77",
      project_id: null,
      question: "Speculative decoding on Llama-3",
      pico: EMPTY_PICO,
      status: "completed",
      stages: [
        {
          seq: 1,
          step_key: "preparing_synthesis",
          label: "Preparing synthesis",
          status: "completed",
          detail: "Completed synthesis across 1 grounded record.",
          timestamp: "2026-01-01T00:00:00Z",
        },
      ],
      paper_ids: ["pap-1"],
      evidence_record_ids: ["rec-a"],
      synthesis: {
        supporting_findings: ["TPOT p50 reached 11.4 ms/token under FP8 on H100-80GB."],
        contradictory_findings: [],
        limitations: ["Single-workload batch policy disclosed."],
        citations: [
          {
            paper_id: "pap-1",
            paper_title: "Speculative Decoding at Scale",
            evidence_record_id: "rec-a",
            location_label: "Table 2 (p. 6)",
            verification_status: "schema_checked",
          },
        ],
        insufficient_evidence: false,
        summary_note: "Grounded across persisted registry.",
      },
      created_at: "2026-01-01T00:00:00Z",
      updated_at: "2026-01-01T00:00:00Z",
    };

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/watchlists")) return makeJsonResponse([]);
      if (url.endsWith("/api/v1/research/runs/run-55/view")) return makeJsonResponse(runDoc);
      if (url.endsWith("/api/v1/evidence/rec-a")) {
        return makeJsonResponse({
          record: SAMPLE_RECORD_A,
          chunk: {
            _id: "chk-1",
            paper_id: "pap-1",
            artifact_id: "art-1",
            chunk_index: 0,
            kind: "table",
            section_path: ["Results"],
            page_number: 6,
            table_data: {
              table_label: "Table 2",
              headers: ["Method", "TPOT p50"],
              rows: [["Speculative", "11.4"]],
              cell_coords: { r0c1: [0, 0, 10, 10] },
            },
            text: "Table 2 speculative 11.4",
            char_offset_start: 0,
            char_offset_end: 25,
          },
        });
      }
      return makeJsonResponse({ detail: "Not found" }, 404);
    });

    renderWorkspace("/app/research/run-55");

    const traceBtn = await screen.findByRole("button", { name: /Trace Source/i });
    await user.click(traceBtn);

    await waitFor(() =>
      expect(screen.getByText(/^Evidence source$/i)).toBeInTheDocument(),
    );
    expect(screen.getByText(/Numeric value grounded/i)).toBeInTheDocument();
  });

  it("enrolls TOTP 2FA with local QR generation and displays one-time backup codes", async () => {
    const user = userEvent.setup({ delay: null });
    vi.spyOn(QRCode, "toDataURL").mockImplementation(
      async () => "data:image/png;base64,MOCK_QR_DATA",
    );
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/watchlists")) return makeJsonResponse([]);
      if (url.endsWith("/api/v1/auth/mfa/setup")) {
        return makeJsonResponse({
          secret: "JBSWY3DPEHPK3PXP",
          otpauth_uri: "otpauth://totp/EvidenceLedger:alan_turing?secret=JBSWY3DPEHPK3PXP",
        });
      }
      if (url.endsWith("/api/v1/auth/mfa/confirm")) {
        return makeJsonResponse({
          totp_enabled: true,
          backup_codes: ["ABCD-1234", "EFGH-5678"],
        });
      }
      if (url.endsWith("/api/v1/auth/me")) {
        return makeJsonResponse({ ...RESEARCHER, totp_enabled: true });
      }
      return makeJsonResponse({ detail: "Not found" }, 404);
    });

    renderWorkspace("/app/settings/security");

    await user.click(screen.getByRole("button", { name: /Enroll Authenticator App/i }));
    await waitFor(() =>
      expect(
        screen.getByAltText(/Scan this QR code with your authenticator app/i),
      ).toBeInTheDocument(),
    );

    const otpInput = screen.getByLabelText(/Verify 6-digit code from authenticator app/i);
    await user.type(otpInput, "654321");
    await user.click(screen.getByRole("button", { name: /Verify & Activate 2FA/i }));

    await waitFor(() => expect(screen.getByText("ABCD-1234")).toBeInTheDocument());
    expect(screen.getByText("EFGH-5678")).toBeInTheDocument();
  });
});


it("keeps one live research stream across refreshed snapshots and releases it on completion", async () => {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const run = {
    _id: "live-run", owner_user_id: "usr-77", project_id: null,
    question: "Test stream lifecycle", pico: EMPTY_PICO, status: "running",
    stages: [], paper_ids: [], evidence_record_ids: [], synthesis: null,
    created_at: "2026-01-01T00:00:00Z", updated_at: "2026-01-01T00:00:00Z",
  } as unknown as ResearchRunDocument;
  client.setQueryData(["research-run", run._id], run);
  vi.spyOn(workspacesApi, "getRun").mockResolvedValue(run);
  const close = vi.fn();
  let handlers: StreamRunHandlers | undefined;
  const subscribe = vi.spyOn(workspacesApi, "subscribeRunStream").mockImplementation((_id, callbacks) => {
    handlers = callbacks;
    callbacks.onOpen?.();
    return close;
  });
  render(<QueryClientProvider client={client}><MemoryRouter initialEntries={["/app/research/live-run"]}><AuthProvider initialUser={RESEARCHER}><Routes><Route path="/app/research/:researchId" element={<ResearchSynthesisPage />} /></Routes></AuthProvider></MemoryRouter></QueryClientProvider>);
  await waitFor(() => expect(subscribe).toHaveBeenCalledTimes(1));
  const stage = { seq: 2, step_key: "ranking_papers", label: "Live source retrieval", status: "running", detail: "", timestamp: "2026-01-01T00:00:01Z" } as const;
  await act(async () => { handlers?.onStage(stage); });
  await act(async () => { client.setQueryData(["research-run", run._id], { ...run, updated_at: "2026-01-01T00:00:02Z" }); });
  await waitFor(() => expect(screen.getByText("Live source retrieval")).toBeVisible());
  expect(subscribe).toHaveBeenCalledTimes(1);
  expect(close).not.toHaveBeenCalled();
  await act(async () => { client.setQueryData(["research-run", run._id], { ...run, status: "completed", stages: [stage] }); });
  await waitFor(() => expect(close).toHaveBeenCalledTimes(1));
  client.clear();
});
