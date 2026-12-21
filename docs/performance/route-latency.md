# Route responsiveness pass

Implementation branch: `codex/route-latency`.

## Changes

- Route code prepares on 80 ms mouse intent, keyboard focus or touch/pointer down. Prepared components render synchronously rather than entering a new lazy-loading fallback. Cold routes retain Suspense and error recovery.
- Account links and router share one prepared component. The command palette prepares only the highlighted destination after 80 ms.
- Projects, dashboard, research history, project details and run details prepare existing query-cache entries in parallel with code. Identical queries share requests; at most two destinations speculate on API data concurrently. No research execution is prefetched.
- Protected data prefetch requires authenticated context. Data Saver/2G connections skip delegated speculative loading. Existing query invalidation and logout cache clearing remain in force.
- Research SSE subscription follows run identity and active/terminal state, rather than reconnecting every refreshed snapshot. Stream-only events survive older polling snapshots. Completion and unmount release the connection.
- Healthy SSE uses 5-second reconciliation instead of 1.1-second polling; a failed/closed stream returns to 1.1-second polling. This config reduces steady-state backup polling from about 55 to 12 requests/minute per active view (~78%). This is a request-frequency calculation, not a measured server-throughput result.
- Workspace entrances use 260 ms motion, readable starting opacity and bounded eight-item staggering instead of long, initially invisible reveals. Reduced-motion handling remains intact.

## Matched browser timings

Production builds on the same local machine, Chromium, one worker, three independent contexts per build. Baseline is the unchanged `393ac01` tree (also identical to `origin/main` at `41bb531`). The test injects a 250 ms Projects chunk delay and 300 ms projects API delay, focuses the destination for 650 ms, then measures from the actual browser click event until the project empty-state heading is visible. API fixtures are test-only.

| Click-to-ready | Baseline samples | Optimized samples | Median before → after |
| --- | --- | --- | --- |
| First visit after keyboard intent | 843, 833, 808 ms | 72, 49, 49 ms | 833 → 49 ms (~94% lower) |
| Repeat visit | 32, 31, 30 ms | 29, 28, 28 ms | 31 → 28 ms |

This measures prepared navigation, not fresh-site loading or real research completion time. Users who click without a preparation interval still need downloads/data. Production latency varies with network, Render cold starts and external providers.

Public production spot checks (existing deployment, not this branch): frontend HTTP 200 / 213 ms first byte; Render `/api/v1/health/live` HTTP 200 / 349 ms; `/api/v1/health/ready` HTTP 200 / 235 ms. These are single observations, not percentiles or load tests.

Entry JS gzip: 160.54 → 162.25 kB (+1.71 kB); page modules remain split. No new dependencies, backend changes, API contract changes or infrastructure changes.

## Verification

- Lint and TypeScript: pass.
- Unit/integration: 18 tests pass, including prepared-route import deduplication, retry, form-state preservation and stream lifecycle across refreshed snapshots.
- Production build: pass.
- Playwright: 24 tests pass, including axe accessibility checks, mobile/tablet layouts, keyboard/reduced motion, rapid route changes, failed-download recovery, auth-page preparation, one-request data reuse and Data Saver fallback.

No authenticated production load test was performed, no additional demo runs were created, and backend research throughput has not been benchmarked under concurrent load. Production deployment is unchanged by this branch.
