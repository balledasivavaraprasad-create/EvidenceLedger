import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { LiveAnnouncerProvider } from "@/components/ui/LiveAnnouncer";
import { AuthProvider } from "@/lib/auth/AuthContext";
import { CinematicLandingPage } from "@/pages/CinematicLandingPage";

const SignUpPage = lazy(() =>
  import("@/pages/auth/SignUpPage").then((m) => ({ default: m.SignUpPage })),
);
const SignInPage = lazy(() =>
  import("@/pages/auth/SignInPage").then((m) => ({ default: m.SignInPage })),
);
const VerifyEmailPage = lazy(() =>
  import("@/pages/auth/VerifyEmailPage").then((m) => ({ default: m.VerifyEmailPage })),
);
const TwoFactorPage = lazy(() =>
  import("@/pages/auth/TwoFactorPage").then((m) => ({ default: m.TwoFactorPage })),
);
const RecoverAccountPage = lazy(() =>
  import("@/pages/auth/RecoverAccountPage").then((m) => ({ default: m.RecoverAccountPage })),
);
const ResetPasswordPage = lazy(() =>
  import("@/pages/auth/ResetPasswordPage").then((m) => ({ default: m.ResetPasswordPage })),
);
const OAuthCallbackPage = lazy(() =>
  import("@/pages/auth/OAuthCallbackPage").then((m) => ({ default: m.OAuthCallbackPage })),
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function RouteFallback() {
  return (
    <div className="el-obsidian-grid flex min-h-dvh items-center justify-center p-6 text-[#F4F2ED]">
      <div className="inline-flex items-center gap-2.5 rounded-full border border-white/15 bg-[#0E131D]/90 px-4 py-2 font-sans text-xs">
        <Loader2 className="h-4 w-4 animate-spin text-[#60A5FA]" aria-hidden="true" />
        <span>Loading view…</span>
      </div>
    </div>
  );
}

function AuthenticatedWorkspaceStub() {
  return (
    <div className="el-paper-grid min-h-dvh p-8 text-[#0E141B]">
      <div className="mx-auto max-w-4xl rounded-2xl border border-[#0E141B]/12 bg-white p-8">
        <h1 className="font-sans text-2xl font-semibold">EvidenceLedger Research Workspace</h1>
        <p className="mt-2 font-sans text-sm text-[#4D5768]">
          Authenticated workspace shell initializes in the next implementation stage.
        </p>
      </div>
    </div>
  );
}

export function AppRoutes() {
  return (
    <Suspense fallback={<RouteFallback />}>
      <Routes>
        <Route path="/" element={<CinematicLandingPage />} />

        <Route path="/auth/sign-up" element={<SignUpPage />} />
        <Route path="/auth/sign-in" element={<SignInPage />} />
        <Route path="/auth/verify-email" element={<VerifyEmailPage />} />
        <Route path="/auth/two-factor" element={<TwoFactorPage />} />
        <Route path="/auth/recover-account" element={<RecoverAccountPage />} />
        <Route path="/auth/reset-password" element={<ResetPasswordPage />} />
        <Route path="/auth/oauth/callback" element={<OAuthCallbackPage />} />

        <Route
          path="/app/*"
          element={
            <ProtectedRoute>
              <AuthenticatedWorkspaceStub />
            </ProtectedRoute>
          }
        />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <LiveAnnouncerProvider>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </LiveAnnouncerProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
