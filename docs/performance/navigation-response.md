# Navigation response follow-up

## Verified bottlenecks

The production demo account's 12-run history downloaded 148,507 UTF-8 bytes from the legacy `/api/v1/research/runs` endpoint. Checkpoints alone occupied 55,738 bytes. A completed run detail downloaded 14,336 bytes, including two citations and six stages. Measurements came from authenticated JSON documents rendered in Chrome, without extracting cookies or tokens.

The first performance pass improved intent-prepared navigation; it did not remove cold page downloads on touch or the unused execution data from API responses.

## Changes

- New owner-scoped `GET /api/v1/research/run-summaries` selects only list fields in MongoDB. Dashboard, history and project lists use it. Existing full APIs remain unchanged.
- Live progress polling selects only ID, status and stages, rather than reloading full checkpoints and synthesis every 450 ms. Event frequency and SSE payloads stay unchanged.
- New `GET /api/v1/research/runs/{id}/view` excludes worker checkpoint/lease data at the database read. Real synthesis, citations, stages and source IDs remain intact. The worker continues using complete checkpoints.
- A 404-only fallback keeps the frontend usable during independent backend/frontend rollouts; authentication, permission and network errors do not trigger fallback.
- Primary workspace and reader-template route code warms sequentially during idle time after the current view gets priority. No API calls or research runs start in this background preparation; Data Saver and 2G disable it.
- Existing project documents and accepted creation responses seed the correct detail cache, without treating incomplete summaries as full research results.
- Known research titles/statuses appear while full sources load. Pending history counts no longer briefly display zero.
- New workspace navigation resets the reading position and focuses the main view. Browser Back remains exempt from that reset.
- Reading surfaces remain opaque during their shorter entrance/selection motion, avoiding low contrast during interactions and reduced-motion changes.

## Verification

Controlled Chromium test: a first prepared destination heading appeared in 42 ms while its API response was deliberately delayed 1,500 ms. This is a local interaction measurement, not a production network latency percentile.

Repository/API tests prove projection, owner isolation, unauthenticated rejection, unchanged source/citation/stage data and preservation of full legacy checkpoints. A 250 KB checkpoint fixture returns a summary under 1.5 KB. Browser tests cover idle loading without API speculation, cached project opening, no duplicate detail read after research submission, slow-API responsiveness, scroll/focus behavior, reduced motion, accessibility and existing journeys.

Live deployment measurements must be verified separately after release. Render cold starts, network round trips and external research-provider latency remain independent of route code preparation; no infrastructure plan changes are included.

Validation: 19 frontend unit/component tests, 124 backend tests (one optional test skipped), 29 Playwright tests including axe; lint, TypeScript, Ruff, ty and production build pass.
