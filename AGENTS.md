# EvidenceLedger project guidance

## Start here

- Inspect the current branch, working tree, remotes and recent commits before editing. Preserve existing work. Never reset or force-push to clean up a checkout.
- Read `README.md`, `docs/DESIGN_DIRECTION.md`, `docs/MOTION_SYSTEM.md`, `docs/INTERACTION_SYSTEM.md`, and the relevant source before changing a screen. The design documents include proposals. Check the implementation before treating a concept as shipped.
- Use `docs/frontend/` for routing and API context, `docs/architecture/` and `docs/security/` for backend boundaries, and `docs/audit/RELEASE_BLOCKERS.md` plus `docs/evaluation/FINAL_ACCEPTANCE_REPORT.md` for release history. Verify current status against code and CI.

## Product and design

- EvidenceLedger is a scientific research instrument. Keep the question, findings, source passages and limitations easy to find. Personal memory is never scientific evidence.
- Follow the Living Folio direction with clear hierarchy, restrained materials and purposeful motion. Keep the existing React, TypeScript, Vite, Tailwind and GSAP stack. Inspect `src/index.css`, `src/motion/`, and the affected components before adding tokens or effects.
- Respect reduced motion, keyboard navigation, visible focus, responsive layouts and scientific uncertainty. Use real backend events for progress. Never invent data or expose hidden model reasoning.
- Evaluate Bit's feedback against the rendered experience, accessibility, performance and API contracts. Await the user's implementation direction before a redesign. Do not add controls for unimplemented features.

## Engineering boundaries

- Keep the FastAPI backend, MongoDB-backed runs and checkpoints, provider adapters, rights-aware retrieval, claim verification and governed memory intact. Change backend contracts only when justified. Keep security controls and owner isolation in place.
- The hosted setup targets Vercel Hobby and one Render Free service with a 512 MB limit, plus free-tier external services. Avoid new paid infrastructure or heavy dependencies. Hosted untrusted document uploads must remain fail-closed when scanning is unavailable.
- Keep the server-side staging allowlist and restricted registration. Do not change access restrictions, merge into `main`, or trigger production deployment without explicit approval. Prefer previews for visual review.
- Do not print secrets or commit environment files. Use the checked-in templates for configuration names.

## Verification and delivery

- For frontend changes run `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build` and relevant `npm run test:e2e` checks. Inspect the diff.
- For backend or contract changes run the relevant tests and `uv run ruff check .`, `uv run ty check`, `uv run pytest -q` from `backend/`.
- Inspect rendered screens at desktop, tablet and mobile widths. Check focus, reduced motion, console errors and overflow. Capture screenshots for visual review and label mocked data.
- Use a dedicated branch for substantial changes. Commit coherent validated work and push without force to the appropriate branch. Do not commit or deploy a redesign before the user's review direction.
