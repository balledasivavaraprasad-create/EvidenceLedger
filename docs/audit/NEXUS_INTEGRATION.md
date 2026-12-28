# Living Folio — Nexus integration

Implemented on `codex/nexus-integration`, based on `codex/landscape-concept` (`326fb71`). Application commit: `1e7f041`.

## Delivered

- Integrated the landscape landing at `/`; retained `/concept/landscape` as an alias and the previous film at `/archive/film`.
- Adapted Nexus's restrained headline reveal, small surface scale, stagger and moving navigation selection using the existing GSAP infrastructure. Route animations clean up on navigation; selection changes overwrite in-flight motion. No additional animation engine or package dependency.
- Matched the workspace and authentication surfaces to the landing's olive, sage and porcelain palette. Self-hosted Bricolage Grotesque headings and Plus Jakarta Sans body text; both OFL licenses included with the font files.
- Replaced the old waveform brand with an original generated folded-ledger mark, optimized to a small WebP. Replaced the header activity glyph with Lucide NotebookPen.
- Added two substantial landing sections and dedicated `/methodology` and `/research-guide` pages: explain what evidence checks establish, and prepare a question with explicit conditions. No invented research statistics or results.
- The question guide hands a private draft through authentication using session storage, never a question in the URL. It does not start a research run. Clipboard confirmation follows actual success; denied storage/clipboard access gives a recoverable message.
- The PICO editor now opens and closes through the existing reversible disclosure system, preserving manual edits and the existing submission contract.
- Retained the nearby citation reveal, pinned landscape sequence, touch interactions, command palette, drawer and shared-control motion. Reading text remains stable.
- Fixed memory fallback-label contrast and selected sidebar hover contrast. Reduced-motion changes settle the review panel and selection surface immediately.
- The legacy film now publishes measured ScrollTrigger progress directly to its subscribers rather than through an intermediate proxy tween. Its scroll regression and decode-settling tests pass.

## Reference and integrations

Reference inspected and run locally: [Nexus](https://github.com/balledasivavaraprasad-create/Nexus---Where-Intelligence-Meets-Balance), commit `e4db30f`. Its visual/motion concepts were adapted; its dashboard content, fabricated metrics and Motion dependency were not copied.

Actual symbol integration: [Lucide NotebookPen](https://lucide.dev/icons/notebook-pen), under the existing package's [ISC license](https://lucide.dev/license). Existing vendor components remain in use. The review glass stack and new navigation surface are custom GSAP/CSS implementations, not claimed as official components from the nine resource libraries. No paid component or new dependency was introduced.

## Verification

- `npm run lint`: passed.
- `npm run typecheck`: passed.
- `npm run test`: 15 tests, 6 files passed.
- `npm run build`: passed. Existing main chunk warning remains (554.18 kB raw / 182.08 kB gzip).
- `npm run test:e2e`: 23 Chromium tests passed. Includes sign-in/2FA, research execution, condition comparison, chapter navigation, sample reveal, rapid repeated interactions, keyboard/IME, reduced motion, private draft handoff, PICO edit preservation and payload.
- Additional rendered route sweep at 390px: dashboard, projects, history, memory, settings, security, profile, search, evidence, guide and methodology. No horizontal overflow or serious/critical axe violations in the checked states. Dashboard/landing/methodology captures also cover 856px and 1440px.
- Authenticated screenshots and recordings use the explicit E2E API fixtures, not a live user's research. No backend files or API contracts changed.

Raw evidence: [browser results](nexus-integration/playwright.txt), [route accessibility](nexus-integration/route-accessibility.txt).

## Visual and motion evidence

Prior workspace: [desktop](interaction-engineering/workspace-1440.png), [mobile](interaction-engineering/workspace-390.png).

Current screenshots:

| Screen | Desktop | Tablet | Phone |
|---|---|---|---|
| Workspace | [1440](nexus-integration/dashboard-1440.png) | [856](nexus-integration/dashboard-856.png) | [390](nexus-integration/dashboard-390.png) |
| Landing | [1440](nexus-integration/landing-1440.png) | [856](nexus-integration/landing-856.png) | [390](nexus-integration/landing-390.png) |
| Methodology | [1440](nexus-integration/methodology-1440.png) | [856](nexus-integration/methodology-856.png) | [390](nexus-integration/methodology-390.png) |
| Research guide | [1440](nexus-integration/research-guide-1440.png) | — | [390](nexus-integration/research-guide-390.png) |

Motion recordings: [desktop](nexus-integration/interaction-1440.webm), [phone viewport](nexus-integration/interaction-390.webm). They show the sample jump/source reveal, review selection, guide and dashboard disclosure. Captured in desktop Chromium with viewport emulation.

## Performance and limitations

Production build served locally, one fresh context followed by a warm navigation, sampled after 1.8 seconds: cold DOMContentLoaded **305 ms**, load **308 ms**, resource transfer **745,319 bytes**; warm DOMContentLoaded/load **13 ms**, resource transfer **4,870 bytes**. See [raw measurements](nexus-integration/local-performance.json). These are local smoke measurements, not field performance, full-page scroll asset totals or comparable before/after benchmarks. No claim of a measured speedup is made. The root landscape does not use the legacy 300-frame film loader.

Physical-phone frame pacing, Safari and Firefox remain unverified. Automated accessibility checks do not replace a full screen-reader review. The local browser results verify frontend behavior with controlled fixtures; they do not certify the deployed backend or an actual research run. Main and production remain unchanged; this branch is for preview review.

## Preview smoke check

Vercel preview `dpl_FycASXWy3DmG6Zk4YZTJ3TsNhKTP` is READY at application commit `1e7f041`. A fresh unauthenticated Chromium context opened the share link, followed the sample and revealed its source, then loaded the guide, methodology and sign-in. No Vercel login was required; no page exceptions or horizontal overflow were observed. [Live check](nexus-integration/live-preview.json), [live phone source reveal](nexus-integration/live-preview-sample-390.png). Navigation was verified at document commit plus rendered heading readiness; a prior DOMContentLoaded wait on sign-in timed out and was retried successfully.

Production alias was separately verified to remain on `dpl_J5m1AiJvNDaV494osP7GSdFzHSVC`, main commit `59f0ebb`. No production promotion or merge performed.
