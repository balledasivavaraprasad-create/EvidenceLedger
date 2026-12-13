import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { LiveAnnouncerProvider } from "@/components/ui/LiveAnnouncer";
import type { UserPublic } from "@/lib/api/contracts";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { SignInPage } from "@/pages/auth/SignInPage";
import { SignUpPage } from "@/pages/auth/SignUpPage";
import { TwoFactorPage } from "@/pages/auth/TwoFactorPage";
import { VerifyEmailPage } from "@/pages/auth/VerifyEmailPage";

const VERIFIED_USER: UserPublic = {
  id: "usr-99",
  email: "hopper@lab.org",
  username: "grace_hopper",
  first_name: "Grace",
  last_name: "Hopper",
  full_name: "Grace Hopper",
  role: "researcher",
  is_active: true,
  email_verified: true,
  totp_enabled: true,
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

function renderAuthRouter(initialEntries: string[], initialUser?: UserPublic | null) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={initialEntries}>
        <LiveAnnouncerProvider>
          <AuthProvider initialUser={initialUser}>
            <Routes>
              <Route path="/" element={<div>Landing Home</div>} />
              <Route path="/auth/sign-up" element={<SignUpPage />} />
              <Route path="/auth/sign-in" element={<SignInPage />} />
              <Route path="/auth/verify-email" element={<VerifyEmailPage />} />
              <Route path="/auth/two-factor" element={<TwoFactorPage />} />
              <Route
                path="/app"
                element={
                  <ProtectedRoute>
                    <div data-testid="workspace-root">Protected Workspace</div>
                  </ProtectedRoute>
                }
              />
            </Routes>
          </AuthProvider>
        </LiveAnnouncerProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Authentication & recovery flows", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("blocks protected routes when unauthenticated and navigates to sign-in", async () => {
    renderAuthRouter(["/app"], null);
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /Sign in to EvidenceLedger/i })).toBeInTheDocument(),
    );
  });

  it("checks username availability live and routes sign-up to email verification", async () => {
    const user = userEvent.setup({ delay: null });
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/check-username?username=taken_user")) {
        return makeJsonResponse({
          available: false,
          normalized: "taken_user",
          reason: "Handle already in use",
        });
      }
      if (url.includes("/check-username?username=grace_hopper")) {
        return makeJsonResponse({ available: true, normalized: "grace_hopper" });
      }
      if (url.endsWith("/api/v1/auth/register")) {
        return makeJsonResponse(
          {
            id: "usr-99",
            email: "hopper@lab.org",
            username: "grace_hopper",
            email_verified: false,
            next_step: "verify_email",
            message: "Account created.",
            debug_verification_token: "verify-tok-1234567890abcdef",
          },
          201,
        );
      }
      return makeJsonResponse({ detail: "Unexpected" }, 404);
    });

    renderAuthRouter(["/auth/sign-up"], null);

    await user.type(screen.getByLabelText(/First name/i), "Grace");
    await user.type(screen.getByLabelText(/Last name/i), "Hopper");
    await user.type(screen.getByLabelText(/Email address/i), "hopper@lab.org");

    const usernameInput = screen.getByLabelText(/Unique handle/i);
    await user.type(usernameInput, "taken_user");
    await waitFor(
      () => expect(screen.getByText(/Handle already in use/i)).toBeInTheDocument(),
      { timeout: 2500 },
    );

    await user.clear(usernameInput);
    await user.type(usernameInput, "grace_hopper");
    await waitFor(
      () => expect(screen.getByText(/@grace_hopper is available/i)).toBeInTheDocument(),
      { timeout: 2500 },
    );

    await user.type(screen.getByLabelText(/^Password/i, { selector: "input" }), "CompilerPass!2026");
    const confirmInput = screen.getByLabelText(/^Re-enter password/i, { selector: "input" });
    await user.type(confirmInput, "MismatchPass!1");
    await user.tab();
    await waitFor(() => expect(screen.getByText(/Passwords do not match/i)).toBeInTheDocument());

    await user.clear(confirmInput);
    await user.type(confirmInput, "CompilerPass!2026");

    await user.click(screen.getByRole("button", { name: /Create Account & Continue/i }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /Verify your email address/i })).toBeInTheDocument(),
    );
    expect(screen.getByText(/hopper@lab\.org/i)).toBeInTheDocument();
  });

  it("gates MFA-enabled sign-in before entering protected workspace", async () => {
    const user = userEvent.setup({ delay: null });
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.endsWith("/api/v1/auth/login")) {
        return makeJsonResponse({
          token_type: "bearer",
          expires_in_seconds: 0,
          mfa_required: true,
          challenge_token: "mfa-chal-xyz-1234567890abcd",
        });
      }
      if (url.endsWith("/api/v1/auth/mfa/challenge")) {
        return makeJsonResponse({
          token_type: "bearer",
          expires_in_seconds: 900,
          mfa_required: false,
          user: VERIFIED_USER,
        });
      }
      return makeJsonResponse({ detail: "Not found" }, 404);
    });

    renderAuthRouter(["/auth/sign-in"], null);

    await user.type(screen.getByLabelText(/Email address or @username/i), "grace_hopper");
    await user.type(screen.getByLabelText(/^Password/i, { selector: "input" }), "CompilerPass!2026");
    await user.click(screen.getByRole("button", { name: /^Sign In$/i }));

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /Enter two-factor code/i })).toBeInTheDocument(),
    );
    expect(screen.queryByTestId("workspace-root")).not.toBeInTheDocument();

    const otpInput = screen.getByLabelText(/6-digit authenticator code/i);
    await user.type(otpInput, "123456");
    await user.click(screen.getByRole("button", { name: /Verify & Enter Workspace/i }));

    await waitFor(() => expect(screen.getByTestId("workspace-root")).toBeInTheDocument());
  });
});
