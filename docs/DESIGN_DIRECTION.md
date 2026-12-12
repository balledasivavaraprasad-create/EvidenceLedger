# EvidenceLedger — Final Design Direction & Visual Specification

**Status:** Unified Direction Specification (Awaiting Approval)  
**Creative Direction:** **THE LIVING FOLIO** *(Synthesizing The Metrology Folio visual identity with The Continuous Proof Spine, The Architectural Folio, and The Layered Specimen Stage)*  
**Product Focus:** Verifiable ML research results platform — initial domain: LLM inference efficiency

---

## 1. Core Identity & Unified Architecture

**The Living Folio** evolves *The Metrology Folio* from a collection of well-typeset sections into **one continuous research investigation**. Every visual device serves scientific traceability, experimental comparability, and calm technical reading.

### Preserved Visual Foundations
- **Light Archival Surfaces (No Theme Switching):** Cool mineral vellum canvas (`#F6F7F9`), crisp white paper specimens (`#FFFFFF`), recessed calibration bands (`#ECEFF4`), and subtle selection tint (`#EEF3FF`).
- **Swiss Editorial Grid & Ink:** Deep slate-obsidian ink (`#0E141B`), secondary slate (`#434E5E`), annotation slate (`#647285`), and `1px` structural grid rules (`#D7DEE7`).
- **Typography:** `Newsreader` (optical editorial serif), `IBM Plex Sans` (interface & body), and `IBM Plex Mono` (`tabular-nums` telemetry, hardware regimes, and coordinates).
- **Accents:** Blueprint cobalt (`#1649FF`) for active proof threads and primary actions; oxide jade (`#0B7A56`) for verified source anchors; calibrated amber (`#B45309`) for mismatched or undisclosed conditions.

### Three-Concept Integration Responsibilities
1. **Core Identity — *The Continuous Proof Spine* (from Concept 2):**  
   A restrained, continuous `1.5px` SVG Verification Spine running through the structural gutter of the entire landing page. Originating at the Hero's Claim-to-Source Specimen, it draws downward as the researcher scrolls—branching orthogonal tethers into each chapter's research artifacts so the page reads as a single connected investigation.
2. **Visual Foundation — *The Architectural Folio* (from Concept 1):**  
   Edge-to-edge `1px` architectural grid lines and delicate `+` drafting crosshairs framing key viewports; a subtle, progressive-enhancement **2D Canvas Metrology Signal Field** behind selected visual zones; and a precision **SVG Caliper Reticle** scoped exclusively inside interactive specimens and charts.
3. **Interactive Experience — *The Layered Specimen Stage* (from Concept 3):**  
   A multi-depth Hero Specimen supporting hover previews, click-to-inspect, keyboard navigation, mobile tap interaction, and an expandable paper-and-source table inspection view (with radial SVG feedback where helpful—never requiring press-and-hold as the only path), paired with an **Archival Folio Index (`01–08`)** overlay.

### Hierarchy of Interactions
To keep the interface calm and authoritative, interactions follow a strict visual priority (never firing simultaneously):
1. **Continuous Proof Spine** — Signature visual identity.
2. **Interactive Claim-to-Source Specimen** — Primary interactive focus.
3. **Kinetic Typography** — Primary motion language.
4. **Caliper Reticle** — Scoped precision inspection tool.
5. **Canvas Signal Field** — Whisper-quiet background atmosphere.
6. **Folio Index** — Structural navigation & chapter orientation.

### Explicit Anti-Patterns
- No dark/light theme switcher.
- No global custom cursor replacing the native OS cursor across prose, forms, or navigation.
- No forced 3D scenes, WebGL gimmickry, or decorative video gates (`ENTER` / audio splash screens).
- No generic SaaS card grids, glowing neon gradients, or glassmorphic blurs over data.
- No arbitrary leaderboards ranking incompatible runs together.
- No implication that cryptographic hashes prove scientific correctness.

---

## 2. Design Tokens

All tokens live in `src/index.css` (`:root` and Tailwind v4 `@theme`) so Landing, Auth, and Research Dashboard share one cohesive design system.

### 2.1 Color Tokens

| CSS Variable | Hex / Value | Contrast / Role | Usage |
|---|---|---|---|
| `--bg-folio` | `#F6F7F9` | Primary canvas (60%) | Page background, sticky header scrim |
| `--bg-specimen` | `#FFFFFF` | Elevated paper plane (30%) | Specimen frames, source facsimiles, explorer workspace |
| `--bg-recessed` | `#ECEFF4` | Recessed calibration band | Axis tracks, equation blocks, table headers |
| `--bg-highlight-tint` | `#EEF3FF` | Subtle selection wash | Active specimen span, highlighted table cell |
| `--ink-primary` | `#0E141B` | Primary ink (`15.8:1` on folio) | Display headlines, body copy, primary metrics |
| `--ink-secondary` | `#434E5E` | Secondary ink (`7.8:1` on folio) | Subcopy, prose, axis titles, captions |
| `--ink-tertiary` | `#647285` | Annotation ink (`4.6:1` on white) | Margin metadata, timestamps, drafting coordinates |
| `--rule-hairline` | `#D7DEE7` | Structural grid rules | Edge-to-edge architectural lines, `1px` dividers |
| `--rule-strong` | `#B8C3D1` | Interactive borders | Default button strokes, crosshair ticks, dormant threads |
| `--accent-proof` | `#1649FF` | Blueprint cobalt (10%) | Active Proof Spine, proof-threads, primary CTAs, focus rings |
| `--accent-proof-hover` | `#0F37CC` | Cobalt hover state | Primary button hover, active interactive node |
| `--accent-verified` | `#0B7A56` | Oxide jade (`5.1:1` on white) | Verified source anchor markers, matched-regime badges |
| `--accent-caution` | `#B45309` | Calibrated amber (`4.9:1` on white) | Condition-mismatch warnings, undisclosed parameter flags |
| `--accent-mismatch-bg` | `rgba(254, 243, 199, 0.45)` | Subtle amber wash | Highlighting incompatible experimental conditions |

### 2.2 Spacing, Radius & Elevation Tokens

| Token | Value | Usage |
|---|---|---|
| `--space-gutter` | `clamp(1.25rem, 4vw, 3.5rem)` | Outer horizontal page margins |
| `--space-section` | `clamp(4.5rem, 9vw, 8.5rem)` | Vertical cadence between chapters |
| `--container-max` | `1320px` | Max width of the 12-column Swiss folio grid |
| `--radius-sharp` | `2px` | Specimen plates, metadata tags, table cells |
| `--radius-control` | `4px` | Buttons, tabs, inspector drawers |
| `--radius-pill` | `9999px` | Compact regime chips and orbital index rings |
| `--shadow-specimen` | `0 1px 2px rgba(14, 20, 27, 0.04)` | Minimal paper separation |
| `--shadow-drawer` | `0 12px 32px rgba(14, 20, 27, 0.08)` | Reserved for overlay inspection panels and Folio Index |

### 2.3 Z-Index Scale

| Token | Value | Layer |
|---|---|---|
| `--z-field` | `0` | Progressive-enhancement 2D Canvas Signal Field & architectural grid rules |
| `--z-base` | `1` | Document flow, SVG Proof Spine & proof-thread routing |
| `--z-canvas` | `2` | Interactive data canvases, SVG axes, specimen controls |
| `--z-caliper` | `15` | Scoped SVG Caliper Reticle inside active specimen/chart zones |
| `--z-sticky` | `20` | Sticky chapter rails & pinned dissection stage |
| `--z-header` | `40` | Fixed architectural navigation bar |
| `--z-drawer` | `50` | Archival Folio Index overlay (`01–08`) & inspection drawers |

---

## 3. Typography & Architectural Grid

### 3.1 Font Stack
- **Display & Thesis:** `'Newsreader', Georgia, serif` (variable optical size `6..72`, weights `400`, `500`, italic `400`)
- **Interface & Body:** `'IBM Plex Sans', system-ui, sans-serif` (weights `400`, `500`, `600`)
- **Telemetry & Provenance:** `'IBM Plex Mono', ui-monospace, monospace` (weights `400`, `500`)

### 3.2 Fluid Type Scale

| Role | Family | Size | Line Height | Tracking | Notes |
|---|---|---|---|---|---|
| Hero Headline (`h1`) | `Newsreader` | `clamp(2.35rem, 4.05vw, 3.85rem)` | `1.06` | `-0.025em` | Sentence case, crisp line breaks |
| Chapter Title (`h2`) | `Newsreader` | `clamp(1.85rem, 3.1vw, 2.75rem)` | `1.12` | `-0.02em` | Clear editorial hierarchy |
| Outlined Index Numeral | `IBM Plex Mono` | `clamp(1.5rem, 2.5vw, 2.25rem)` | `1.0` | `-0.02em` | Hollow stroke (`-webkit-text-stroke`) in Folio Index |
| Sub-section (`h3`) | `IBM Plex Sans` | `1.25rem` (`20px`) | `1.3` | `-0.01em` | Weight `500` |
| Body Editorial | `IBM Plex Sans` | `1.0625rem` (`17px`) | `1.62` | `0` | Constrained to `max-width: 62ch` |
| UI Control / Nav | `IBM Plex Sans` | `0.875rem` (`14px`) | `1.4` | `0` | Weight `500` |
| Telemetry / Metric | `IBM Plex Mono` | `0.875rem–0.95rem` | `1.4` | `0` | `font-variant-numeric: tabular-nums` |
| Micro Coordinate | `IBM Plex Mono` | `0.75rem` (`12px`) | `1.35` | `0.02em` | Axis ticks, drafting marks, timestamps |

### 3.3 Architectural Drafting Grid
- **Edge-to-Edge Drafting Lines:** Subtle `1px` vertical rails and horizontal chapter horizon rules extend across the viewport container, punctuated by `+` registration crosshairs at key column intersections (`aria-hidden="true"`).
- **12-Column Swiss Folio Grid (`>= 1024px`):**
  - Left editorial column (`cols 1–5`) carries thesis prose and chapter anchors.
  - Structural gutter (`col 6` or dedicated SVG spine track) hosts the **Continuous Proof Spine** and horizontal proof-thread bridges.
  - Right interactive zone (`cols 6–12` or `7–12`) hosts specimens, waveforms, schematics, and canvases.

---

## 4. Navigation & Archival Folio Index (`01–08`)

- **Fixed Architectural Header (`64px`):**
  - **Left:** Geometric SVG Ledger Mark + `EvidenceLedger` wordmark.
  - **Center (`xl+`):** Scroll-synced Chapter Indicator (`01 · Provenance` → `08 · Access`) with a `1px` cobalt reading-progress rule.
  - **Right:** Direct anchor links (`Process`, `Traceability`, `Comparability`, `Methodology`), subtle `Sign in`, primary `Explore Ledger` button (with micro-animated 2D SVG trace glyph on hover/focus), and **Folio Index trigger** (`Index 01–08` inside a restrained circular/pill orbital ring).
- **Archival Folio Index Overlay (`<dialog>`):**
  - Clicking `Index` (or the mobile menu button) opens a clean mineral-vellum full-viewport index inspired by Karman's numbered directory and Oaksun's spatial clarity.
  - Displays all **8 chapters (`01`–`08`)** with outlined `IBM Plex Mono` numerals, `Newsreader` chapter titles, concise 1-line descriptions, and active reading-position indicator.
  - Selecting a chapter closes the modal cleanly and scrolls smoothly via `ScrollToPlugin` (instant under `prefers-reduced-motion`).

---

## 5. Final Hero Content & Layered Specimen Stage

### 5.1 Composition & Copy
- **Headline (`h1`):** `Research you can trace. Results you can compare.`
- **Subcopy:** `EvidenceLedger turns published LLM inference benchmarks into structured, verifiable records—linking every reported number back to its experimental conditions, original paper evidence, and review history.`
- **Actions:** `Explore the Ledger` (primary cobalt button) · `Inspect how verification works` (secondary hairline button).
- **Grounding Note:** `Initial focus: LLM inference efficiency · Illustrative example — not a real paper quotation or verified experimental result.`
- **Atmospheric Backdrop (Desktop Fine-Pointer Progressive Enhancement):** A whisper-quiet 2D `<canvas>` **Metrology Signal Field** sits behind the specimen zone at `z-index: 0`, rendering subtle coordinate registration ticks and gentle prefill/decode cadence waves (`~7%` ink opacity) that react delicately to pointer proximity without competing with foreground typography.

### 5.2 Layered Claim-to-Source Specimen
- **Scientific Honesty Disclaimer (Always Visible):**  
  `Illustrative example — not a real paper quotation or verified experimental result.`
- **Interactive Layer 1 — Quick Trace (4 Dimensions):**  
  Four keyboard-accessible `role="tab"` triggers (`01 Measurement`, `02 Conditions`, `03 Source`, `04 Review`) paired with inline highlighted spans inside the neutral illustrative excerpt:
  > *"In an illustrative serving configuration, speculative decoding reports `18.4 ms/tok (2.4×)` median inter-token latency on `8× H100 SXM · BF16` under matched decoding constraints `(Table B, Sec. 4)`."*
  Selecting via hover, click, tap, or arrow keys animates the cubic-bezier SVG proof-thread across the gutter to the corresponding Evidence Card.
- **Interactive Layer 2 — Expandable Source & Extraction Inspection:**  
  An `"Inspect source view"` control (supporting direct click/tap AND optional radial SVG progress feedback) expands the Paper Excerpt Plate smoothly into a **Structured Cell & Coordinate Facsimile** showing how `Table B, Row 6` maps directly to extracted schema fields (`metric`, `unit`, `hardware`, `precision`, `isl_osl`, `batch_policy`, `review_status`).
- **Scoped Caliper Reticle:**  
  On desktop fine pointers inside the specimen workspace, a subtle SVG Caliper Reticle (`TRACE 01`–`04`) tracks the cursor (`gsap.quickTo()`) and snaps gently when hovering trace spans—vanishing cleanly outside interactive specimens.

---

## 6. Exact 8-Section Landing Page Structure

Unified by the **Continuous Proof Spine** running down the page gutter from Section 1 to Section 8:

1. **01 · Hero — Introduce EvidenceLedger**  
   Asymmetric editorial thesis + Architectural drafting grid + subtle 2D Canvas Signal Field + Layered Claim-to-Source Specimen (Quick Trace + Expandable Source View) where the Proof Spine originates.
2. **02 · The Problem — Why an Isolated Performance Number Can Mislead**  
   Scroll-scrubbed thesis reading luminance + restrained 2D **Prefill vs. Decode Waveform & Regime Drift** showing how a single `tok/s` headline obscures batch size (`bs=1` vs. `bs=64`), `ISL/OSL`, quantization, and KV-cache memory pressure.
3. **03 · The Process — How Research Becomes Structured Evidence**  
   The exact 5-stage pipeline—**`Research Claim → Reported Measurement → Experimental Conditions → Original Source Evidence → Extraction and Review History`**—presented with sticky editorial plates (desktop) / linear cards (mobile) and a **Paper-to-Silicon 2D SVG architectural diagram** connecting paper prose down to compute FLOPs and HBM bandwidth.
4. **04 · Traceability — Inspect the Original Source Behind a Result**  
   Interactive **Source Microscope**: dual-pane structured extraction record beside a stylized vector paper facsimile (`Table B`, footnotes, caption). Selecting any field draws an SVG tether across the Proof Spine to the exact table bounding box and reveals the **Extraction & Review History** log.
5. **05 · Comparability — Understand When Experimental Results Can Be Compared**  
   Clearly labelled **`ILLUSTRATIVE BENCHMARK DATA — Synthetic regime curves for methodology demonstration; not verified published runs.`** High-DPI 2D Canvas Pareto Explorer (`TTFT`/`TPOT` vs. `tok/s/GPU`) with scoped SVG Caliper Crosshair (`gsap.quickTo()`), condition-locking filters (`Short Chat` vs. `Long Context`, `BF16`/`FP8`/`INT4`), and explicit dimming of mismatched regimes rather than an arbitrary leaderboard.
6. **06 · Product Experience — Preview Paper Exploration & Result Discovery**  
   Tactile hairline-ruled **Discovery Index Preview** with condition filters (`Model Family`, `Precision`, `Hardware`, `Completeness`) and expandable inline provenance strips demonstrating calm, dense research UX.
7. **07 · Trust & Methodology — Verification Boundaries**  
   Two-column editorial manifesto (`What We Verify` vs. `Explicit Boundaries`) stating clearly that EvidenceLedger audits extraction fidelity, disclosed conditions, and missing-parameter flags—without claiming cryptographic or automated proof of scientific truth.
8. **08 · Final CTA — Invite Researchers to Explore EvidenceLedger**  
   The Continuous Proof Spine terminates cleanly at a calibrated anchor node above the closing `Newsreader` colophon (*"Built for researchers who check the footnote."*), primary `Explore the Ledger` / `Request Access` CTAs, and archival footer links.

---

## 7. Visual Component Inventory

| Category | Component | Responsibility |
|---|---|---|
| **Global / Nav** | `EditorialHeader` | Fixed `64px` bar, SVG mark, chapter sync, micro-animated CTA, Index trigger |
| **Global / Nav** | `FolioIndexDialog` | Full-viewport `01–08` Archival Folio Index `<dialog>` overlay |
| **Global / Spine** | `ContinuousProofSpine` | Full-page gutter SVG Verification Spine + chapter branch nodes |
| **Global / Grid** | `FolioContainer`, `FolioGrid`, `DraftingCrosshair` | Edge-to-edge `1px` architectural grid lines & `+` registration ticks |
| **Global / Cursor** | `CaliperReticle` | Scoped desktop fine-pointer SVG caliper (`gsap.quickTo()`) |
| **Hero** | `HeroSection` | Asymmetric thesis + Canvas Signal Field + Layered Specimen Stage |
| **Hero Visuals** | `MetrologySignalCanvas` | Progressive-enhancement 2D Canvas atmospheric grid/cadence field |
| **Hero Visuals** | `ClaimSpecimen` & `RadialInspectButton` | 4-tab Quick Trace + expandable Source/Table inspection layer |
| **Section 2** | `PrefillDecodeWaveform` | Restrained 2D SVG/Canvas prefill-decode trace & regime drift visual |
| **Section 3** | `ProcessSection` & `PaperToSiliconDiagram` | 5-stage sticky dissection + Paper-to-Silicon 2D SVG schematic |
| **Section 4** | `SourceMicroscope` | Dual-pane structured record + vector paper facsimile + review log |
| **Section 5** | `ParetoFrontierCanvas` | Illustrative 2D Canvas Pareto explorer + condition lock + caliper |
| **Section 6** | `DiscoveryLedgerPreview` | Interactive hairline-ruled discovery index preview |
| **Section 7–8** | `VerificationBoundaries`, `FinalCtaSection`, `ColophonFooter` | Methodology boundaries, Proof Spine termination, closing invitation |
| **UI Primitives** | `Button`, `ConditionBadge`, `HairlineRule`, `DrawerPanel` | Sharp-edged editorial controls with `:focus-visible` outlines |

---

## 8. Responsive & Accessibility Commitments

- **Touch-First Mobile (`< 768px`):** No horizontal scrolling, no desktop pinning, no background Canvas Signal Field (`display: none`), no pointer Caliper Reticle; all tabs and triggers maintain `>= 44×44px` tap targets.
- **Tablet (`768px–1023px`):** 8-column Swiss grid; Hero Specimen keeps side-by-side SVG proof-thread routing where width permits; Section 3 unpins into sequential animated blocks.
- **Keyboard & Screen Readers:** All interactive specimen spans, tabs (`role="tablist"` + Arrow/Home/End support), and source fields are native `<button>` elements. Decorative grid hairlines, Proof Spine `<svg>`, and Caliper Reticle carry `aria-hidden="true"`. Canvas plots expose live status summaries (`aria-live="polite"`) and accessible HTML table equivalents.
- **Reduced Motion:** `prefers-reduced-motion: reduce` disables Canvas animation loops, pinning, scrubbing, `SplitText` motion, and Caliper lag—rendering every section and SVG path immediately in its crisp, readable final state.
