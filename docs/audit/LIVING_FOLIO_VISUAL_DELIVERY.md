# Living Folio visual delivery

Branch codex/living-folio-visual, based on a2e0b9a. Application remains local for review.

## Visible transformation

- The landing masthead now sits directly in the film composition with large editorial typography, staggered headline reveals and scroll-triggered section headings. The floating navigation has restrained glass depth and an active chapter underline.
- The workspace replaces the large black console with an editorial heading and a porcelain composer. Question entry expands on focus, quick/deep selection uses a raised segmented surface, and example questions remain available through disclosure.
- Sidebar selection, page entrances, pointer feedback and source panels share restrained timing. Reduced motion disables choreography and costly transparency. Mobile glass uses an opaque fallback.
- Command search uses a translucent foreground surface, readable results and platform-aware keycaps.
- Real execution events appear as a connected activity timeline. Technical counts are available through Research details, preserving actual backend states and values.
- Supporting passages explicitly attached to citations open in native popovers with Escape/outside dismissal. Browsers without popover support receive an inline disclosure. The source drawer retains full inspection and curator capabilities.
- Authentication now pairs an editorial Obsidian introduction with a light Porcelain form. The decorative traceability diagram was removed. The same shells and type system carry through discovery, history, memory, comparison and settings.

## Actual official integrations

| Implementation | Source and license | Integration |
| --- | --- | --- |
| Arc Kbd | [Official free component](https://uiarc.dev/components/kbd), retrieved from https://uiarc.dev/r/kbd.json. [MIT repository license](https://github.com/kuratlielia/uiarc/blob/8302b52ed9dc79ae7ca699b158a98dfdf09656f7/LICENSE). | Official TSX and CSS module copied intact into src/components/vendor/arc. Used by workspace command entry and palette Escape feedback. Platform detection and pressed-key feedback replace static shortcut text. No package dependencies added. |
| Transitions.dev Panel reveal | [Official recipe](https://github.com/Jakubantalik/transitions.dev/blob/cb28b017e304859116f47d4758e429fe27b69ba7/cli/free/panel-reveal.md), with [upstream license](https://github.com/Jakubantalik/transitions.dev/blob/cb28b017e304859116f47d4758e429fe27b69ba7/LICENSE). | Published CSS copied into src/styles/vendor/panel-reveal.css. Palette and citation preview use its data-open contract. Documented variables tune travel to 14px and blur to zero. License permits shipping transitions inside a product and restricts redistribution as a competing library. |

Both license notices are retained beside the source. The Arc registry response was retrieved during this implementation. Its repository license reference is pinned above. Custom glass materials, GSAP choreography, sidebar, timeline and native citation popover remain custom implementations.

## All nine resource decisions

| Resource | Result and specific reason |
| --- | --- |
| [beUI](https://beui.dev/about) | MIT source is available. Inspected Aspect Ratio registry source and prior Prompt Input source. Both introduce Motion, with the prompt composition also involving Floating UI/helpers. Chose GSAP and native input behavior to avoid a competing motion engine. |
| [Liquid Glass UI](https://liquidglass.onemorethink.dev/r/button.json) | Inspected official button registry. Its four source files include a large DOM snapshot/WebGL engine and require @ui-sdk/core and @ui-sdk/react beta packages. Kept glass as a bounded CSS material around existing accessible controls. No Liquid Glass UI integration claimed. |
| [Transitions.dev](https://github.com/Jakubantalik/transitions.dev) | Integrated the licensed published panel recipe. |
| [EvilCharts](https://github.com/legions-developer/evilcharts) | MIT source uses Recharts/ECharts and shadcn composition. Archive currently needs labeled status counts, so adding another chart engine would increase dependencies for a small status distribution. Retained truthful accessible bars and added keyboard count feedback. |
| [BoardUI](https://www.boardui.com/components/sidebar) | Free MIT sidebar is available. The inspected implementation uses its dashboard primitives and Remix icons. Replacing the existing dialog-aware rail would add overlapping primitives and a second icon system. Retained the working rail with new visual composition. |
| [Bencho](https://bencho.dev/blocks/scrubber) | Official chapter scrubber is explicitly included with Bencho Pro. No purchased source was used. |
| [Arc UI](https://uiarc.dev/components/kbd) | Integrated the official free Kbd component without Motion or new dependencies. |
| [Kobra](https://kobra.systems/components/command-menu) | Command Menu is in the free collection. Its implementation composes Base UI primitives and the Kobra token/control system. Retained the existing native modal palette to preserve focus behavior without an overlapping overlay stack. [Terms](https://kobra.systems/terms) distinguish free components from licensed paid source. |
| [HorizonX](https://horizonx.so/) | Subscription assets remain a visual reference. No purchased source or asset rights were established. |

No dependencies were added to package.json or package-lock.json.

## Visual evidence

Authenticated screenshots use API fixtures, including the citation preview. Sign-in and registration were captured with a signed-out fixture. Film imagery uses the actual local assets.

| Surface | Previous refinement | Current |
| --- | --- | --- |
| Landing desktop | [Before](living-folio-refinement/landing-final-1440.png) | [After](living-folio-visual/landing-1440.png) |
| Landing mobile | [Before](living-folio-refinement/landing-final-390.png) | [After](living-folio-visual/landing-390.png) |
| Dashboard desktop | [Before](living-folio-refinement/dashboard-final-1440.png) | [After](living-folio-visual/dashboard-1440.png) |
| Dashboard tablet | [Before](living-folio-refinement/dashboard-final-768.png) | [After](living-folio-visual/dashboard-768.png) |
| Dashboard mobile | [Before](living-folio-refinement/dashboard-final-390.png) | [After](living-folio-visual/dashboard-390.png) |
| Evidence mobile | [Before](living-folio-refinement/trace-fixture-390.png) | [After](living-folio-visual/evidence-390.png) |

Additional captures show [glass commands](living-folio-visual/command-1440.png), [citation preview](living-folio-visual/citation-1440.png), [login](living-folio-visual/signin-1440.png), [mobile login](living-folio-visual/signin-390.png), [registration](living-folio-visual/signup-1440.png), [results](living-folio-visual/results-1440.png) and [history](living-folio-visual/history-1440.png).

## Verification and performance

- Lint, TypeScript, all 15 unit tests and production build passed.
- Full Playwright run passed three scenarios and caught an authentication-heading visibility regression. Removed the stale selector after deleting the auth diagram. Both affected scenarios passed on targeted rerun. All five scenarios therefore passed across the full run and recovery run.
- After adding native citation previews, all four workspace unit tests passed again. Browser interaction confirmed that the preview opens and Escape closes it.
- Focused axe checks found zero serious/critical violations in the open palette, signed-out login and registration. Existing Playwright axe checks cover landing, dashboard and comparison.
- Dashboard, results and history had no document-width overflow at 1440, 768 and 390px.
- Opening mobile film transfer remains 14 frames and 456,874 bytes cold, with 4,200 transferred bytes warm. The cinematic loader and responsive image set were preserved.
- The build retains Vite's main-chunk size warning. Device GPU frame pacing and physical Safari/Android validation remain outside the local Chromium measurements.
- Successful real authenticated provider execution was not established by fixture-based UI verification.

Evidence includes [full check output](living-folio-visual/full-checks.txt), [authentication recovery](living-folio-visual/auth-recheck.txt), [workspace regression](living-folio-visual/citation-test.txt), [browser observations](living-folio-visual/visual-verification.json), [performance measurements](living-folio-visual/performance.json) and [final build output](living-folio-visual/build.txt).

Further aesthetic adjustments can follow Bit's independent review. Production deployment and merging into main await approval.
