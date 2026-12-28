import { workspacesApi } from "@/lib/api/workspaces";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiRequest, ApiClientError } from "@/lib/api/client";
import type { UserPublic } from "@/lib/api/contracts";
import { AuthProvider, useAuth } from "@/lib/auth/AuthContext";

const SAMPLE_USER: UserPublic = {
  id: "usr-1",
  email: "ada@example.org",
  username: "ada_lovelace",
  first_name: "Ada",
  last_name: "Lovelace",
  full_name: "Ada Lovelace",
  role: "researcher",
  is_active: true,
  email_verified: true,
  totp_enabled: false,
  needs_username_onboarding: false,
  google_linked: false,
  created_at: "2026-01-01T00:00:00Z",
};

function makeJsonResponse(data: unknown, status = 200): Response {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function ProbeComponent() {
  const auth = useAuth();
  return (
    <div>
      <span data-testid="auth-status">{auth.status}</span>
      <span data-testid="auth-user">{auth.user?.username ?? "none"}</span>
      <span data-testid="mfa-pending">{auth.pendingMfaChallenge ? "yes" : "no"}</span>
      <span data-testid="expired-notice">{auth.sessionExpiredNotice ?? "none"}</span>
      <button
        type="button"
        onClick={() => {
          void auth.login("ada_lovelace", "StrongPass!234");
        }}
      >
        Trigger Login
      </button>
    </div>
  );
}

describe("apiRequest & AuthContext", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    document.cookie = "el_csrf=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
  });

  it("skips refresh when the server confirms no refresh cookie exists", async () => {
    const request = vi.fn(async () => new Response(null, {
      status: 401, headers: { "X-Session-Refresh": "unavailable" },
    }));
    vi.stubGlobal("fetch", request);
    await expect(apiRequest("/api/v1/auth/me")).rejects.toMatchObject({ status: 401 });
    expect(request).toHaveBeenCalledTimes(1);
  });

  it("injects X-CSRF-Token on mutating requests and performs single-flight refresh on 401", async () => {
    document.cookie = "el_csrf=csrf-token-xyz; path=/";
    let projectsAttempts = 0;
    let refreshCalls = 0;

    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/auth/refresh")) {
        refreshCalls += 1;
        const headers = new Headers(init?.headers);
        expect(headers.get("X-CSRF-Token")).toBe("csrf-token-xyz");
        return makeJsonResponse({ token_type: "bearer" }, 200);
      }
      if (url.endsWith("/api/v1/projects")) {
        projectsAttempts += 1;
        const headers = new Headers(init?.headers);
        expect(headers.get("X-CSRF-Token")).toBe("csrf-token-xyz");
        expect(init?.credentials).toBe("include");
        if (projectsAttempts === 1) {
          return makeJsonResponse({ detail: "Expired access cookie" }, 401);
        }
        return makeJsonResponse({ _id: "proj-1", title: "KV Cache Audit" }, 201);
      }
      throw new Error(`Unexpected URL: ${url}`);
    });

    const [first, second] = await Promise.all([
      apiRequest<{ _id: string }>("/api/v1/projects", {
        method: "POST",
        body: { title: "KV Cache Audit" },
      }),
      apiRequest<{ _id: string }>("/api/v1/projects", {
        method: "POST",
        body: { title: "KV Cache Audit" },
      }),
    ]);

    expect(first._id).toBe("proj-1");
    expect(second._id).toBe("proj-1");
    expect(refreshCalls).toBe(1);
    expect(fetchSpy).toHaveBeenCalled();
  });

  it("propagates ApiClientError on failed refresh without infinite retry", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/auth/refresh")) {
        return makeJsonResponse({ detail: "Refresh revoked" }, 401);
      }
      return makeJsonResponse({ detail: "Unauthorized" }, 401);
    });

    await expect(apiRequest("/api/v1/projects")).rejects.toBeInstanceOf(ApiClientError);
  });

  it("transitions cleanly from login to pending MFA challenge and authenticated user", async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/auth/me")) {
        return makeJsonResponse({ detail: "Unauthorized" }, 401);
      }
      if (url.endsWith("/api/v1/auth/refresh")) {
        return makeJsonResponse({ detail: "No refresh" }, 401);
      }
      if (url.endsWith("/api/v1/auth/login")) {
        return makeJsonResponse({
          token_type: "bearer",
          expires_in_seconds: 0,
          mfa_required: true,
          challenge_token: "mfa-chal-token-1234567890",
        });
      }
      return makeJsonResponse(SAMPLE_USER);
    });

    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <ProbeComponent />
        </AuthProvider>
      </QueryClientProvider>,
    );

    await waitFor(() => expect(screen.getByTestId("auth-status").textContent).toBe("unauthenticated"));

    await act(async () => {
      screen.getByRole("button", { name: "Trigger Login" }).click();
    });

    await waitFor(() => expect(screen.getByTestId("mfa-pending").textContent).toBe("yes"));
    expect(screen.getByTestId("auth-status").textContent).toBe("unauthenticated");
  });
});


it("falls back to existing read APIs only when an older backend returns 404", async () => {
  const requests: string[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async input => {
    const url = String(input); requests.push(url);
    return url.endsWith("/run-summaries") ? makeJsonResponse({ detail: "Not Found" }, 404) : makeJsonResponse([]);
  });
  await expect(workspacesApi.listRuns()).resolves.toEqual([]);
  expect(requests).toEqual(["/api/v1/research/run-summaries", "/api/v1/research/runs"]);
  requests.length = 0;
  vi.mocked(globalThis.fetch).mockImplementation(async input => { requests.push(String(input)); return makeJsonResponse({ detail: "Forbidden" }, 403); });
  await expect(workspacesApi.listRuns()).rejects.toMatchObject({ status: 403 });
  expect(requests).toEqual(["/api/v1/research/run-summaries"]);
});
