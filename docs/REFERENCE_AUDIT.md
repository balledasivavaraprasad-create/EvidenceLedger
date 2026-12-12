# EvidenceLedger — Awwwards Reference Audit & Interaction Synthesis

**Status:** Design Research Deliverable (Implementation Paused — Awaiting Direction Decision)  
**Target Identity:** *The Metrology Folio* (Light mineral vellum `#F6F7F9`, Swiss grid, `Newsreader` + `IBM Plex Sans` + `IBM Plex Mono`, blueprint cobalt `#1649FF`, oxide jade `#0B7A56`, 2D SVG/Canvas/CSS/GSAP — no forced 3D)

---

## Executive Overview

We inspected all four references live in Chrome via DevTools (`1440×900` desktop plus mobile/scroll/menu interaction checks) rather than relying on static thumbnails:

1. **Oaksun Studio** — `https://www.awwwards.com/sites/oaksun-studio` → live site `https://www.oaksun.studio/`
2. **MindMarket** — `https://www.awwwards.com/sites/mindmarket` → live site `https://mindmarket.com/`
3. **The Space that Makes Us Human** — `https://www.awwwards.com/sites/the-space-that-makes-us-human` → live site `https://media.karmanproject.org/`
4. **Utsubo v2 (Cursor Interaction)** — `https://www.awwwards.com/inspiration/cursor-interaction-utsubo-v2` → live site `https://www.utsubo.com/`

Across all four sites, a clear pattern separates memorable interactive craft from generic websites: **motion is tied to a single structural metaphor** (fluid canvas + vector type, continuous narrative SVG ribbon, architectural chapter grid, or spatial cursor reticle) and **every scroll, hover, or click yields an immediate, continuous visual consequence**.

---

## Reference 1: Oaksun Studio (`oaksun.studio`)

### 1. What Makes It Special
Oaksun combines a tactile light-to-pastel hero featuring an interactive fluid simulation canvas directly behind monumental white SVG vector letterforms (`OAKSUN`), paired with crisp scroll-driven stacking cards and seamless page transitions.

### 2. Specific Interactions Observed (Live Browser)
- **Initial loading & Hero:** Full-bleed viewport opens with a minimal top bar (geometric grid logo left, pill CTA `Let's work` + circular `Menu •` trigger right) and oversized white SVG display paths (`OAKSUN`) layered over an interactive `<canvas id="fluidCanvas">` (`pointer-events-auto`, `z-20`).
- **Background interaction:** Moving the pointer across the hero canvas disturbs the fluid simulation waves beneath and around the SVG letterforms.
- **Typography & micro-interactions:** Headings use character/line split reveals (`reveal-element` starting at `opacity: 0; translate(0px, -40px)`). Awwwards element index also highlights `Draggable Letters`, `Rubber Tooltip`, `Button Underline Animation`, and `Logo Interactive Animation`.
- **Scroll-driven animation:** Section headers transition via high-contrast horizontal marquees (`PREMIUM WORK`, `SERVICES`, `WORK TOGETHER`), followed by **stacking Work and Service cards** (`position: sticky` / vertical translate offsets) that layer cleanly over previous cards as you scroll down (`scrollHeight: 12309px`).
- **Navigation & Page transitions:** Clicking `Menu •` triggers a full-viewport high-contrast dark takeover menu (`Work`, `Services`, `About` on left; preview card bottom-left; stacked `OAK SUN` mark bottom-right) with an animated circular `×` close button. Navigating between routes runs smoothly without hard browser reloads.
- **Mobile adaptation:** At `375×812`, `#fluidCanvas` explicitly switches to `display: none` (`hidden lg:block`), preserving `375px` layout width (`0px` horizontal overflow) and protecting mobile GPU/touch performance.

### 3. Likely Implementation Techniques
- **Verified in DOM/Scripts:** Built with **Astro** using `ClientRouter.astro` (View Transitions API SPA routing), modular per-component scripts (`HeroSection.astro`, `Navbar.astro`, `MenuToggleButton.astro`, `AnimatedNavLinkUnderline.astro`), `117` inline SVGs (including individual `.letter` SVG paths for `OAKSUN`), and `<canvas id="fluidCanvas">`. Credited with *GSAP Site of the Day*.
- **Estimated (not directly inspectable in minified bundles):** `#fluidCanvas` is likely a 2D WebGL Navier-Stokes / curl-noise fluid advection shader reacting to pointer velocity; scroll stacking and `.reveal-element` entrances are likely driven by GSAP `ScrollTrigger`; `Draggable Letters` likely uses GSAP `Draggable` + `InertiaPlugin`.

### 4. What We Can Learn
- Layering crisp **vector SVG typography/diagrams over a responsive 2D `<canvas>`** creates depth without resorting to 3D models.
- **Explicitly disabling heavy pointer canvases on touch/mobile** (`hidden lg:block`) keeps mobile fast and battery-friendly.
- **Full-viewport architectural menu overlays** turn navigation into an intentional, calm index rather than a cramped bar.

### 5. How We Can Adapt It to EvidenceLedger
- Replace the colorful fluid simulation with a **quiet, light-mode 2D Metric Grid & Token Cadence Canvas** behind the Hero (`#F6F7F9` ground with ultra-faint `#D7DEE7` / `#1649FF` vector deflections near the cursor).
- Adopt **sticky plate stacking** cleanly for *The Process* (5-stage verification pipeline) or *Product Experience* previews on desktop, collapsing cleanly to linear blocks on mobile.

### 6. What We Should Avoid Copying
- Oversized decorative marquees (`PREMIUM WORK`) and playful `Draggable Letters` / `Rubber Tooltip` physics—these convey agency playfulness rather than scientific metrology.
- Full-screen color inversion (`#E4E5DF` → `#0E0E0E` dark card sections) if it breaks EvidenceLedger's unified archival vellum calm.

---

## Reference 2: MindMarket (`mindmarket.com`)

### 1. What Makes It Special
MindMarket transforms a long-form methodology and research narrative (`13,732px` tall) into an unbroken visual story via a **continuous scroll-drawn vector path** that physically guides the eye from section to section while micro-animated canvas illustrations react inside UI controls and sticky chapters.

### 2. Specific Interactions Observed (Live Browser)
- **Initial loading & Navigation:** Features a floating, pill-contained top header (`MindMarket` logo, dropdown triggers `Services`, `Methodology`, `Sectors`, `Strategy`, `Pricing`, green circular menu button `=`, and separate `Get a quote` pill). Inside the `Get a quote` CTA sits a live **`40×40` `<canvas class="c-button-quote_icon_canvas">`** animated glyph.
- **Scroll-driven SVG path storytelling:** As you scroll through `HomepageTimeline`, a massive **1,590px-long SVG `<path>`** (`stroke-dasharray: 1590.02px, 0.1px`, live `stroke-dashoffset` scrubbed on scroll) sweeps diagonally across the viewport, weaving directly behind sticky white editorial blocks (`No more chaos.`, `One brief. One team.`, `Speak their language.`, `Global, for real.`).
- **Interactive & animated canvas illustrations:** `14` synchronized `<canvas>` elements populate the page (`Rive.astro`), animating subtly on scroll and hover alongside `49` inline SVGs (`80` paths).
- **Section transitions & Sticky stacks:** Number callouts (`c-numbers-stack_content_sticky` + `c-numbers-stack_list_item` for `60+`, `400+`, `50+`) use `position: sticky` stacking so metrics accumulate vertically as the user scrolls past.

### 3. Likely Implementation Techniques
- **Verified in DOM/Scripts:** Built with **Astro**, `Preloader.astro`, `Rive.astro`, `HomepageTimeline.astro`, `MenuDesktop.astro`, `MenuMobile.astro`, and Awwwards-tagged **GSAP**. Inspected SVG path returned `getTotalLength() ≈ 1590.02` with live `stroke-dasharray` / `stroke-dashoffset`.
- **Estimated (not directly inspectable in minified bundles):** GSAP `ScrollTrigger` (`scrub: true`) drives `DrawSVGPlugin` / `stroke-dashoffset` on the timeline SVG ribbon and passes scroll progress/hover triggers into Rive state-machine inputs on the 14 `<canvas>` instances.

### 4. What We Can Learn
- **A single continuous SVG proof path spanning multiple scroll chapters** creates extraordinary narrative cohesion—it literally makes the scroll journey feel like one connected argument.
- **Micro-canvas/SVG motion inside UI buttons** (like the tiny animated glyph inside `Get a quote`) rewards attention without bloating the layout.
- **Sticky accumulation of numbered claims/metrics** (`c-numbers-stack`) works brilliantly for sequential explanations.

### 5. How We Can Adapt It to EvidenceLedger
- Use a **Continuous Verification Thread** (`1.5px` blueprint cobalt/slate SVG `<path>`) that begins at the Hero Claim-to-Source Specimen and physically extends down the gutter as you scroll through *The Problem* → *The Process* (5 stages) → *Traceability* → *Comparability*.
- Add restrained **micro-animated 2D SVG telemetry glyphs** inside key interactive controls (e.g., an inline pulse/caliper mark inside `Explore the Ledger` or live condition-lock toggles).

### 6. What We Should Avoid Copying
- Cartoon character illustrations, bright lime/yellow palettes (`#8ED462`, `#F5E211`), and `13,700px` playful sprawl—EvidenceLedger needs sharp editorial restraint and dense information legibility, not playful agency mascots.

---

## Reference 3: The Space that Makes Us Human (`media.karmanproject.org`)

### 1. What Makes It Special
A masterclass in **architectural grid discipline, chapter-based spatial storytelling, and restrained ambient atmosphere**. Every viewport feels like an instrument console framed by `1px` edge-to-edge hairlines, with instant chapter switching and typographic contrast between solid and outlined letterforms.

### 2. Specific Interactions Observed (Live Browser)
- **Initial loading experience:** Opens on a minimal centered gate (`KARMAN` wordmark, circular `ENTER` button with headphone icon, `HEADPHONES RECOMMENDED` prompt). Clicking `ENTER` smoothly fades out the gate into the main canvas stage.
- **Background & architectural framing:** Full-viewport `<canvas>` (`1440×900`) sits beneath **persistent edge-to-edge `1px` vertical and horizontal hairline crosshairs** that subdivide the screen into exact zones (left rail, central canvas stage, right preview rail, corner anchors).
- **Navigation & Chapter-based progression:**
  - Left rail holds persistent chapter buttons: `ORIGIN`, `CH I`, `CH II`, `CH III`, `CH IV`.
  - Clicking `CH I` smoothly transitions the stage into Chapter I (`the unknown`), shifts a soft ambient radial light wash behind the active `CH I` button on the left rail, reveals chapter prose (`OUR JOURNEY TO SPACE BRINGS US CLOSER TO OURSELVES`), and surfaces the next chapter thumbnail (`02 Cosmic Link`) on the right rail.
  - Top-right `MENU` button sits inside a **concentric orbital SVG ring**; clicking it opens a full-viewport index overlay displaying outlined numerals (`01`–`04`) paired with chapter titles (`01 the unknown`, `02 cosmic link`, `03 return to earth`, `04 the way forward`) and transforms `MENU` into `CLOSE (×)`.
- **Typography animations:** Mixed **solid + outlined hollow display typography** (`the space` / `that makes us` / `human`), split per line/character (`h2` per line, per-character elements) for staggered reveals.
- **Cursor/scroll cues & Ambient telemetry:** Bottom-left displays an orbital ring around `SCROLL TO DISCOVER`; bottom-right displays subtle reactive vertical audio equalizer bars (`<button>` audio toggle).

### 3. Likely Implementation Techniques
- **Verified in DOM/Scripts:** Single bundled `app.js`, single full-viewport `<canvas>` (`1440×900`), `5` SVGs, `aria-live="polite"` route container, and Awwwards-listed **Three.js + WebGL + GSAP + Locomotive Scroll**.
- **Estimated (not directly inspectable in minified bundle):** GSAP timelines + `SplitText` animate the per-line/character headlines on chapter switches; Three.js/WebGL bends and cross-fades the curved photographic/video planes in the center stage; Locomotive Scroll (or wheel listener) steps smoothly across chapters.

### 4. What We Can Learn
- **Edge-to-edge `1px` architectural hairlines** instantly give a web page museum-grade precision and make every element feel locked to a real coordinate grid.
- **Persistent marginalia chapter rails** (`ORIGIN / CH I–IV`) turn long scrolling into a clear, inspectable table of contents where visitors always know where they are and can jump cleanly.
- **Solid vs. outlined typographic pairing** (`01`–`04` outlined index numerals + crisp body type) creates unmistakable editorial hierarchy with zero color clutter.

### 5. How We Can Adapt It to EvidenceLedger
- Frame the Hero and landing sections with **edge-to-edge `1px` Swiss drafting hairlines** and intersection registration ticks (`--rule-hairline`) instead of boxed cards floating in empty space.
- Adopt a **left/top Folio Chapter Rail** (`I. Claim`, `II. Problem`, `III. Process`, `IV. Trace`, `V. Compare`, `VI. Explore`, `VII. Limits`) with an active cobalt indicator dot and subtle radial paper-tint highlight.
- Use **outlined vs. solid `IBM Plex Mono` numerals** for the 5 verification stages (`01`–`05`).

### 6. What We Should Avoid Copying
- Forced `"ENTER"` + `"HEADPHONES RECOMMENDED"` splash gates (researchers want immediate access to content, zero friction), dark obsidian backgrounds, audio playback, and curved 3D WebGL photo planes.

---

## Reference 4: Utsubo v2 — Cursor Interaction (`utsubo.com` & Awwwards Preview)

### 1. What Makes It Special
Utsubo sets the benchmark for **intentional cursor-as-instrument UX**: the pointer isn't just tracked with a generic trailing dot—it acts as a **state-aware reticle** that guides interaction (`HOLD TO INTERACT`), feeds subtle parallax into the background, and pairs with scroll-scrubbed character typography.

### 2. Specific Interactions Observed (Live Browser)
- **Initial loading experience:** Opens with a clean centered circular percentage preloader (`100%`) morphing into a `BEGIN EXPERIENCE` lens button (`BETTER WITH SPEAKERS ON`).
- **Cursor & Hover responses (Observed in Awwwards preview & live site):**
  - Moving the cursor across the viewport drives smooth, damped parallax/orientation changes across the full-bleed `<canvas>` (`1728×1080`) and subtle magnetic attraction on header targets (`CONTACT`, `...` menu button).
  - Over interactive canvas zones, a **custom circular cursor reticle** locks onto the pointer and displays crisp uppercase micro-prompts (`HOLD TO INTERACT`) surrounded by a circular progress ring that fills radially when pressed/held.
- **Typography animations:** Scroll advances a long editorial paragraph (`Utsubo was born out of our relentless pursuit...`) split into **individual character `<span>` elements** that reveal sequentially (`opacity`/luminance sweep) as you scroll.
- **Navigation & Progress:** Minimal header (`UTSUBO` centered wordmark, logo mark left, subtle sine-wave audio toggle + `CONTACT` + `...` circular menu trigger right). Right viewport edge carries a **vertical progress dot rail** that expands to display the active chapter title (`The Constant Quest •`).

### 3. Likely Implementation Techniques
- **Verified in DOM/Scripts:** Built with **Astro** (`CommonScripts.astro`, `Base.astro`), single full-viewport `<canvas>` (`1728×1080`), per-character split `<span>` text nodes in `<main>`, and right-edge chapter dots.
- **Estimated (not directly inspectable in minified bundles):** Custom Three.js/WebGPU scene for the 3D cheetah/particle stage; damped `lerp` / `gsap.quickTo()` on `pointermove` updating both the DOM circular reticle (`HOLD TO INTERACT` SVG `stroke-dashoffset` ring on `pointerdown`) and canvas camera/uniforms; GSAP `ScrollTrigger` scrubbing per-character opacity (`SplitText`) across the reading block.

### 4. What We Can Learn
- **A context-aware cursor reticle** (active *only* inside interactive visualization/specimen zones, never interfering with standard text selection or links) turns passive reading into tactile inspection.
- **Hold-or-click radial confirmation rings** (`SVG stroke-dashoffset` progress around a button/span) communicate depth ("inspect deeper") far better than static hover tooltips.
- **Scroll-scrubbed character/word luminance** (reading focus highlight) slows the reader down at key thesis moments so dense ideas land cleanly.

### 5. How We Can Adapt It to EvidenceLedger
- Build a **Precision Metrology Caliper Cursor** inside interactive zones (Hero Specimen, Source Microscope, Pareto Canvas) using `gsap.quickTo()`—drawing ultra-thin `1px` crosshairs or a small mono coordinate/action badge (`TRACE · 01`, `INSPECT SOURCE`, `COMPARE REGIME`) on desktop fine-pointer devices, gracefully falling back to tap targets on touch.
- Add a **Hold-or-Click Radial Inspection Ring** (`SVG stroke-dashoffset`) on specimen metrics or `"Compare Conditions"` triggers that progressively locks a proof-thread or expands raw experimental metadata.
- Use **subtle scroll-scrubbed reading luminance** (`#647285` → `#0E141B` across key thesis lines) in *The Problem* or *Trust & Methodology* sections without breaking screen-reader semantics.

### 6. What We Should Avoid Copying
- 3D WebGL animal/particle showcases, audio gates (`BEGIN EXPERIENCE`), dark space themes, or hijacking the system cursor globally across normal UI links and text inputs.

---

## Cross-Reference Pattern Matrix

| Capability | Oaksun Studio | MindMarket | Karman Project | Utsubo v2 | EvidenceLedger Adaptation |
|---|---|---|---|---|---|
| **Background Interaction** | WebGL fluid canvas behind SVG type | 14 Rive canvases + SVG ribbon | Curved WebGL stage + 1px crosshair grid | Pointer-reactive WebGL particle/camera field | **2D Canvas Metrology Field** (light hairline ticks & subtle signal drift responding smoothly to pointer) |
| **Cursor / Hover** | Rubber tooltips, magnetic underlines | Animated canvas glyphs inside CTA | Orbital ring button states | State-aware `HOLD TO INTERACT` radial reticle | **Caliper Crosshair & Specimen Reticle** (`gsap.quickTo()`, active only in specimen/chart zones) |
| **Typography Motion** | Line/char slide reveals + marquees | Bold editorial blocks over path | Solid + outlined hollow split type | Scroll-scrubbed character luminance sweep | `SplitText` masked line reveals + **scroll-scrubbed thesis luminance** (`#647285` → `#0E141B`) |
| **Scroll Storytelling** | Sticky stacking work/service cards | 1,590px continuous scroll-drawn SVG path | Left-rail chapter crossfades (`CH I–IV`) | Right-edge chapter dots + pinned stage | **Continuous Gutter Proof Spine** (`DrawSVG` connecting sections) + Folio Chapter Rail |
| **Navigation UX** | Full-screen dark menu takeover | Floating pill bar + animated CTA icon | Orbital menu → `01–04` outlined index | Minimal bar + `...` overlay + right dot rail | Architectural header + **Folio Index Overlay** (`01–07` outlined chapter numerals on mineral vellum) |
| **Mobile Strategy** | Disables `#fluidCanvas` (`hidden lg:block`) | Stacked blocks, simplified path | Linearized touch chapters | Native touch scroll + simplified reticle | Disables pointer reticle/canvas motion; uses `>= 44×44px` tap tabs & unpinned vertical sequences |

---

## Three New EvidenceLedger Interaction Concepts

All three concepts strictly preserve **The Metrology Folio** palette (`#F6F7F9`, `#FFFFFF`, `#0E141B`, `#1649FF`, `#0B7A56`), fonts (`Newsreader`, `IBM Plex Sans`, `IBM Plex Mono`), 2D SVG/Canvas/GSAP stack, and scientific honesty.

---

### Concept 1: *The Architectural Folio & Caliper Field*
**Primary Inspirations:** Karman Project (1px viewport grid + chapter rail) + Utsubo v2 (precision reticle) + Oaksun (vector over 2D canvas)

- **Hero & Atmosphere:**
  - The entire hero viewport sits inside **full-bleed `1px` architectural grid lines** (vertical margin rule separating Thesis from Specimen, horizontal horizon line aligned to headline baseline).
  - Behind the specimen runs a **whisper-quiet 2D `<canvas>` Metrology Signal Field** (fine registration dots and faint horizontal inference cadence ticks in `#D7DEE7` / `#1649FF` at ~8% opacity) that gently shifts phase or illuminates nearby grid nodes as the pointer moves across the hero (`disabled` on mobile/reduced-motion).
- **Cursor & Specimen Interaction:**
  - Inside the Hero Specimen, a custom **`gsap.quickTo()` SVG Caliper Reticle** follows the pointer, snapping cleanly to any of the 4 inline spans (`Measurement`, `Conditions`, `Source`, `Review`) and showing a tiny mono tag (`TRACE 01` → `04`).
  - Hovering/tapping or using arrow keys smoothly animates a cubic-bezier SVG proof-thread across the gutter while cross-fading the matching Evidence Plate's detail drawer.
- **Why It Fits EvidenceLedger:** Immediately feels like stepping into a precision calibration instrument—calm, architectural, and unmistakably built for ML systems researchers.

---

### Concept 2: *The Continuous Proof Spine*
**Primary Inspirations:** MindMarket (scroll-drawn continuous SVG path + micro-animated CTA icon) + Karman Project (chapter rail) + Utsubo (reading luminance scrub)

- **Scroll-Driven Structural Spine:**
  - Instead of treating each section as an isolated block, a **single continuous `1.5px` SVG Verification Spine** originates directly from the Hero Claim-to-Source Specimen and physically **draws downward through the page margin** via `ScrollTrigger` + `DrawSVGPlugin`.
  - At every chapter, the spine branches a crisp orthogonal hairline into that section's visual (`The Problem` waveform → `The Process` 5-stage Paper-to-Silicon schematic → `Traceability` paper bounding box → `Comparability` Pareto frontier), turning the entire landing page into one unbroken **visual proof chain**.
- **Typography & Micro-Interactions:**
  - Key thesis sentences in *The Problem* and *Trust & Methodology* use Utsubo-style **scroll-scrubbed word/line luminance** (transitioning calmly from `#647285` annotation ink to `#0E141B` full ink as they enter the reading sweet spot).
  - Primary CTAs (`Explore the Ledger`) embed a tiny **animated 2D SVG trace glyph** (inspired by MindMarket's live button canvas, built purely with lightweight GSAP-animated SVG lines) that draws its node connection on hover/focus.
- **Why It Fits EvidenceLedger:** Turns MindMarket's playful green ribbon into a razor-sharp scientific **provenance thread** that literally binds the entire product story together.

---

### Concept 3: *The Layered Specimen Stage (Hold-to-Inspect & Folio Index)*
**Primary Inspirations:** Utsubo (`HOLD TO INTERACT` radial progress ring) + Oaksun (sticky card stacking & tactile menu) + Karman (`01–04` outlined index overlay)

- **Deep Interactive Hero Specimen:**
  - The Hero Specimen works in two tactile depths:
    1. **Quick Trace (Hover / Tap):** Selecting any of the 4 dimensions (`Measurement`, `Conditions`, `Source`, `Review`) animates the SVG proof-thread and expands the matching Evidence Card.
    2. **Deep Inspect (Hold or Click Toggle with Radial SVG Ring):** An interactive `"Inspect Extraction"` control features an Utsubo-inspired **SVG radial progress ring** (`stroke-dashoffset`). Clicking or holding smoothly flips/unfolds the Paper Excerpt Plate into a **Vector Table + Coordinate Overlay** (previewing exact row/column extraction anchors right inside the Hero without leaving the fold!).
- **Navigation & Section Transitions:**
  - A persistent minimalist header pairs with a **Folio Index button** (`01 / 08`) that opens a full-viewport mineral-vellum **Archival Index Overlay** (`01`–`08` outlined `IBM Plex Mono` numerals beside `Newsreader` chapter titles, inspired by Karman's overlay menu), with smooth `ScrollToPlugin` chapter jumps.
  - *The Process* (5 stages) and *Traceability* use restrained **sticky stacking plates** (`Oaksun`/`MindMarket` pattern on desktop, stacked linearly on mobile) so each verification layer locks visually atop the previous one.
- **Why It Fits EvidenceLedger:** Delivers genuine Awwwards-level tactile delight while staying 100% grounded in paper provenance—letting researchers "peel back" a claim inside the hero itself.

---

## Recommendation for Next Step

These three concepts are **mutually compatible** and can be combined selectively—for example:
- **Hero Stage:** Concept 1's *Architectural 1px Grid + Quiet 2D Canvas Cadence Field + Caliper Reticle* combined with Concept 3's *Dual-Layer Excerpt/Table Inspection*.
- **Full-Page Flow:** Concept 2's *Continuous Proof Spine (`DrawSVG` across all 8 chapters)* + Concept 3's *Archival Folio Index Overlay (`01–08`)*.

Please review this audit and let me know which concept (or combination) you want to adopt before we update `docs/DESIGN_DIRECTION.md` / `docs/MOTION_SYSTEM.md` and resume Hero refinement.
