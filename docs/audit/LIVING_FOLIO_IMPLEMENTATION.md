# Living Folio frontend refinement

Implementation branch codex/living-folio-refinement, based on takeover commit 13d99e2.

## Delivered changes

- Replaced the composite PagedAttention quotation with an explicitly labeled source summary. Removed the unsupported under-4% assertion and attributed the throughput comparison to vLLM.
- Distinguished failed, partial, insufficient-evidence, completed, cancelled and active outcomes in archive distribution. Loading/error states now precede chart rendering. Empty histories avoid an additional empty analytics panel.
- Converted the command palette to a native modal dialog with background isolation, focus containment, restoration, scroll locking, Escape cancellation and selected-row scrolling. List items use ordinary interactive semantics. IME input is ignored by command key handlers.
- Protected research submission during composition and pending mutations. Resizing follows controlled question changes, including template selection.
- Corrected the crowded tablet header by progressively hiding redundant actions. Collapsed sidebar includes account routes. Mobile navigation uses a native dialog and restores focus.
- Implemented a desktop source drawer and a mobile sheet using the existing traceability API. Claim, measurement, conditions, source coordinates, source text/table and review capabilities remain accessible. Container transitions and safe-area padding accompany the responsive presentation.
- Added progressive disclosure for citation supporting passages and the dashboard evidence guide. Removed decorative minimum-fill bars from zero-count metrics.
- Replaced saturated cool interface colors throughout components, canvas charts, hover styles and focus states with graphite roles and brass focus cues. Preserved green and warning/error distinctions.
- Applied Newsreader to the landing headline, workspace titles and authentication headings. Unified reading surfaces, interaction timing, touch behavior and reduced-motion overrides across the shared shells.
- Added the source specimen to the landing chapter model and aligned nine-chapter navigation.
- Removed unused GSAP plugins and retained plugins required by the existing motion implementation.
- Replaced the film's full background download with sparse anchors plus on-demand nearby frames. Added responsive 960px WebP frames at every fifth source frame, retaining the final frame. Mobile requests map to these assets, with existing frame interpolation retained. Original desktop assets remain available on demand. Compressed frame cache is limited to 64 entries with distant non-anchor eviction.
- Added a reproducible responsive-asset generator at scripts/build-responsive-frames.mjs.

Backend contracts and application data paths were preserved. Verification used existing fixture APIs for authenticated screens. No fixture data was added to the delivered application.

## Performance measurements

Measurements use the same local Vite environment as the takeover baseline. They describe this browser run, rather than production-network or physical-device performance.

| Measurement | Takeover baseline | Refined |
| --- | --- | --- |
| Opening mobile film requests | 300 | 14 |
| Opening mobile film transfer | 46,380,648 bytes | 456,874 bytes |
| Opening mobile film transfer reduction | — | Approximately 99.0% |
| Warm mobile film transfer | Not captured | 4,200 bytes |
| Local cold DOMContentLoaded | Not captured | 266.7 ms |
| Local warm DOMContentLoaded | Not captured | 52.8 ms |
| Reduced-motion film requests/canvases | 0 / 0 | 0 / 0 |
| Main production JavaScript chunk | 565.31 kB, gzip 188.01 kB | Approximately 534.4 kB, gzip 174.6 kB |
| Dashboard width at 768px | 772px | 768px |

The responsive asset set contains 61 WebP images totaling approximately 2.4 MB. Opening transfer excludes assets fetched later as the visitor scrolls. Fast jumps retain sparse scene anchors while nearby frames arrive.

WebP preserves the existing decode path and browser compatibility. AVIF was considered but not encoded or benchmarked in this session. Responsive sizing and progressive delivery addressed the measured transfer issue without introducing a runtime codec or animation dependency.

## Verification

Lint, TypeScript, 15 unit tests, production build and five Chromium Playwright tests passed. The added regressions cover archive outcome separation, palette focus containment, Escape and composing Enter. Existing authentication, two-factor, research execution and condition-comparison flows remain covered by the fixture-based suite.

Playwright runs axe checks on landing, authentication, dashboard, comparison and the open command palette, rejecting serious and critical findings. The build still emits a main-chunk size warning.

Browser layout checks sampled dashboard, discovery, history, memory, security and sign-in at 390, 768, 1024 and 1440px. All 24 sampled combinations reported no document-width overflow. Additional captures cover public film scenes, results and evidence inspection. Desktop drawer geometry measured 736px wide at the right edge. Mobile sheet measured the full 390px width with a 90px top inset in a 900px viewport.

See [verification output](living-folio-refinement/verification.txt), [layout and cold/warm measurements](living-folio-refinement/final-observations.json) and [drawer and reduced-motion measurements](living-folio-refinement/extra-observations.json).

## Before and after

The before captures are retained in the takeover audit. Authenticated captures use test fixtures in both versions.

| Surface | Before | After |
| --- | --- | --- |
| Desktop landing | [Before](living-folio-takeover/landing-1440.png) | [After](living-folio-refinement/landing-final-1440.png) |
| Mobile landing | [Before](living-folio-takeover/landing-390.png) | [After](living-folio-refinement/landing-final-390.png) |
| Desktop dashboard | [Before](living-folio-takeover/dashboard-fixture-1440.png) | [After](living-folio-refinement/dashboard-final-1440.png) |
| Tablet dashboard | [Before](living-folio-takeover/dashboard-fixture-768.png) | [After](living-folio-refinement/dashboard-final-768.png) |
| Mobile dashboard | [Before](living-folio-takeover/dashboard-fixture-390.png) | [After](living-folio-refinement/dashboard-final-390.png) |
| Mobile evidence reader | [Before](living-folio-takeover/trace-fixture-390.png) | [After](living-folio-refinement/trace-fixture-390.png) |
| Results | [Before](living-folio-takeover/results-fixture-1440.png) | [After](living-folio-refinement/results-fixture-1440.png) |
| History | [Before](living-folio-takeover/history-fixture-1440.png) | [After](living-folio-refinement/history-fixture-1440.png) |

Authentication captures are available for [desktop](living-folio-refinement/signin-final-1440.png), [tablet](living-folio-refinement/signin-final-768.png) and [mobile](living-folio-refinement/signin-final-390.png).

## Component-library decisions

The nine-resource source, license and dependency evaluation is recorded in the [takeover resource register](LIVING_FOLIO_TAKEOVER.md#component-resource-audit). This implementation uses the existing React/native-dialog/GSAP stack. No official external-library source was integrated or relabeled.

| Resource | Decision |
| --- | --- |
| beUI | Its richer prompt source requires Motion, Floating UI and helpers. Fixed the existing composer directly for its current research inputs. |
| Liquid Glass UI | Official WebGL glass engine adds a second rendering responsibility around the film. Retained bounded CSS material treatment. |
| Transitions.dev | Retained the existing custom animation approach and added responsive container motion. No official source attribution claimed. |
| EvilCharts | MIT source is available. Existing status counts need semantic HTML bars and explicit labels, so corrected those without adding a chart engine. |
| BoardUI | Free source retrieval is documented separately from Pro. Fixed sidebar/modal behavior using existing primitives. |
| Bencho | Kept the chapter navigator appropriate to discrete research chapters. No borrowed scrubber source. |
| Arc UI | Free core is documented as MIT. Native dialogs supplied the required focus containment and background isolation without adding Motion dependencies. |
| Kobra | Command source is available, with reuse terms needing exact confirmation before copying. Repaired the existing command implementation. |
| HorizonX | Subscription assets remained a reference resource. No paid asset dependency was introduced. |

These are implementation decisions based on the current interactions and dependency cost. Custom components in this branch remain custom components.

## Remaining limits and review scope

- Physical iOS/Android, Windows GPU behavior and Safari/Firefox frame pacing require device review. No 60/120fps guarantee is made.
- The reduced responsive sequence needs independent visual review during fast scrolls, particularly on high-density phones. Large desktop originals can still be requested as scenes are explored.
- The main bundle remains above Vite's 500 kB warning threshold.
- Local fixture coverage does not establish live authenticated backend behavior, provider availability or real research completion. No account credentials were supplied for that verification.
- The screenshots sample screen sizes and states. They do not establish every combination of long user content, provider errors, empty responses and interruption timing.
- Broader aesthetic decisions remain suitable for Bit's independent review. This pass refines the inherited film and shared product system. It does not establish an award or an independently rated Apple-level result.

Application changes and this report are committed on the refinement branch. Production deployment and merging into main remain subject to the user's approval.
