# Final build cleanup and interaction fixes

Branch: `revised-ui`. This record supersedes the earlier decision to retain the cinematic film.

## Cleanup

Removed the retired cinematic page, frame/video renderers, chapter/index UI, old landing sections, unused dependent modules, their styles, original film source media, 300-frame assets and responsive variants, poster images, superseded visual-review captures and the unused MP4 Git LFS rule. The old `/archive/film` and `/concept/landscape` addresses redirect to the current landing. Current production evidence and the latest visual review remain. Historical media can be recovered from Git history; history was not rewritten. No backend, authentication, scientific-processing or security-control code was removed.

Public assets now occupy approximately 748 kB locally, compared with more than 163 MB of retired frame/video assets alone. This is build asset size, not a claim that every visitor previously downloaded those files.

## Navigation

The workspace previously shared the outer application's Suspense boundary. A slow view download could replace the full shell, removing the controls needed to navigate elsewhere. Each workspace view now has a local Suspense boundary and a keyed recovery boundary. Sidebar/header controls persist while a view downloads; failed downloads expose an explicit reload action and allow other navigation. Entrances start when the view actually mounts. Tests cover delayed route loading, choosing another destination before download completion, and failed chunk recovery.

## Landing interaction

Desktop mouse movement adds small, eased depth shifts to the landscape and individual glass tiles. Tile groups also move gently with scroll for touch devices. The review glass surface uses the established cursor highlight. Pointer work is coalesced per animation frame, uses transform properties, cleans up on route changes, and is disabled for touch pointers and reduced motion. Enabling reduced motion settles the scene; no continuous animation loop was added.

## Checks

Lint, TypeScript, 15 unit/component tests and production build pass. The current suite has 19 passing Chromium tests. Seven tests for the removed film were retired; existing signup, authentication, research, citation, responsive, keyboard and accessibility coverage remains. Three new regression tests cover delayed routing, failed routing and pointer/reduced-motion settling. Raw results: `final-cleanup/playwright.txt`.

`npm audit --audit-level=high` reports zero vulnerabilities. Frontend, backend and security workflows now include `revised-ui`, so this release branch is checked on GitHub rather than silently excluded.

## Security check that remains unresolved

The previous GitHub Security & Supply Chain run failed on four published advisories affecting backend dependency `orjson 3.13.0` (PYSEC-2026-4403 through 4406). PyPI still reports 3.13.0 as the latest release at this check. No patched version is currently available from that source. The dependency audit remains enabled and findings are not suppressed. This cleanup does not certify a clean backend dependency audit or solve the upstream advisories.

Live signed-in research and email delivery retain the account/provider limitations documented in `docs/operations/REVISED_UI_RELEASE.md`. Local authenticated UI tests use explicit fixtures.

## GitHub and production outcome

Application commit `c843d84` is live on `evidenceledger.vercel.app`, deployment `dpl_DayShxnoFAK8wfBDygAKAWHTMpyw` (READY, production). The same Render backend is preserved.

GitHub checks for that application commit:

- [Frontend CI](https://github.com/balledasivavaraprasad-create/EvidenceLedger/actions/runs/50485656348): success.
- [Backend CI](https://github.com/balledasivavaraprasad-create/EvidenceLedger/actions/runs/50485656405): success; Ruff, ty and Compose validation pass; 118 tests passed, one skipped.
- [Security & Supply Chain CI](https://github.com/balledasivavaraprasad-create/EvidenceLedger/actions/runs/50485656452): failure; same four upstream `orjson` advisories. No suppression or check removal.

Production browser verification at 390/856/1440px passed the sample jump and exact source reveal with no overflow, page exceptions or serious/critical axe findings. Guide, methodology and authentication routes rendered; unauthenticated workspace access redirects to sign-in. Google OAuth handoff returned 200 with the correct primary-domain callback. The retired video URL now returns 404. See `final-cleanup/production-browser.json` and production captures. These checks do not certify a live authenticated research execution or email inbox delivery.
