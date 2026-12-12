# EvidenceLedger — Interaction System Specification

**Status:** Unified Direction Specification (Awaiting Approval)  
**Creative Direction:** **THE LIVING FOLIO**  
**Scope:** End-to-end interactive behavior across global systems, Hero Specimen, 8-section journey, mouse/keyboard/touch ergonomics, mobile adaptations, and reduced-motion fallbacks.

---

## 1. Interaction Architecture & Hierarchy

Every interaction in **EvidenceLedger** reinforces a single scientific principle: *hovering, clicking, scrolling, or tapping always reveals deeper provenance—never arbitrary visual noise.*

### Strict 6-Level Visual Priority
1. **Continuous Proof Spine** — Continuous gutter narrative thread linking all 8 chapters.
2. **Interactive Claim-to-Source Specimen** — Primary Hero workbench for tracing a claim.
3. **Kinetic Typography** — Entrance line masks, numeric proxy transitions, and thesis luminance.
4. **Caliper Reticle** — Precision inspection cursor scoped strictly to specimen/chart zones.
5. **Canvas Signal Field** — Subtle, low-contrast atmospheric field behind selected visual areas.
6. **Folio Index (`01–08`)** — Chapter orientation rail and full-viewport navigation overlay.

---

## 2. Global Visual Interactions

### 2.1 Architectural `1px` Drafting Grid & Crosshairs
- **Structure:** Full-container `1px` `--rule-hairline` vertical column guides and horizontal chapter dividers punctuated by `+` drafting crosshairs at key intersections.
- **Behaviour:** Static structural anchor on rest; horizontal chapter dividers draw cleanly left-to-right once on scroll entry. Never interferes with pointer hit-testing (`pointer-events: none`, `aria-hidden="true"`).

### 2.2 2D Canvas Metrology Signal Field (Progressive Enhancement)
- **Placement:** Layered strictly at `z-index: 0` behind the Hero Specimen zone (and optionally behind the Section 5 Pareto header), never behind long-form body copy.
- **Visual Character:** Crisp `1px` coordinate ticks and ultra-faint horizontal prefill/decode cadence pulses in `--rule-hairline` / `--accent-proof` (`6%–10%` max opacity) on `#F6F7F9` vellum.
- **Responsiveness:**
  - Desktop fine-pointer: subtle phase shift / gentle local contrast illumination within a `140px` radius of the pointer (`lerp` smoothed).
  - Lifecycle: paused automatically via `IntersectionObserver` when scrolled out of view and via `document.visibilitychange` when tab is backgrounded.
  - DPR clamped to `Math.min(window.devicePixelRatio, 2)`.
- **Fallback / Mobile:** Completely disabled (`display: none` / skipped mount) on `< 1024px` viewports and under `prefers-reduced-motion: reduce`; the CSS architectural grid remains intact with zero functional loss.

---

## 3. Continuous Proof Spine Behaviour

The **Continuous Proof Spine** is a persistent `1.5px` SVG pathway running down the page's structural gutter (`col 6` / margin rail on desktop; compact `8px` left rail on mobile).

### 3.1 Lifecycle & Geometry
- **Origin:** Begins directly beneath the Hero Specimen's bottom verification port (`01 · Claim`).
- **Chapter Anchors:** As the page renders, anchor port coordinates (`[data-spine-port="chapter-id"]`) are measured via `ResizeObserver` + `useFontsReady` to generate clean orthogonal + chamfered SVG paths connecting each chapter's left/gutter port.
- **Two Layered Paths:**
  - *Guide Track:* Full-height `--rule-hairline` (`1px`) always visible as subtle architectural drafting ink.
  - *Active Spine:* `--accent-proof` (`1.5px`, `75%` opacity) whose `drawSVG` progress advances `0% → 100%` in 1:1 lockstep with vertical scroll (`ScrollTrigger` `scrub: 0.4`).

### 3.2 Chapter Branching & State Feedback
- When the active spine reaches a chapter port:
  - The circular port node fills smoothly (`scale: 0.7 -> 1`) and shifts from `--rule-strong` to `--accent-proof` (or `--accent-verified` at verified source/methodology anchors).
  - A short horizontal branch line (`DrawSVG`, `0.3s`) extends from the spine into that chapter's primary visual specimen (e.g., Waveform origin in Section 2, Paper-to-Silicon top node in Section 3, Table row anchor in Section 4, Pareto origin in Section 5).
- **Restraint Rule:** The spine never crosses over text, never pulses continuously when idle, and never forces scroll-snapping or wheel-hijacking.

---

## 4. Scoped Caliper Reticle Behaviour

Inspired by Utsubo v2's state-aware cursor, adapted strictly for scientific metrology:

- **Activation Scope:** Renders **only** when the pointer enters `[data-caliper-zone]` containers (Hero Claim Specimen, Section 4 Source Microscope, Section 5 Pareto Frontier Canvas) on devices matching `(hover: hover) and (pointer: fine)`.
- **Native Cursor Preservation:** Never replaces or hides the native cursor across navigation links, body paragraphs, buttons, or forms. Inside `[data-caliper-zone]`, the native pointer remains visible (`cursor: pointer` on buttons, `cursor: crosshair` on Canvas plots) while the SVG Caliper tracks smoothly alongside it (`gsap.quickTo()` with `0.14s` lag).
- **Visual Form & States:**
  - *Default inside zone:* Four minimal `8px` SVG corner brackets (`36×36px`) + subtle coordinate readout (`x / y` or `READY`).
  - *Over a specimen span / chart point:* Brackets tighten slightly (`scale: 0.85`), snap toward the target center, and display a concise mono micro-label (`TRACE 01` · `CONDITIONS` · `SOURCE` · `REVIEW` or `INSPECT RUN`).
  - *Outside zone / touch / reduced motion:* Immediately hidden (`autoAlpha: 0`), zero DOM listeners firing when off-zone.

---

## 5. Layered Specimen Stage & Inspection States (Hero)

The Hero Specimen supports **two non-blocking layers of inspection** across mouse, keyboard, and touch:

### 5.1 Layer 1: Quick Trace (4 Dimensions)
Four evidence dimensions—`01 Measurement`, `02 Conditions`, `03 Source`, `04 Review`—are selectable via:
- **Tab Rail (`role="tablist"`):** Supports click, tap (`>= 44×44px`), and keyboard `ArrowLeft` / `ArrowRight` / `Home` / `End`.
- **Inline Excerpt Spans:** Native `<button>` triggers directly inside the illustrative paper quotation (`18.4 ms/tok (2.4×)`, `8× H100 SXM · BF16`, `(Table B, Sec. 4)`, `Audit trail schema`).
- **Evidence Plates (Desktop `md+`):** Clicking or hovering any of the 4 stacked margin plates also activates it.

**State Transition:**
1. Active inline span highlights (`--bg-highlight-tint`, cobalt underline).
2. Measured cubic-bezier SVG proof-thread animates (`DrawSVG` `0.45s`) from the excerpt plate's right anchor port to the matching Evidence Card.
3. Active Evidence Card expands its concise explanatory detail cleanly; on mobile (`< 768px`), the single active panel cross-fades below a vertical SVG tether.

### 5.2 Layer 2: Expandable Source & Extraction Inspection
- **Trigger:** An `"Inspect source view"` control inside the Paper Excerpt footer (paired with a subtle circular SVG progress ring).
- **Accessible Dual Activation:**
  - **Click / Enter / Tap (Primary, Required):** Immediately toggles the expanded state while smoothly animating the radial SVG ring (`0.3s`) as confirmation feedback.
  - **Press-and-Hold (Optional Micro-Delight):** Pressing and holding (`pointerdown` for `450ms`) fills the radial SVG ring progressively before snapping open—never required as the sole access method.
- **Expanded State:** Smoothly transforms the Paper Excerpt view into a **Structured Extraction & Table Coordinate View** showing the illustrative table row (`Table B, Row 6`), extracted schema key-value pairs (`metric`, `unit`, `hardware`, `precision`, `isl_osl`, `batch_policy`, `review_status`), and a clear `"Back to claim excerpt"` button.

---

## 6. Folio Navigation & Archival Index (`01–08`)

### 6.1 Persistent Header & Chapter Sync
- Desktop (`xl+`) displays the live active chapter (`01 · Provenance` → `08 · Access`) alongside a `1px` reading-progress bar.
- Primary CTA embeds a subtle 2D SVG trace icon whose node link animates on hover/focus.

### 6.2 Archival Folio Index Overlay
- **Trigger:** `Index 01–08` button in the header (and mobile menu trigger on `< 768px`).
- **Semantics:** Native modal `<dialog>` opened via `showModal()`, guaranteeing background `inert`, Escape dismissal, backdrop click-outside dismissal, and automatic focus restoration to the trigger button.
- **Contents:** Clean mineral-vellum overlay listing all 8 chapters with outlined `IBM Plex Mono` numerals (`01`–`08`), `Newsreader` titles, 1-line scopes, and active chapter highlight.
- **Action:** Selecting any chapter closes the dialog and smoothly scrolls to the target anchor (`ScrollToPlugin`, `0.75s`, `offsetY: 72`; instant under `prefers-reduced-motion`).

---

## 7. Scroll Choreography Summary (Sections 1–8)

1. **Section 1 (Hero):** Coordinated 7-step entrance timeline -> Proof Spine origin.
2. **Section 2 (The Problem):** Scroll-scrubbed thesis reading luminance + misleading bar-to-waveform regime transition (`bs=1` vs. `bs=64`).
3. **Section 3 (The Process):** Sticky 5-stage dissection (`Research Claim → Reported Measurement → Experimental Conditions → Original Source Evidence → Extraction and Review History`) paired with Paper-to-Silicon 2D SVG layer illumination (unpinned on `< 1024px`).
4. **Section 4 (Traceability):** Dual-pane Source Microscope where clicking structured fields draws an SVG tether to the highlighted vector paper table cell and unfolds the Extraction & Review History drawer.
5. **Section 5 (Comparability):** Clearly labelled illustrative 2D Canvas Pareto Explorer with condition-locking toggles (smoothly tweening Canvas points + dimming incompatible runs) and scoped Caliper crosshair.
6. **Section 6 (Product Experience):** Filterable hairline-ruled Discovery Index preview with expandable inline provenance rows.
7. **Section 7 (Trust & Methodology):** Scrolled thesis luminance + two-column boundary comparison (`What We Verify` vs. `Explicit Boundaries`).
8. **Section 8 (Final CTA):** Continuous Proof Spine terminal anchor + calm colophon invitation.

**No Forced Scrolling:** Standard native browser wheel/touch scrolling is always respected—zero scroll-jacking, zero mandatory full-page snap locks.

---

## 8. Input Modality Matrix (Mouse, Keyboard, Touch)

| Feature | Mouse (Fine Pointer) | Keyboard | Touch (Coarse Pointer) |
|---|---|---|---|
| **Hero Quick Trace** | Hover (`55ms` intent) or click tabs, spans, or plates | `Tab` to tablist; `ArrowLeft/Right/Home/End` to switch; `Enter/Space` on inline spans | Tap `>= 44×44px` tabs or inline spans; hover handlers bypassed |
| **Hero Source Inspection** | Click `"Inspect source view"` or press-and-hold radial button | `Enter/Space` toggles expanded source table view immediately | Tap `"Inspect source view"` toggles expanded view cleanly |
| **Caliper Reticle** | Tracks pointer inside `[data-caliper-zone]` with `quickTo()` | Hidden (`aria-hidden`); focus outlines indicate target instead | Disabled; tapping chart points snaps crosshair & opens inspector |
| **Pareto Explorer (Sec. 5)** | Hover crosshair readout + click point for margin breakdown | Tab through regime filter buttons & accessible data list/points | Tap regime pills (`>= 44px`) & tap plotted point to inspect |
| **Folio Index (`01–08`)** | Click `Index` trigger; click chapter row or backdrop | `Enter/Space` opens `<dialog>`; `Tab` traverses `01–08`; `Esc` closes | Tap `Index` button; tap chapter row or `Close` button |

---

## 9. Mobile & Reduced-Motion Fallbacks

### Mobile (`< 1024px` / Touch)
- Background 2D Canvas Signal Field and Caliper Reticle do not mount.
- Section 3 (*The Process*) renders unpinned vertical stages so touch scrolling feels natural and immediate.
- Proof Spine adapts into a slim `8px` left-margin guide line with chapter indicator ticks.
- Hero Specimen stacks Paper Excerpt above a single active Evidence Card connected by a crisp vertical SVG tether.

### Reduced Motion (`prefers-reduced-motion: reduce`)
- Controlled centrally via `gsap.matchMedia()`.
- All `SplitText` animations, `ScrollTrigger` pinning/scrubbing, `DrawSVG` animations, radial hold fills, and Canvas `requestAnimationFrame` loops are disabled.
- All 8 chapters, Proof Spine paths, waveforms, Pareto points, and Hero Specimen tabs render immediately at `opacity: 1` with instant (`duration: 0`) state transitions on interaction.
