# EvidenceLedger — Motion System Specification

**Status:** Unified Direction Specification (Awaiting Approval)  
**Motion Engine:** GSAP (`gsap` + `@gsap/react`)  
**Creative Direction:** **THE LIVING FOLIO**

---

## 1. Motion Philosophy & Discipline

Motion in **The Living Folio** makes the invisible structure of scientific verification tangible. Every animation belongs to a single coordinated narrative: tracing claims through conditions back to source evidence.

### Borrowed Motion Principles (Adapted Without Copying)
- **From Oaksun Studio:** Interactive 2D Canvas responsiveness behind vector foregrounds, masked typographic reveals, and smooth modal/index transitions.
- **From MindMarket:** Continuous scroll-drawn SVG path storytelling (`DrawSVGPlugin`), sticky editorial plate accumulation, and subtle animated SVG glyphs inside primary UI controls.
- **From Karman Project:** `1px` architectural grid framing, synchronized chapter-rail transitions, and numbered `01–08` archival index overlays.
- **From Utsubo v2:** Scoped precision pointer reticle (`gsap.quickTo()`), damped background responsiveness, radial SVG inspection ring feedback, and scroll-scrubbed thesis reading luminance.

### Compositor & Restraint Rules
- Animate strictly compositor properties (`x`, `y`, `xPercent`, `yPercent`, `scale`, `scaleX`, `scaleY`, `autoAlpha`) and SVG stroke properties (`drawSVG`). Zero animation of `width`, `height`, `top`, `left`, `margin`, or `padding`.
- Disallowed eases: `elastic`, `bounce`, or cartoonish `back.out` overshoots.

---

## 2. GSAP & React Architecture (`src/motion/`)

### 2.1 Single Registration Boundary (`src/motion/register.ts`)
Registered once at startup:
- `useGSAP` (`@gsap/react`)
- `ScrollTrigger` (`gsap/ScrollTrigger`)
- `SplitText` (`gsap/SplitText`)
- `DrawSVGPlugin` (`gsap/DrawSVGPlugin`)
- `ScrollToPlugin` (`gsap/ScrollToPlugin`)

Global defaults: `gsap.defaults({ duration: 0.65, ease: "power3.out" })`.

### 2.2 React Scoping, Font Sync & Resize Resilience
- All animations live inside `useGSAP(() => { ... }, { scope: containerRef })` with `contextSafe()` wrapping post-mount user interactions.
- **No Replay on Resize:** One-time entrance timelines are keyed only on `prefers-reduced-motion` (tracked via completion refs) so resizing across breakpoints (`1440px` ↔ `834px` ↔ `375px`) never re-hides content. `SplitText({ autoSplit: true })` handles line reflow cleanly without re-triggering entrance hides after initial completion.
- `useFontsReady` refreshes `ScrollTrigger` and recalculates measured SVG proof-thread coordinates once `Newsreader`, `IBM Plex Sans`, and `IBM Plex Mono` finish loading.

---

## 3. Motion Tokens & Easing Vocabulary (`src/motion/tokens.ts`)

| Token | Value | Use Case |
|---|---|---|
| `DURATION.micro` | `0.18s` | Focus rings, hover lifts, inline span underlines, tab borders |
| `DURATION.ui` | `0.32s` | Proof-thread redraw, evidence plate highlight, expandable source toggle |
| `DURATION.editorial` | `0.68s` | `SplitText` masked line reveals, chapter heading entrances |
| `DURATION.draw` | `0.78s` | Hero SVG proof-thread draw & architectural rule sweeps |
| `EASE.out` | `"power3.out"` | Entrances, text reveals, index overlay |
| `EASE.inOut` | `"power2.inOut"` | Canvas regime/Pareto point interpolation, source expansion |
| `EASE.scrub` | `"none"` | Linear 1:1 mapping for `ScrollTrigger` scrubbed spines & waveforms |

---

## 4. Section & System Choreography

### 4.1 Hero Coordinated Entrance Timeline (Section 1)
A single master `gsap.timeline()` executes cleanly on mount (total ~1.4s):
1. **`"nav"` (`0.00s`):** Header inner bar (`autoAlpha: 0 -> 1`, `y: -8 -> 0`) + Hero top `1px` architectural hairline rule (`scaleX: 0 -> 1`).
2. **`"headline"` (`0.10s`):** `SplitText` masked line-by-line reveal of `"Research you can trace. Results you can compare."` (`yPercent: 105 -> 0`, `stagger: 0.08`).
3. **`"copy"` (`0.30s`):** Supporting paragraph settles (`autoAlpha: 0 -> 1`, `y: 10 -> 0`).
4. **`"actions"` (`0.42s`):** Primary & secondary CTA buttons + grounding note stagger (`stagger: 0.08`).
5. **`"specimen"` (`0.50s`):** Specimen frame (`autoAlpha: 0 -> 1`, `y: 12 -> 0`) + Paper Excerpt Plate (`0.58s`), accompanied by gentle fade-in of the background 2D Canvas Signal Field.
6. **`"cards"` (`0.66s`):** Visible Evidence Cards stagger upward (`stagger: 0.075`, `y: 10 -> 0`).
7. **`"thread"` (`0.94s`):** `DrawSVGPlugin` traces the active SVG proof-thread (`drawSVG: "0% 0%" -> "0% 100%"`, `0.62s`) from the excerpt anchor to **01 Reported Measurement** and seeds the origin node of the **Continuous Proof Spine**.

### 4.2 The Continuous Proof Spine (Global Scroll Choreography)
- Rendered as a measured vertical + branching `<svg>` running along the structural gutter across Sections 1–8.
- Driven by a top-level `ScrollTrigger` (`scrub: 0.4`, `ease: "none"`) updating `drawSVG` segment-by-segment as the user advances down the page:
  - **Hero → Section 2:** Spine drops from the Specimen's bottom anchor and branches horizontally into the *Problem* waveform axis.
  - **Section 2 → Section 3:** Spine feeds into the top of the *Process* 5-stage Paper-to-Silicon diagram, illuminating stage nodes `01`–`05` sequentially.
  - **Section 3 → Section 4:** Spine connects directly into the *Traceability* Source Microscope gutter.
  - **Section 4 → Section 5:** Spine anchors to the Y-axis origin of the *Comparability* Pareto Canvas.
  - **Section 5 → Section 8:** Spine threads cleanly past the *Discovery Preview* and *Verification Boundaries*, terminating in a calibrated oxide-jade / cobalt terminal node above the Final CTA colophon.
- **Visual restraint:** Spine stroke remains `1.5px` (`--accent-proof` at `75%` opacity for traversed path, `--rule-hairline` guide track ahead) so it guides orientation without competing with text.

### 4.3 Kinetic Typography & Scroll-Scrubbed Reading Luminance
- **Chapter Headings (`h2`):** Masked `SplitText` line reveals triggered once on viewport entry (`start: "top 86%"`, `once: true`).
- **Thesis Luminance Scrub (Utsubo principle):** In Section 2 (*The Problem*) and Section 7 (*Verification Boundaries*), key editorial thesis paragraphs wrap words/clauses in clean spans whose color/opacity scrubs smoothly from `--ink-tertiary` (`#647285`, `0.45` visual weight) to `--ink-primary` (`#0E141B`, full contrast) as each line enters the comfortable center reading band (`start: "top 75%"`, `end: "center 45%"`, `scrub: true`), while preserving full DOM text legibility and zero `aria-hidden` fragmentation.
- **Numeric Telemetry Interpolation:** Metric readouts (`tok/s`, `ms/tok`, `bs`) interpolate smoothly via GSAP proxy tweens (`tabular-nums`) when switching regimes.

### 4.4 Scoped Caliper Reticle & Pointer Responsiveness
- Activated **only** inside designated `[data-caliper-zone]` containers (Hero Specimen, Source Microscope, Pareto Frontier Canvas) on `(hover: hover) and (pointer: fine)` devices.
- Uses `gsap.quickTo()` on `x` and `y` (`duration: 0.14`, `ease: "power2.out"`) to position a minimal `1px` SVG crosshair corner reticle + tiny mono label (`TRACE 01`, `LOCK REGIME`, `INSPECT`).
- Fades cleanly out (`autoAlpha: 0`, `0.15s`) the instant the pointer leaves the interactive zone.

### 4.5 Layered Specimen Interactions & Radial Inspection Ring
- **Quick Trace (`contextSafe`):** Switching between `Measurement`, `Conditions`, `Source`, and `Review` dims dormant proof-threads (`autoAlpha: 0.28`), draws the active cubic-bezier path (`0.45s`), and gently settles the active Evidence Card (`y: 3 -> 0`).
- **Expandable Source Inspection:** Clicking or completing a short radial press-and-hold on `"Inspect source view"` fills a circular SVG `drawSVG` progress ring (`0.35s` on click, or progressive fill on hold) and smoothly cross-fades the Paper Excerpt Plate into the **Structured Table & Coordinate Overlay**.

### 4.6 Sticky Editorial Storytelling & Section Transitions
- **Section 2 (*The Problem*):** Scroll-scrubbed transition (`scrub: 0.6`) morphs a deceptive flat comparison bar chart into prefill/decode waveforms as batch size and context labels shift.
- **Section 3 (*The Process*):** Desktop (`>= 1024px`) uses **one** restrained pinned/sticky stage (`start: "top top"`, `end: "+=190%"`, `scrub: 0.7`) stepping through all 5 verification stages (`Research Claim` → `Extraction & Review History`) alongside the Paper-to-Silicon SVG schematic. Tablet/Mobile unpin completely into sequential blocks.
- **Section Transitions:** Architectural `1px` hairline dividers draw across (`scaleX: 0 -> 1`, `0.5s`) as each chapter enters, synchronizing with the Proof Spine branch node.

### 4.7 Navigation & Archival Folio Index Overlay
- Primary CTA embeds a 2D SVG trace glyph whose connecting line draws cleanly on hover/focus (`0.22s`).
- Opening the **Archival Folio Index (`01–08`)** transitions the `<dialog>` backdrop (`autoAlpha: 0 -> 1`) and staggers the `01`–`08` outlined numerals + chapter titles (`y: 12 -> 0`, `stagger: 0.035`, `0.38s`).

---

## 5. Mobile Alternatives & Reduced-Motion Fallbacks

- **Mobile (`max-width: 1023px`):**
  - 2D Canvas Signal Field disabled (`display: none`).
  - Caliper Reticle disabled (pointer-coarse devices).
  - Continuous Proof Spine simplifies to a compact left-edge `1px` chapter track (`8px` inset) with crisp node markers—no complex horizontal cross-gutter routing.
  - Section 3 unpins into sequential touch-friendly cards (`once: true` reveal).
- **Reduced Motion (`prefers-reduced-motion: reduce`):**
  - Handled via `gsap.matchMedia()`.
  - `SplitText`, `ScrollTrigger` scrub/pin, Proof Spine drawing, luminance sweeps, and Canvas animation loops are all bypassed.
  - All SVG proof-threads, Proof Spine paths, waveforms, and Pareto points render instantaneously in their clear, readable static end state (`duration: 0`).
