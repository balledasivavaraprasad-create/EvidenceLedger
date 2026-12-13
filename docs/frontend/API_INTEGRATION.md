# EvidenceLedger — Backend API Integration Contract (`docs/frontend/API_INTEGRATION.md`)

> Grounded 1:1 in the running FastAPI OpenAPI application (`main` @ `f1018a0`). Never fabricate endpoints or client-side auth bypasses.

---

## 1. Central HTTP Client (`src/lib/api/client.ts`)
- **Base URL:** `import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8100"` (public env var only; Vite dev server may also proxy `/api` cleanly).
- **Credentials & CSRF:**
  - Always sends `credentials: "include"` so browser `el_access`, `el_refresh`, and `el_oauth_state` HttpOnly cookies ride automatically.
  - On mutating requests (`POST`, `PATCH`, `PUT`, `DELETE`), reads readable cookie `el_csrf` and sets `X-CSRF-Token`.
- **Single-Flight Token Refresh:**
  - On `401 Unauthorized` (excluding `/auth/login`, `/auth/refresh`, `/auth/mfa/challenge`), shares a single in-flight `refreshSessionPromise` calling `POST /api/v1/auth/refresh`, retries the original request **at most once**, and triggers global session clear + sign-in redirect if refresh fails.
- **Timeouts, Cancellation & Errors:**
  - Supports `AbortSignal` propagation (TanStack Query passes `signal` natively) + default `20s` timeout via `AbortSignal.timeout` / `AbortController`.
  - Normalizes server responses into typed `ApiClientError(status, detail, code)` without leaking stack traces.

---

## 2. SSE Streaming (`EventSource` / `fetch` stream helper)
- `GET /api/v1/research/runs/{run_id}/stream` uses cookie credentials (`withCredentials: true`) or `fetch` streaming reader supporting:
  - Tracking `lastEventId` (`id: <seq>`),
  - Automatic backoff reconnect sending `Last-Event-ID` cleanly so duplicate stage events are never rendered twice,
  - Clean `AbortController` teardown on unmount.

---

## 3. Implemented Backend Endpoints Mapped to Frontend Hooks

| Domain | Endpoints Consumed | TanStack Query / Mutation Keys |
|---|---|---|
| **Auth & Security** | `GET /api/v1/auth/check-username`, `POST /register`, `/verify-email`, `/resend-verification`, `/login`, `/mfa/setup`, `/mfa/confirm`, `/mfa/challenge`, `/mfa/disable`, `/recover-account`, `/reset-password`, `/refresh`, `/logout`, `/logout-all`, `GET /me`, `PATCH /profile`, `POST /change-password`, `GET /oauth/google/start`, `POST /oauth/google/callback`, `/complete-onboarding` | `["auth", "me"]`, `["auth", "username", username]` |
| **Papers & Ingestion** | `POST /api/v1/papers/resolve`, `GET /api/v1/papers/{id}`, `POST /api/v1/papers/{id}/ingest`, `GET /api/v1/papers/{id}/evidence`, `GET /api/v1/evidence/{record_id}`, `POST /api/v1/evidence/{record_id}/review` | `["paper", id]`, `["paper", id, "evidence", filters]`, `["evidence", recordId]` |
| **Comparability** | `POST /api/v1/compare`, `POST /api/v1/compare/pareto` | `["compare", payloadHash]`, `["pareto", payloadHash]` |
| **Search** | `GET /api/v1/search/papers`, `GET /api/v1/search/evidence` | `["search", "papers", params]`, `["search", "evidence", params]` |
| **Workspaces & Runs** | `POST /api/v1/research/pico/parse`, `GET/POST /api/v1/projects`, `GET/PATCH /api/v1/projects/{id}`, `GET/POST /api/v1/research/runs`, `GET /research/runs/{id}`, `POST /research/runs/{id}/cancel`, `GET /research/runs/{id}/stream` | `["projects"]`, `["project", id]`, `["runs"]`, `["run", id]` |
| **Watchlists** | `GET/POST /api/v1/watchlists`, `DELETE /api/v1/watchlists/{id}`, `POST /watchlists/{id}/evaluate`, `GET /watchlists/{id}/events`, `POST /watchlists/events/{id}/ack` | `["watchlists"]`, `["watchlist", id, "events"]` |
