# EvidenceLedger — Unified Design System (`docs/frontend/DESIGN_SYSTEM.md`)

> Derived directly from [src/index.css](file:///Users/siva/Documents/EvidenceLedger/src/index.css) and [DESIGN_DIRECTION.md](file:///Users/siva/Documents/EvidenceLedger/docs/DESIGN_DIRECTION.md) so the cinematic landing experience, authentication flows, and authenticated research workspace share one cohesive visual identity.

---

## 1. Surface & Color Polarity
- **Architectural Obsidian Shell & Auth Backdrop:**
  - `--bg-obsidian`: `#080B12` (root obsidian backdrop, auth atmosphere)
  - `--bg-obsidian-surface`: `#101624` (elevated dark containers & liquid glass plates)
  - `--bg-blueprint`: `#0D131F` (secondary technical band)
- **Mineral Paper & Research Surfaces (Dense Scientific Reading):**
  - `--bg-paper`: `#EFECE6` (archival warm sheet)
  - `--bg-paper-surface`: `#F7F5F0`
  - `--bg-alabaster`: `#F7F8FA` (crisp high-readability dashboard canvas matching landing Chapter 06)
- **Accents & Scientific Status Semantics:**
  - `--accent-cobalt`: `#2563EB` / `--accent-cobalt-glow`: `#60A5FA` — primary actions, active proof threads, focus outlines
  - `--accent-jade`: `#0E8A61` — verified citations, `schema_checked` / `curator_reviewed`, compatible execution regimes
  - `--accent-amber`: `#C26A0A` — `flagged` missing parameters (`warmup_iters_undisclosed`), incompatible conditions, pending verification
  - Danger / Retraction / Auth rejection: `#DC2626` (high-contrast crimson paired with explicit alert icon and text — never color alone)

---

## 2. Typography & Tabular Precision
- **Display & UI Sans:** `"Inter", system-ui, -apple-system, sans-serif` (`-0.025em` tracking on headings, tight editorial scale `clamp(...)`).
- **Telemetry, Coordinates, & Code:** `"JetBrains Mono", ui-monospace, monospace` with `.tabular-nums` (`font-variant-numeric: tabular-nums`) mandatory on all latencies (`ms/tok`), throughput numbers, percentages, badges, and OTP/recovery displays.

---

## 3. Signature Material & Motion Grammar
- **Liquid Glass (Dark & Alabaster Surfaces):** Reuses `.liquid-glass-sheer-dark`, `.liquid-glass-deep-obsidian`, `.liquid-glass-light-vellum`, and `.liquid-glass-pill` from `src/index.css` with restrained specular borders (`::before` mask).
- **GSAP Choreography Rules (`src/motion/workspaceMotion.ts`):**
  1. **Route & View Transitions:** Subtle compositor-only vertical settle (`y: 14 -> 0`, `autoAlpha: 0 -> 1`, `0.42s`, `power3.out`, `clearProps: "transform"`).
  2. **Segmented Stagger Reveals:** Auth checklists, search result cards, PICO cards, and workflow stages enter cleanly with `stagger: 0.05` inside `useGSAP({ scope })`.
  3. **Precision Micro-Interactions:** Subtle `gsap.quickTo` magnetic response on primary CTAs (`pointer: fine` only) and `DrawSVG` stroke reveal on SVG trace marks & verification badges.
  4. **Accessibility Contract:** Every GSAP animation checks `(prefers-reduced-motion: reduce)` via `gsap.matchMedia()`. Under reduced motion, all final states render immediately at full contrast (`opacity: 1`).
