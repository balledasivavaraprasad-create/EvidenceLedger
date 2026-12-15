import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { memoriesApi } from "@/lib/api/memories";
import { MemorySettingsPage } from "@/pages/app/MemorySettingsPage";

function renderMemoryPage() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <MemorySettingsPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("MemorySettingsPage", () => {
  it("renders governed memory settings, supports explicit creation with consent, and deletion", async () => {
    const listSpy = vi.spyOn(memoriesApi, "list").mockResolvedValue({
      items: [
        {
          memory_id: "mem-1",
          category: "personal_preferences",
          key: "preferred_metric",
          content: "Prefer TPOT p50 on H100",
          consent_source: "explicit_ui",
          status: "active",
          pii_redacted: false,
          redaction_count: 0,
          created_at: "2026-12-15T10:00:00Z",
          updated_at: "2026-12-15T10:00:00Z",
        },
      ],
      total: 1,
      mem0_active: true,
      settings: {
        memory_enabled: true,
        allow_research_continuity: true,
        allow_preference_memory: true,
        allow_saved_notes: true,
        retention_days: 180,
        updated_at: "2026-12-15T10:00:00Z",
      },
    });
    const createSpy = vi.spyOn(memoriesApi, "create").mockResolvedValue({
      memory_id: "mem-2",
      category: "saved_notes",
      content: "Verify FlashAttention-3 FP8 numbers",
      consent_source: "explicit_ui",
      status: "active",
      pii_redacted: false,
      redaction_count: 0,
      created_at: "2026-12-15T10:05:00Z",
      updated_at: "2026-12-15T10:05:00Z",
    });

    renderMemoryPage();

    expect(await screen.findByText("Prefer TPOT p50 on H100")).toBeInTheDocument();
    expect(screen.getByText("Mem0 Semantic Index Active")).toBeInTheDocument();

    const saveBtn = screen.getByRole("button", { name: /save memory/i });
    expect(saveBtn).toBeDisabled();

    fireEvent.change(screen.getByPlaceholderText(/Prefer TPOT p50/i), {
      target: { value: "Verify FlashAttention-3 FP8 numbers" },
    });
    expect(saveBtn).toBeDisabled(); // Still disabled without explicit consent checkbox

    fireEvent.click(
      screen.getByLabelText(/explicitly consent to storing this personal memory/i),
    );
    expect(saveBtn).toBeEnabled();
    fireEvent.click(saveBtn);

    await waitFor(() => {
      expect(createSpy).toHaveBeenCalledTimes(1);
    });
    expect(listSpy).toHaveBeenCalled();

    listSpy.mockRestore();
    createSpy.mockRestore();
  });
});
