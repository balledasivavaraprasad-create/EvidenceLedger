# EvidenceLedger — landscape landing concept

19 December 2026. Branch `codex/landscape-concept`. Implementation commit `ef36904`.

A separate concept at **`/concept/landscape`**. The current `/` landing, dashboard, authentication implementation and backend are preserved. Nothing has been merged into main or promoted to production.

## Direction from the supplied video

Reviewed the complete 12.67-second `Important.mp4` reference using sampled frames, including its opening, transitions, horizontal sequence and closing composition.

- **0–2 seconds:** centred capsule navigation and typography, warm cloud banks, illustrated alpine scenery and floating glass tiles. Recreated with original landscape, portrait, cloud and forest assets.
- **2–4 seconds:** ticket silhouettes and layered forest/glass handoff. EvidenceLedger uses finding/source/conditions content in place of the reference's company metrics and affiliations.
- **5–9 seconds:** oversized numbered research steps, driven by a pinned horizontal GSAP sequence on desktop. Phones/tablets get native swipe navigation and 44px controls. Reduced motion gets all steps in ordinary vertical reading order.
- **10 seconds:** a large glass invitation over the landscape and an olive footer.

The brand, copy and illustrations are original to this concept. The reference's video framing and loop edit are not copied into the website.

## Interaction and implementation

Native scrolling, with existing GSAP/ScrollTrigger infrastructure for parallax, reveals and the desktop horizontal sequence. Cloud, landscape, forest and text layers have independent depth. There is no replacement video/frame loader, new animation engine or dependency.

Jumps are owned and interruptible by wheel, touch, keyboard and motion-preference changes. Repeated selections settle on the last choice. Font swaps do not abort a jump. Source disclosure keeps the claim stationary; opening it updates subsequent scroll geometry. Public CTAs use the existing authentication routes.

The page is lazy-loaded, and CSS is scoped to the concept. Its route chunk is approximately **4.08KB gzip**, plus **4.23KB gzip** CSS. Existing main-bundle warning remains (~545KB minified).

All illustration masters were generated for this concept and optimized to WebP. Phone composition uses its own portrait asset rather than an enlarged panoramic crop. No source metrics, citations, affiliations or backend progress were invented. The paper example reuses the previously checked Kwon et al. finding and short abstract excerpt, with limitations and a [direct paper link](https://arxiv.org/abs/2309.06180).

## Verification

- Lint, TypeScript and production build pass.
- **15 unit tests and 19 Playwright tests pass**, including existing landing/auth/workspace regressions.
- Concept tests cover 320, 390, 768, 856, 1024, 1440 and 1920px; opening controls, horizontal overflow, one-tap supporting source, stable claim position, rapid disclosure, desktop reversal, physical-input interruption, touch-sized controls, keyboard focus and reduced motion.
- Axe checks report no serious or critical findings in the tested reduced-motion concept.
- No `/frames/` requests occur on the new route. [Live resource measurements](landscape-concept/performance-preview.json) are included.

## Live preview measurements

Fresh unauthenticated Chromium contexts returned HTTP 200 at the concept URL. Both phone and desktop source/step workflows completed without page exceptions; reduced-motion keyboard disclosure also passed.

| Width | Cold illustration transfer | Warm illustration transfer | Observed FCP cold / warm |
| --- | ---: | ---: | ---: |
| 390px | 487,670 bytes | 900 bytes | 1976 / 172ms |
| 1440px | 448,722 bytes | 900 bytes | 572 / 256ms |

One observation per viewport with a 3.5-second startup window, no CPU/network throttling. These timings include preview access/navigation and are not a device benchmark or a frame-rate guarantee. Native image caching reuses the landscape in the closing section.

## Visual review

| View | Desktop | Tablet | Phone |
| --- | --- | --- | --- |
| Opening | [1440px](landscape-concept/hero-1440.png) | [856px](landscape-concept/hero-856.png) | [390px](landscape-concept/hero-390.png) |
| Tickets and forest | [1440px](landscape-concept/overview-1440.png) | [856px](landscape-concept/overview-856.png) | [390px](landscape-concept/overview-390.png) |
| Source example | [1440px](landscape-concept/source-1440.png) | [856px](landscape-concept/source-856.png) | [390px](landscape-concept/source-390.png) |
| Research sequence | [1440px](landscape-concept/process-second-1440.png) | [856px](landscape-concept/process-second-856.png) | [390px](landscape-concept/process-second-390.png) |
| Closing glass | [1440px](landscape-concept/invitation-1440.png) | [856px](landscape-concept/invitation-856.png) | [390px](landscape-concept/invitation-390.png) |

[Desktop recording](landscape-concept/landscape-1440.webm) · [Phone recording](landscape-concept/landscape-390.webm)

These are automated Chromium recordings, with touch emulation on phone. Physical iOS/Android frame pacing and assistive-technology reading remain unverified. The concept's visual direction is ready for review before any dashboard application or replacement of the current landing.
