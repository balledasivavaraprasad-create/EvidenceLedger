import { loadSignInPage } from "@/lib/auth/signInRoute";
import { InteractionLayer } from "@/motion/InteractionLayer";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Loader2 } from "@/components/icons";
import { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { LiveAnnouncerProvider } from "@/components/ui/LiveAnnouncer";
import { AppShellLayout } from "@/components/workspace/AppShellLayout";
import { AuthProvider } from "@/lib/auth/AuthContext";

const LandscapeLandingPage = lazy(() =>
  import("@/pages/concepts/LandscapeLandingPage").then((m) => ({ default: m.LandscapeLandingPage })),
);

const MethodologyPage = lazy(() => import("@/pages/public/PublicResearchPages").then((m) => ({ default: m.MethodologyPage })));
const ResearchGuidePage = lazy(() => import("@/pages/public/PublicResearchPages").then((m) => ({ default: m.ResearchGuidePage })));

const SignUpPage = lazy(() =>
  import("@/pages/auth/SignUpPage").then((m) => ({ default: m.SignUpPage })),
);
const SignInPage = lazy(loadSignInPage);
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

const DashboardPage = lazy(() =>
  import("@/pages/app/DashboardPage").then((m) => ({ default: m.DashboardPage })),
);
const SearchDiscoveryPage = lazy(() =>
  import("@/pages/app/SearchDiscoveryPage").then((m) => ({ default: m.SearchDiscoveryPage })),
);
const PaperDetailPage = lazy(() =>
  import("@/pages/app/PaperDetailPage").then((m) => ({ default: m.PaperDetailPage })),
);
const ProjectsPage = lazy(() =>
  import("@/pages/app/ProjectsPage").then((m) => ({ default: m.ProjectsPage })),
);
const ProjectWorkspacePage = lazy(() =>
  import("@/pages/app/ProjectWorkspacePage").then((m) => ({ default: m.ProjectWorkspacePage })),
);
const EvidenceOverviewPage = lazy(() =>
  import("@/pages/app/EvidenceOverviewPage").then((m) => ({ default: m.EvidenceOverviewPage })),
);
const ResearchSynthesisPage = lazy(() =>
  import("@/pages/app/ResearchSynthesisPage").then((m) => ({ default: m.ResearchSynthesisPage })),
);
const ResearchHistoryPage = lazy(() =>
  import("@/pages/app/ResearchHistoryPage").then((m) => ({ default: m.ResearchHistoryPage })),
);
const ProfilePage = lazy(() =>
  import("@/pages/app/ProfilePage").then((m) => ({ default: m.ProfilePage })),
);
const AccountSettingsPage = lazy(() =>
  import("@/pages/app/AccountSettingsPage").then((m) => ({ default: m.AccountSettingsPage })),
);
const SecuritySettingsPage = lazy(() =>
  import("@/pages/app/SecuritySettingsPage").then((m) => ({ default: m.SecuritySettingsPage })),
);
const MemorySettingsPage = lazy(() =>
  import("@/pages/app/MemorySettingsPage").then((m) => ({ default: m.MemorySettingsPage })),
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
  const { pathname } = useLocation();
  if (pathname.startsWith("/auth/")) return <div className="public-route-loading flex items-center justify-center" role="status">Loading account page…</div>;
  if (["/", "/concept/landscape", "/research-guide", "/methodology"].includes(pathname)) return <div className="public-route-loading" role="status"><span className="sr-only">Loading EvidenceLedger…</span></div>;
  return (
    <div className="el-obsidian-grid flex min-h-dvh items-center justify-center p-6 text-[#F4F2ED]">
      <div className="inline-flex items-center gap-2.5 rounded-full border border-white/15 bg-[#131313]/90 px-4 py-2 font-sans text-xs">
        <Loader2 className="h-4 w-4 animate-spin text-[#9c9c9c]" aria-hidden="true" />
        <span>Loading view…</span>
      </div>
    </div>
  );
}

export function AppRoutes() {
  return (
    <Suspense fallback={<RouteFallback />}>
      <Routes>
        <Route path="/" element={<LandscapeLandingPage />} />
        <Route path="/archive/film" element={<Navigate to="/" replace />} />
        <Route path="/methodology" element={<MethodologyPage />} />
        <Route path="/research-guide" element={<ResearchGuidePage />} />
        <Route path="/concept/landscape" element={<Navigate to="/" replace />} />

        <Route path="/auth/sign-up" element={<SignUpPage />} />
        <Route path="/auth/sign-in" element={<SignInPage />} />
        <Route path="/auth/verify-email" element={<VerifyEmailPage />} />
        <Route path="/auth/two-factor" element={<TwoFactorPage />} />
        <Route path="/auth/recover-account" element={<RecoverAccountPage />} />
        <Route path="/auth/reset-password" element={<ResetPasswordPage />} />
        <Route path="/auth/oauth/callback" element={<OAuthCallbackPage />} />

        <Route
          path="/app"
          element={
            <ProtectedRoute>
              <AppShellLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<DashboardPage />} />
          <Route path="search" element={<SearchDiscoveryPage />} />
          <Route path="papers/:paperId" element={<PaperDetailPage />} />
          <Route path="projects" element={<ProjectsPage />} />
          <Route path="projects/:projectId" element={<ProjectWorkspacePage />} />
          <Route path="evidence" element={<EvidenceOverviewPage />} />
          <Route path="research/:researchId" element={<ResearchSynthesisPage />} />
          <Route path="history" element={<ResearchHistoryPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="settings" element={<AccountSettingsPage />} />
          <Route path="settings/security" element={<SecuritySettingsPage />} />
          <Route path="memory" element={<MemorySettingsPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <InteractionLayer>
        <LiveAnnouncerProvider>
          <AuthProvider>
            <AppRoutes />
          </AuthProvider>
        </LiveAnnouncerProvider>
        </InteractionLayer>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
