# Revised UI production release — 19 December 2026

Branch: `revised-ui`, based on the complete `codex/nexus-integration` implementation. Includes the landscape landing, workspace, authentication, methodology and research guide, shared interaction system, generated brand and existing backend.

## Existing infrastructure

- Frontend project: `prj_mfBQxKYQZ5afn1WDKD2moaMFygKx`; primary domain `evidenceledger.vercel.app`.
- API: existing Render service `srv-dch2kpivcj2c739mj92g`, `https://evidenceledger-api.onrender.com`.
- Render's backend source matches this branch's backend. Its deployed backend commit is `59f0ebb`; no backend change or restart is required to serve the revised frontend.
- Production and preview public `VITE_API_BASE_URL` explicitly point to the existing Render origin. No secrets belong in this Vite variable.
- Render CORS permits the primary domain. It does not permit arbitrary preview domains; this caused the earlier preview browser's API connection failures. Credentials, CSRF, RBAC and origin restrictions are preserved.

## Verified before deployment

Actual Chromium requests from the primary origin: liveness/readiness/capabilities/CSRF return 200; readiness reports connected MongoDB. Unauthenticated profile, projects, research runs, watchlists and memory return the expected 401, with working browser CORS. See `docs/audit/revised-ui/live-api-before.json`.

Backend integration suite: 13 passed, excluding the separately configured real-MongoDB test. Frontend tests include authenticated workflows with explicit fixtures; those tests do not prove live account access or external scientific-provider health.

## Known limitations requiring account/provider access

- No live researcher credentials are available. Live sign-in, 2FA completion and an actual research execution cannot be certified by fixture-based tests.
- Google OAuth is configured according to the backend capabilities endpoint; completion requires the account owner's Google interaction.
- SMTP is absent, but Render has Resend HTTPS email configured. The older capabilities endpoint reports SMTP only; it must not be interpreted as overall email readiness. Historical Render logs show Resend sandbox sender rejection (403 on 17 December). Current end-to-end inbox delivery is unverified. A verified Resend sender/domain or working SMTP credentials may be needed for general-public registration and recovery.
- The free Render service may cold-start. Physical-device frame pacing and full screen-reader behavior remain unverified.

## Cleanup

The retained film route now loads lazily, removing the previous cinematic implementation from the startup application bundle. Source-reference inspection found no orphan TypeScript/CSS modules. Film assets still serve `/archive/film`; deleting them would break that retained route, so they are preserved. Local generated duplicate recordings were already removed. No backend, security, research or active route files are removed merely because they are old.

## Rollback

The previous primary deployment is `dpl_J5m1AiJvNDaV494osP7GSdFzHSVC` at `59f0ebb`. Retain this deployment for rollback. Main is not merged as part of this branch release.

## Production result

Deployment `dpl_8pnCgSXTaSWYEUJ22rNSsySHHAXD` is READY, target production, source branch `revised-ui` at `bb6e275`. Vercel assigned `evidenceledger.vercel.app` successfully.

Post-deployment Chromium checks at 390, 856 and 1440px passed the landing sample jump and source reveal with no overflow, page exceptions or serious/critical axe findings. Methodology, guide, sign-in, sign-up and recovery render; protected `/app` redirects to sign-in. Google OAuth start returns 200, points to `accounts.google.com`, and uses the correct primary-domain callback `/auth/oauth/callback`. This checks the handoff, not completion of a Google account login.

Live API/CSRF/readiness checks were repeated successfully after deployment, with MongoDB connected and unauthenticated protected endpoints returning expected 401. Evidence is in `docs/audit/revised-ui/production-browser.json`, `live-api-after.json` and the production screenshots. Final frontend suite: 23 browser tests passed; lint, typecheck, 15 unit tests and production build passed. Final backend integration suite: 13 passed.

Post-deployment cleanup review retained the referenced archive assets and rollback deployment. No orphan source modules were found. The old film is excluded from the startup bundle through lazy loading (main bundle 478.50 kB raw / 160.69 kB gzip, previously 554.18 / 182.08). There are no uncommitted application changes.

## Final cleanup update

The subsequent approved cleanup retires the previously retained film and its media. The archive addresses now redirect to the current landing. Current deployed application commit is `c843d84`; see `docs/audit/FINAL_CLEANUP.md` for navigation fixes, atmosphere interaction, removals and GitHub check results. This supersedes the earlier film-retention decision above.
