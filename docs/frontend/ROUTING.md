# EvidenceLedger — Application Routing Plan (`docs/frontend/ROUTING.md`)

All routes use **React Router** (`createBrowserRouter` / `<Routes>`) with route-level `React.lazy` code splitting for `/auth/*` and `/app/*`.

---

## 1. Public Routes

| Route | Component | Behaviour & Backend Backing |
|---|---|---|
| `/` | `CinematicLandingPage` | Preserved 8-chapter landing experience. Header adds `Sign in` (`/auth/sign-in`), `Create account` (`/auth/sign-up`), and direct `/app` entry when signed in. `FinalCTA` routes to `/app` or `/auth/sign-up`. |
| `/auth/sign-up` | `SignUpPage` | First/last name, debounced unique username (`/api/v1/auth/check-username`), email, password + confirmation + strength meter → `POST /api/v1/auth/register` → redirects to `/auth/verify-email`. |
| `/auth/sign-in` | `SignInPage` | Email or username + password → `POST /api/v1/auth/login`; Continue with Google (`/api/v1/auth/oauth/google/start`); links to `/auth/recover-account` and `/auth/sign-up`. Redirects to `/auth/two-factor` if `mfa_required: true`. |
| `/auth/verify-email` | `VerifyEmailPage` | Consumes verification token (`POST /api/v1/auth/verify-email`) + resend button (`POST /api/v1/auth/resend-verification`). |
| `/auth/two-factor` | `TwoFactorPage` | Segmented accessible 6-digit TOTP or backup recovery code challenge (`POST /api/v1/auth/mfa/challenge`), gated by active `challenge_token` in AuthContext memory. |
| `/auth/recover-account` | `RecoverAccountPage` | Requests non-enumerating password reset token (`POST /api/v1/auth/recover-account`). |
| `/auth/reset-password` | `ResetPasswordPage` | Sets new password via single-use recovery token (`POST /api/v1/auth/reset-password`). |
| `/auth/oauth/callback` | `OAuthCallbackPage` | Exchanges OAuth `code` & `state` via backend (`POST /api/v1/auth/oauth/google/callback`); handles new-user unique username onboarding (`complete-onboarding`), MFA gate, or authenticated redirect. |

---

## 2. Protected Research Application Routes (`/app/*`)
Guarded cleanly by `<ProtectedRoute>` (shows calm verification skeleton while `GET /api/v1/auth/me` + `POST /api/v1/auth/refresh` resolves; redirects unauthenticated visitors cleanly to `/auth/sign-in` preserving intended `from` path). Real security enforcement lives server-side via HttpOnly cookies & CSRF validation.

| Route | Component | Core Capability |
|---|---|---|
| `/app` | `DashboardPage` | Quick scientific search + PICO composer launch, saved projects, recent research runs, ledger watchlist alerts, and direct paper ingestion trigger. |
| `/app/search` | `SearchDiscoveryPage` | Multi-facet discovery across `/api/v1/search/papers` and `/api/v1/search/evidence`, PICO question builder (`/research/pico/parse`), retraction filters, and research run launch. |
| `/app/papers/:paperId` | `PaperDetailPage` | Canonical paper metadata (`Crossref`/`OpenAlex`/`arXiv`), retraction badge, source ingestion trigger (`POST /papers/{id}/ingest`), and all extracted condition-structured evidence records. |
| `/app/projects` | `ProjectsPage` | List & create owner-scoped research workspaces (`GET/POST /api/v1/projects`). |
| `/app/projects/:projectId` | `ProjectWorkspacePage` | Workspace detail tying research question, editable PICO decomposition, saved papers, evidence comparability matrix, and new run launch. |
| `/app/evidence` | `EvidenceOverviewPage` | Evidence traceability explorer + interactive **Condition-Gated Pareto Frontier** (`POST /api/v1/compare`, `POST /api/v1/compare/pareto`) + Watchlist monitor (`GET/POST/DELETE /api/v1/watchlists`). |
| `/app/research/:researchId` | `ResearchSynthesisPage` | Real SSE execution progress (`GET /research/runs/{id}/stream` with `Last-Event-ID`), synthesis findings, contradictory mismatches, limitations, and clickable paper/evidence citations. |
| `/app/history` | `ResearchHistoryPage` | Chronological log of past tracked research runs (`GET /api/v1/research/runs`) and cancellation controls. |
| `/app/profile` | `ProfilePage` | Public researcher profile metadata & quick navigation (`GET/PATCH /api/v1/auth/profile`). |
| `/app/settings` | `AccountSettingsPage` | Profile details & workspace preferences. |
| `/app/settings/security` | `SecuritySettingsPage` | TOTP 2FA QR enrolment + backup codes (`/mfa/setup`, `/mfa/confirm`), disable 2FA, password rotation (`/change-password`), and `Logout all sessions` (`/logout-all`). |
