import { preloadableRoute } from "./preloadableRoute";
import { signInRoute } from "@/lib/auth/signInRoute";
import { signUpRoute } from "@/lib/auth/signUpRoute";

/** Shared by React.lazy and navigation intent: one module graph per destination. */
export const routeLoaders = {
  LandscapeLandingPage: preloadableRoute(() =>
  import("@/pages/concepts/LandscapeLandingPage").then((m) => ({ default: m.LandscapeLandingPage }))),
  MethodologyPage: preloadableRoute(() => import("@/pages/public/PublicResearchPages").then((m) => ({ default: m.MethodologyPage }))),
  ResearchGuidePage: preloadableRoute(() => import("@/pages/public/PublicResearchPages").then((m) => ({ default: m.ResearchGuidePage }))),
  SignUpPage: signUpRoute,
  SignInPage: signInRoute,
  VerifyEmailPage: preloadableRoute(() =>
  import("@/pages/auth/VerifyEmailPage").then((m) => ({ default: m.VerifyEmailPage }))),
  TwoFactorPage: preloadableRoute(() =>
  import("@/pages/auth/TwoFactorPage").then((m) => ({ default: m.TwoFactorPage }))),
  RecoverAccountPage: preloadableRoute(() =>
  import("@/pages/auth/RecoverAccountPage").then((m) => ({ default: m.RecoverAccountPage }))),
  ResetPasswordPage: preloadableRoute(() =>
  import("@/pages/auth/ResetPasswordPage").then((m) => ({ default: m.ResetPasswordPage }))),
  OAuthCallbackPage: preloadableRoute(() =>
  import("@/pages/auth/OAuthCallbackPage").then((m) => ({ default: m.OAuthCallbackPage }))),
  DashboardPage: preloadableRoute(() =>
  import("@/pages/app/DashboardPage").then((m) => ({ default: m.DashboardPage }))),
  SearchDiscoveryPage: preloadableRoute(() =>
  import("@/pages/app/SearchDiscoveryPage").then((m) => ({ default: m.SearchDiscoveryPage }))),
  PaperDetailPage: preloadableRoute(() =>
  import("@/pages/app/PaperDetailPage").then((m) => ({ default: m.PaperDetailPage }))),
  ProjectsPage: preloadableRoute(() =>
  import("@/pages/app/ProjectsPage").then((m) => ({ default: m.ProjectsPage }))),
  ProjectWorkspacePage: preloadableRoute(() =>
  import("@/pages/app/ProjectWorkspacePage").then((m) => ({ default: m.ProjectWorkspacePage }))),
  EvidenceOverviewPage: preloadableRoute(() =>
  import("@/pages/app/EvidenceOverviewPage").then((m) => ({ default: m.EvidenceOverviewPage }))),
  ResearchSynthesisPage: preloadableRoute(() =>
  import("@/pages/app/ResearchSynthesisPage").then((m) => ({ default: m.ResearchSynthesisPage }))),
  ResearchHistoryPage: preloadableRoute(() =>
  import("@/pages/app/ResearchHistoryPage").then((m) => ({ default: m.ResearchHistoryPage }))),
  ProfilePage: preloadableRoute(() =>
  import("@/pages/app/ProfilePage").then((m) => ({ default: m.ProfilePage }))),
  AccountSettingsPage: preloadableRoute(() =>
  import("@/pages/app/AccountSettingsPage").then((m) => ({ default: m.AccountSettingsPage }))),
  SecuritySettingsPage: preloadableRoute(() =>
  import("@/pages/app/SecuritySettingsPage").then((m) => ({ default: m.SecuritySettingsPage }))),
  MemorySettingsPage: preloadableRoute(() =>
  import("@/pages/app/MemorySettingsPage").then((m) => ({ default: m.MemorySettingsPage }))),
};

export function routeLoaderFor(path: string) {
  switch (path.replace(/\/$/, "") || "/") {
    case "/": return routeLoaders.LandscapeLandingPage;
    case "/methodology": return routeLoaders.MethodologyPage;
    case "/research-guide": return routeLoaders.ResearchGuidePage;
    case "/app": return routeLoaders.DashboardPage;
    case "/app/search": return routeLoaders.SearchDiscoveryPage;
    case "/app/projects": return routeLoaders.ProjectsPage;
    case "/app/evidence": return routeLoaders.EvidenceOverviewPage;
    case "/app/history": return routeLoaders.ResearchHistoryPage;
    case "/app/profile": return routeLoaders.ProfilePage;
    case "/app/settings": return routeLoaders.AccountSettingsPage;
    case "/app/settings/security": return routeLoaders.SecuritySettingsPage;
    case "/app/memory": return routeLoaders.MemorySettingsPage;
    case "/auth/sign-in": return routeLoaders.SignInPage;
    case "/auth/sign-up": return routeLoaders.SignUpPage;
    case "/auth/verify-email": return routeLoaders.VerifyEmailPage;
    case "/auth/two-factor": return routeLoaders.TwoFactorPage;
    case "/auth/recover-account": return routeLoaders.RecoverAccountPage;
    case "/auth/reset-password": return routeLoaders.ResetPasswordPage;
    case "/auth/oauth/callback": return routeLoaders.OAuthCallbackPage;
  }
  if (/^\/app\/projects\/[^/]+$/.test(path)) return routeLoaders.ProjectWorkspacePage;
  if (/^\/app\/research\/[^/]+$/.test(path)) return routeLoaders.ResearchSynthesisPage;
  if (/^\/app\/papers\/[^/]+$/.test(path)) return routeLoaders.PaperDetailPage;
  return undefined;
}
