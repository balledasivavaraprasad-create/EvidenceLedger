# EvidenceLedger — Frontend Architecture (`docs/frontend/FRONTEND_ARCHITECTURE.md`)

> **Baseline:** `main` @ `f1018a0` · **Branch Stack:** `frontend/design-system-and-auth` → `frontend/research-workspace` → `frontend/qa-and-ci`  
> **Core Rule:** Preserve [CinematicLandingPage.tsx](file:///Users/siva/Documents/EvidenceLedger/src/pages/CinematicLandingPage.tsx) intact on `/` while extending the design system into an authenticated research platform backed cleanly by our FastAPI + MongoDB API.

---

## 1. Directory & Module Architecture (`src/`)

```text
src/
├── App.tsx                         # Router + QueryClient + AuthProvider + GSAP route transitions
├── main.tsx                        # StrictMode root mount
├── index.css                       # Unified tokens, Liquid Glass layers, form/dialog primitives
├── lib/
│   ├── api/
│   │   ├── client.ts               # Typed fetch client (credentials: include, X-CSRF-Token, auto-refresh once)
│   │   ├── contracts.ts            # Strict TypeScript interfaces aligned 1:1 with backend OpenAPI schemas
│   │   ├── auth.ts                 # Auth, username check, MFA, email verify, recovery & Google OAuth API
│   │   ├── papers.ts               # Paper resolve, ingest, search, evidence traceability & curator review
│   │   ├── comparability.ts        # Pairwise compatibility & Pareto frontier API
│   │   └── workspaces.ts           # Projects, PICO parsing, SSE research runs, watchlists & alerts
│   └── auth/
│       └── AuthContext.tsx         # HttpOnly cookie session bootstrap, MFA/onboarding gates, clean logout
├── motion/
│   ├── register.ts                 # Existing GSAP plugin registration (`ScrollTrigger`, `SplitText`, `DrawSVG`, `MorphSVG`, `ScrollTo`)
│   ├── tokens.ts                   # Shared motion timings & eases
│   ├── cinemaMotion.ts             # Existing landing scroll choreography (untouched)
│   └── workspaceMotion.ts          # Context-safe page transitions, magnetic primary CTAs, ink-draw SVG links, list staggers
├── components/
│   ├── cinema/                     # Existing landing components (`ChapterNavigation` extended cleanly with Auth/App links)
│   ├── layout/                     # `FolioIndexDialog` + new `AppShellLayout` (rail sidebar, command header, mobile drawer)
│   ├── ui/                         # Accessible `Button`, `FormField`, `SegmentedOtpInput` (single-input WCAG compliant), `Dialog`, `StatusBadge`, `Skeleton`
│   └── research/                   # `PicoEditorPanel`, `EvidenceTraceabilityDrawer`, `ParetoWorkspaceChart`
├── pages/
│   ├── CinematicLandingPage.tsx    # Preserved landing experience (`/`)
│   ├── auth/                       # `SignUpPage`, `SignInPage`, `VerifyEmailPage`, `TwoFactorPage`, `RecoverAccountPage`, `ResetPasswordPage`, `OAuthCallbackPage`
│   └── app/                        # Lazy-loaded authenticated workspace pages (`/app/*`)
└── tests/                          # Vitest + React Testing Library unit/component suites + Playwright E2E
```

---

## 2. State Ownership Boundaries

| State Kind | Owner | Rule |
|---|---|---|
| **Server data** (papers, evidence, projects, runs, watchlists, user profile) | **TanStack Query (`@tanstack/react-query`)** | Centralized query keys per domain; explicit invalidation on mutation; zero duplicate caches. |
| **Auth session** (`authenticated`, `loading`, `mfa_required`, `unauthenticated`) | **Backend HttpOnly cookies + `AuthContext`** | **Never store JWTs or refresh tokens in `localStorage` or `sessionStorage`.** State derived from `/api/v1/auth/me` and refreshed via `POST /api/v1/auth/refresh` (max 1 retry per 401 to prevent loops). |
| **CSRF protection** | `el_csrf` cookie + `X-CSRF-Token` header | `client.ts` reads `el_csrf` cookie automatically and attaches `X-CSRF-Token` on `POST`/`PATCH`/`DELETE`. |
| **Form state** | **React Hook Form + Zod** | Schema validation on blur/submit, clearing inline error on edit (`Modern Web Guidance` validation matrix). Passwords cleared cleanly after submission. |
| **Route & URL filters** | **React Router** (`searchParams`, route params) | Deep-linkable search queries, paper IDs, project IDs, and research run IDs. |
| **UI transitions** | **GSAP (`useGSAP`, scoped refs)** | Declarative entry/transition timelines cleaned up automatically on unmount; static fallback under `prefers-reduced-motion: reduce`. |

---

## 3. Code Splitting & Performance Guarantees
- Unauthenticated landing visitors (`/`) load **zero** dashboard, project, or workspace chunks (`React.lazy` splits `/auth/*` and `/app/*` routes).
- Existing landing video sequence and GSAP ScrollTrigger timelines remain isolated inside `CinematicLandingPage`.
- Every page sets an accessible `document.title` and exposes a skip link + single `<main>` landmark.
