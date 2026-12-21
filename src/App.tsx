import { useIdleRoutePreparation } from "@/lib/navigation/useIdleRoutePreparation";
import { routeLoaders } from "@/lib/navigation/routes";
import { useNavigationIntent } from "@/lib/navigation/useNavigationIntent";
import { InteractionLayer } from "@/motion/InteractionLayer";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Loader2 } from "@/components/icons";
import { Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { LiveAnnouncerProvider } from "@/components/ui/LiveAnnouncer";
import { AppShellLayout } from "@/components/workspace/AppShellLayout";
import { AuthProvider } from "@/lib/auth/AuthContext";

const LandscapeLandingPage = routeLoaders.LandscapeLandingPage.Component;
const MethodologyPage = routeLoaders.MethodologyPage.Component;
const ResearchGuidePage = routeLoaders.ResearchGuidePage.Component;
const SignUpPage = routeLoaders.SignUpPage.Component;
const SignInPage = routeLoaders.SignInPage.Component;
const VerifyEmailPage = routeLoaders.VerifyEmailPage.Component;
const TwoFactorPage = routeLoaders.TwoFactorPage.Component;
const RecoverAccountPage = routeLoaders.RecoverAccountPage.Component;
const ResetPasswordPage = routeLoaders.ResetPasswordPage.Component;
const OAuthCallbackPage = routeLoaders.OAuthCallbackPage.Component;
const DashboardPage = routeLoaders.DashboardPage.Component;
const SearchDiscoveryPage = routeLoaders.SearchDiscoveryPage.Component;
const PaperDetailPage = routeLoaders.PaperDetailPage.Component;
const ProjectsPage = routeLoaders.ProjectsPage.Component;
const ProjectWorkspacePage = routeLoaders.ProjectWorkspacePage.Component;
const EvidenceOverviewPage = routeLoaders.EvidenceOverviewPage.Component;
const ResearchSynthesisPage = routeLoaders.ResearchSynthesisPage.Component;
const ResearchHistoryPage = routeLoaders.ResearchHistoryPage.Component;
const ProfilePage = routeLoaders.ProfilePage.Component;
const AccountSettingsPage = routeLoaders.AccountSettingsPage.Component;
const SecuritySettingsPage = routeLoaders.SecuritySettingsPage.Component;
const MemorySettingsPage = routeLoaders.MemorySettingsPage.Component;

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
  useNavigationIntent();
  useIdleRoutePreparation();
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
