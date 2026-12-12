# EvidenceLedger — Hero & Opening Narrative Redesign Proposal

**Status:** Creative Redesign Proposal (Awaiting Approval — No Code Modified)  
**Identity Preserved:** *The Living Folio* (Light mineral vellum `#F6F7F9`, `Newsreader` + `IBM Plex Sans` + `IBM Plex Mono`, blueprint cobalt `#1649FF`, oxide jade `#0B7A56`, 2D SVG/Canvas/GSAP, strict scientific honesty)

---

## 1. Critical Inspection of the Current Implementation

Inspecting our rendered Hero and Section 2 live in Chrome (`1440×900`, `834×1194`, `375×812`) alongside our four Awwwards references (**Oaksun Studio**, **MindMarket**, **The Space that Makes Us Human / Karman**, and **Utsubo v2**) exposes exactly why the current build still reads as a clean SaaS landing page rather than an exceptional interactive publication:

### 1.1 The Box-Inside-a-Box Containment Problem
- **Hero Specimen:** An outer bordered container wraps a bordered tab row, which wraps a bordered excerpt box and four stacked bordered evidence cards, which wrap bordered buttons. Four nested rectangular borders turn an interactive research proof into a **dashboard widget**.
- **Section 2 (*The Problem*):** An outer bordered container wraps 3 regime buttons, 4 rectangular KPI stat tiles (`38 ms`, `14.2 ms`, `70 tok/s`, `2.1 GB`), a bordered progress-bar box, and a bordered SVG chart box. Visually, it reads like a SaaS analytics panel.

### 1.2 Repetitive 5-Column / 7-Column SaaS Template Symmetry
- Both the Hero and Section 2 use the exact same `lg:col-span-5` (text left) + `lg:col-span-7` (boxed widget right) grid split. Repeating a symmetric two-column split across consecutive sections creates immediate template fatigue.

### 1.3 Passive Column Typography
- In **Oaksun** (`OAKSUN` SVG display letterforms reacting to the fluid canvas) and **Karman** (`the space / that makes us / human` spanning architectural grid lines), typography *is* the spatial stage. In our current Hero, `"Research you can trace. Results you can compare."` sits confined inside a 473px left column above a paragraph and two standard SaaS buttons—visually indistinguishable from a marketing hero.

### 1.4 Trapped Atmosphere & Constrained Proof Spine
- Our `MetrologySignalCanvas` was placed behind opaque white `bg-specimen` boxes (`lg:col-span-7`), hiding ~80% of the canvas behind solid rectangles.
- The **Continuous Proof Spine** ran tightly between boxes rather than sweeping dynamically across open negative space.

---

## 2. The New Creative Concept: *The Open Monograph Canvas*

Instead of placing copy in a left column and widgets in a right box, **EvidenceLedger opens directly onto a full-viewport architectural manuscript sheet**.

Everything lives directly on the light mineral vellum canvas (`#F6F7F9`)—defined by **scale, typographic hierarchy, open negative space, hairline drafting rules, traveling SVG proof threads, and floating marginalia** rather than rectangular boxes.

### Spatial Composition Blueprint (Desktop `1440×900`)

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ EvidenceLedger        01 · Provenance ───────       Index 01–08   Explore  │
├────────────────────────────────────────────────────────────────────────────┤
│  [Full-Viewport Subtle 2D Canvas Signal Field + Edge-to-Edge 1px Rules]    │
│                                                                            │
│  Research you can trace.                       [01 · Measurement]          │
│                                                 18.4 ms/tok · 2.4×         │
│       Results you can compare.                  ──────────────────         │
│                                                                            │
│  ┌───────────────────────────────────────┐     [02 · Conditions]           │
│  │  "In an illustrative serving config,  │      8× H100 SXM · BF16 · bs=16 │
│  │   speculative decoding reports        │      ──────────────────         │
│  │   [18.4 ms/tok (2.4×)] median TPOT    │                                 │
│  │   on [8× H100 SXM · BF16] under       │     [03 · Source]               │
│  │   matched decoding constraints        │      SVG mini-table schematic   │
│  │   [(Table B, Sec. 4)]."               │      (Cell 6,3 · Sec. 4)        │
│  │                                       │      ──────────────────         │
│  │   [Inspect source diagram]            │     [04 · Review]               │
│  └───────────────────────────────────────┘      Schema check · Audit log   │
│  (Unboxed bare serif quote + left rule)        (Floating unboxed notes)    │
│                                                                            │
│  Subcopy (max 42ch) + Primary/Secondary CTAs   Illustrative disclaimer     │
│                     │                                                      │
│                     └────────── Continuous Proof Spine travels downward ───▼
└────────────────────────────────────────────────────────────────────────────┘
```

*(Note: The dashed outline around the quotation above is for diagram clarity only—in the rendered UI, the quotation has **zero rectangular border**, anchored only by a delicate `2px` left vertical rule and subtle hover/active span highlights.)*

---

## 3. Rethought Hero Composition (Layer by Layer)

### Layer 0 — Open-Viewport 2D Canvas Metrology Field
- **No longer trapped behind a right-column widget:** `MetrologySignalCanvas` spans the **entire Hero viewport** (`100% × 100%`) directly on `#F6F7F9` vellum.
- Renders subtle `1px` registration dots, hairline cadence baselines, and ultra-quiet prefill/decode vector ripples (`6%–10%` ink opacity) that gently brighten and deflect toward the cursor (`gsap.quickTo()` damped coordinates on desktop fine pointers; disabled on mobile and reduced motion).
- Because the foreground has **no opaque card walls**, the open negative space around the oversized headline and marginalia breathes with living atmospheric telemetry.

### Layer 1 — Monumental Asymmetric Headline (Typography as Architecture)
- `"Research you can trace."` (`Newsreader`, `clamp(2.85rem, 5.8vw, 5.4rem)`, `leading-[0.98]`, `tracking-[-0.03em]`) spans generously across the upper left-to-center field (`cols 1–9`).
- `"Results you can compare."` steps intentionally rightward (`cols 3–11` or aligned across the architectural drafting rail), creating an unmistakable asymmetric editorial silhouette inspired by **Karman** and **Oaksun**.
- **Foreground / Midground Separation:** On desktop fine pointers, subtle cursor-proximity parallax (`±6px` max on the display wrapper, `±2px` on the quotation layer via `quickTo()`) gives genuine 2D spatial depth without 3D gimmicks or text blur.

### Layer 2 — Unboxed Claim-to-Source Specimen & Traveling Proof Threads
- **Left/Center-Left Field (Unboxed Excerpt):**  
  The illustrative claim floats directly on the vellum canvas in generous `Newsreader` (`1.35rem`–`1.55rem`, `leading-[1.58]`), anchored only by a crisp left hairline tick—no white card box!
  - Four interactive inline phrases act as live semantic triggers (`18.4 ms/tok (2.4×)`, `8× H100 SXM · BF16`, `(Table B, Sec. 4)`, and `Audit trail schema`).
- **Right Field (Floating Marginalia & Vector Artifacts — Zero Stacked Cards!):**  
  Instead of 4 stacked bordered cards, the four evidence dimensions sit at staggered vertical heights directly on the vellum canvas, separated by open space and single `1px` top hairline rules:
  1. **01 · Measurement:** Oversized `18.4 ms/tok` (`2.1rem` `IBM Plex Mono` figure) + `2.4× throughput` beside a tiny 2D decode-pulse SVG sparkline.
  2. **02 · Conditions:** Compact open coordinate table (`70B / 8B · BF16 · ISL 1024 · OSL 256 · bs=16`) separated by hairline ticks rather than boxes.
  3. **03 · Source:** A lightweight **2D SVG Paper-Page & Table Wireframe** floating directly on the canvas—with Cell `(6,3)` illuminated in blueprint cobalt `#1649FF` and a subtle zoom tether.
  4. **04 · Review:** Crisp timeline ticks (`Extracted → Schema Checked → Missing Warmup Flagged`) with oxide-jade / amber dot indicators.
- **Figure-Ground Focus:** Only the active marginalia artifact renders at `100%` contrast with a vibrant cobalt hairline rule; dormant artifacts settle gracefully to `opacity: 0.44` (lifting to `0.85` on hover/focus). Nothing looks crowded because there are **no heavy borders**.
- **Traveling SVG Proof-Threads:** Measuring directly from the active inline text span inside the quotation, an unobstructed cubic-bezier SVG proof-thread (`DrawSVGPlugin`) sweeps cleanly across the open canvas to the corresponding floating artifact—and continues seamlessly into the **Continuous Proof Spine** exiting the Hero!
- **Expandable Source Diagram (`Inspect source diagram`):** Clicking (or optional `450ms` radial press-and-hold) smoothly transforms/expands the floating SVG Paper-Page Wireframe in the right field (`Flip` / coordinate scale transition) into an inspectable **Illustrative Table B & Extraction Diff** directly on the open vellum—without opening a modal or enclosing the hero in boxes.

### Layer 3 — Grounded Editorial Copy, CTAs & Honesty Anchor
- Positioned cleanly along the lower-left architectural baseline (`cols 1–5`): concise 2-sentence explanation, `Explore the Ledger` (with micro-animated 2D SVG trace glyph) + `Inspect verification` ghost link, and the verbatim disclaimer:
  `Illustrative example — not a real paper quotation or verified experimental result.`

---

## 4. Rethinking Section 2 (*The Problem*) to Break the Layout Mold

Section 2 deliberately **abandons** the Hero's asymmetric two-zone split and **eliminates all 4 KPI stat boxes**:

- **Full-Width Editorial Statement (`cols 2–10`):**  
  Centered/offset monumental `Newsreader` headline (`clamp(2.25rem, 4.1vw, 3.5rem)`):  
  *"A single throughput number hides the regime that produced it."*
- **Open-Canvas Morphing Comparison (Full Container Width, Zero Outer Box):**
  1. **Entry State:** The Continuous Proof Spine sweeps down from the Hero and draws a wide, open horizontal metric bar directly across the canvas: `Reported claim: 1,530 tok/s`.
  2. **Scroll-Driven / Interactive Fracture (`ScrollTrigger` + Regime Pills):** As the researcher scrolls through the chapter—or clicks `Interactive bs=1`, `Batched bs=64`, `Long Context INT4`—the single flat bar **fractures and morphs directly into a full-width 2D SVG Prefill-to-Decode Cadence Waveform** spanning `12 columns` on open vellum!
  3. **Floating Peak Annotations (Replacing KPI Boxes):** Instead of 4 rectangular metric cards, `TTFT 38 ms → 1,180 ms`, `TPOT 14.2 ms → 41.8 ms`, and `KV 2.1 GB → 42.8 GB` float directly above the waveform's prefill peak and decode ticks via `1px` vertical leader lines (`DrawSVG`).
  4. **Scroll-Luminance Marginalia:** Below the waveform, three concise technical arguments (`Batching policy`, `Prompt / output ratio`, `Precision & baseline`) sit in an open 3-column typographic row separated only by `1px` top rules, illuminating via scroll-scrubbed reading luminance (`#7C8796` → `#0E141B`).

---

## 5. Coordinated Motion & Interaction System

1. **Choreographed Hero Entrance Timeline (~1.5s, Zero Box Pop-Ins):**
   - `0.00s`: Architectural edge-to-edge drafting hairlines draw across the viewport (`scaleX` / `scaleY`) while the 2D Canvas Signal Field fades in at `6%` opacity.
   - `0.10s`: `SplitText` character + masked line reveal sweeps across `"Research you can trace."` → `"Results you can compare."`.
   - `0.42s`: Unboxed quotation + left hairline tick settle cleanly, followed by inline highlighted terms illuminating sequentially (`0.55s`).
   - `0.64s`: The 4 floating marginalia clusters enter with calm vertical stagger (`y: 12 -> 0`, settling directly to figure-ground opacity `1.0` for `01` and `0.44` for `02–04`).
   - `0.88s`: `DrawSVGPlugin` traces the active SVG proof-thread across open space from `"18.4 ms/tok (2.4×)"` to `01 · Measurement`, seeding the Continuous Proof Spine port.
2. **Cursor-Proximity & Scoped Caliper Reticle:**
   - Inside `[data-caliper-zone]` (open Hero Specimen field & Section 2 open Waveform), the `quickTo()` SVG Caliper Reticle tracks smoothly, tightening onto inline spans or waveform peaks (`TRACE 01`, `PREFILL PEAK`, `DECODE CADENCE`) while leaving the native cursor visible and leaving header/prose completely untouched.
   - Subtle pointer parallax (`±6px` max) creates living depth between background Canvas, midground quotation/SVG threads, and foreground display headline.
3. **Interactive Text Annotations & Morphing:**
   - Hovering/clicking/arrow-keying any inline span smoothly cross-fades marginalia contrast, draws its open-space bezier proof-thread, and animates numeric telemetry via proxy tweens (`tabular-nums`).
   - Scroll-scrubbing Section 2 morphs the flat headline bar into the wide Prefill/Decode waveform while advancing the Continuous Proof Spine down the page.
4. **Folio Index (`01–08`) & Section Transitions:**
   - Full-viewport `<dialog>` index with outlined `01–08` numerals + `ScrollToPlugin` chapter jumps + live scroll-synced chapter title in the architectural header.

---

## 6. Mobile & Accessibility Architecture

- **Mobile (`375px–767px`) & Touch:**
  - Disables background 2D Canvas Signal Field, pointer parallax, and Caliper Reticle (`display: none`).
  - Monumental headline scales cleanly (`clamp(2.25rem, 9vw, 3rem)`) without awkward breaks; unboxed quotation sits directly above a crisp 4-tab `role="tablist"` (`>= 44×44px` tap targets) connected by a vertical SVG proof-thread into a single open marginalia block (zero nested boxes!).
  - Section 2 stacks the wide waveform cleanly above 3 open-rule typographic columns with touch-friendly regime pills.
- **Keyboard & Screen Readers:**
  - All inline spans, marginalia triggers, regime pills, and `"Inspect source diagram"` remain native `<button>` elements with high-contrast `:focus-visible` `2px` cobalt outlines.
  - All decorative crosshairs, Proof Spine paths, and Caliper SVGs use `aria-hidden="true"`.
  - Waveform & Source Table diagrams expose `aria-live="polite"` summaries and semantic HTML table equivalents.
- **Reduced Motion (`prefers-reduced-motion: reduce`):**
  - Disables Canvas animation loops, pointer parallax, `SplitText` motion, Caliper lag, and `ScrollTrigger` scrubbing—rendering the complete open-canvas composition, Proof Spine, and waveform immediately in their sharp, legible final state.
