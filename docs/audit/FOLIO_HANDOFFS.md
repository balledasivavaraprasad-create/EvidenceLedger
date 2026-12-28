# Living Folio — navigation, reading and motion refinement

19 December 2026. Branch: `codex/folio-handoffs`, based on preview `5b9addd`.

The six live-review findings were the primary requirements. The attached review supplied supporting evidence and additional candidates; it was not treated as authorization to rebuild the product or alter backend behaviour.

## Implemented

- Chapter index focuses Close, opens at the beginning, keeps its header/footer stationary while its list scrolls, and restores the trigger on dismissal. Selecting a chapter instead transfers focus to its destination heading.
- The logo returns to the opening title. **Try a sample** and **Skip Film** lead to the evidence demonstration. One chapter list generates numbers across navigation, film captions and subsequent sections. Repeated jumps overwrite the previous tween; wheel input interrupts it and route changes clean it up.
- The sample starts collapsed. The claim and citation remain stationary; the cited abstract excerpt opens immediately underneath, followed by scope and limitations. Finding and original excerpt are distinguished. No unsupported memory-waste percentage or stitched quotation. Source checked against [Kwon et al., arXiv:2309.06180](https://arxiv.org/abs/2309.06180).
- The opening uses the existing gutter, transparent editorial composition and one explanatory sentence. At 856 × 888 the title moves from y=538 to y=336; at 390px, y=422 to y=314.
- Film captions share a default left reading lane; Conditions keeps its right-hand composition. Whole-caption entrances/exits use consistent movement, longer reading plateaus and stable text scale.
- Sign-in uses two actual columns instead of oversized gaps across twelve grid columns. Narrow navigation wraps; copy reads **Back to EvidenceLedger**.
- Sidebar uses a porcelain selection surface within obsidian, with matching mobile styling and reversible native-dialog transitions. Touch command search is available in the mobile header; long handles and notification counts no longer compete with the page title.
- Composer order is question → mode → optional structure → submission. The placeholder is short and example questions remain explicit actions. Small Quick Research and header symbols are simpler.
- Workspace citation previews are inline disclosures, avoiding detached centered popovers. The evidence drawer leads with the original source; claim coordinates are disclosed separately. Close controls are 44px and status badges do not split across lines.

## Cinematic reliability

Retained the existing scroll/pin engine and optimized assets. Canonical mobile frame indices avoid decoding the same image under several indices. The decode working set fits the texture cache; requests are bounded, uploads are paced, and async work is cancelled on teardown. Missing media has bounded retries and retains the readable poster opening. Dynamic source expansion and reduced-motion changes refresh chapter geometry after layout settles.

Local Chromium measurements: mobile startup remains **456,874 bytes**, matching the previous ~457KB baseline; warm frame transfer is **4,200 bytes** at 390px. At 1440px, cold frames total **1,782,868 bytes**, warm **5,100 bytes**. Reduced motion requests zero film frames. Idle decode checks settle at zero after forward/reverse scrubbing.

These are transfer/decode measurements, not physical-device frame-rate claims. The old preview also settled after the tested headless scrub; those runs do not independently prove a hardware-GPU smoothness improvement. See [local measurements](folio-handoffs/performance-local.json) and [live preview measurements](folio-handoffs/performance-preview.json).

Live Vercel preview (fresh unauthenticated contexts, WebGL2 active, 5-second startup observation): **456,274 bytes / 12 frames** cold and **3,600 bytes** warm at 390 and 856px; **1,781,668 bytes / 13 frames** cold and **3,900 bytes** warm at 1440px. No page exceptions during the public flows. The reduced-motion live smoke requests zero film frames.

## Verification

- Lint, TypeScript and production build pass; 15 unit tests pass.
- 15 Playwright tests pass, including axe checks, menu focus and reopening, inline source visibility, stable citation position, rapid toggles, reduced motion, repeated chapter jumps, wheel interruption, missing-media fallback, command IME/focus and mobile navigation reversal.
- Landing, authentication and workspace checked for horizontal overflow at 320, 390, 768, 856, 1024, 1440 and 1920px.
- No new dependencies, backend changes or scientific data. Existing Arc Kbd integration and Transitions.dev recipe remain; custom glass and SVG work are not described as official library components.

## Visual evidence

| Surface | Before | After |
| --- | --- | --- |
| Phone opening | [390px](folio-handoffs/before-landing-390.png) | [390px](folio-handoffs/landing-390.png) |
| Tablet opening | [856px](folio-handoffs/before-landing-856.png) | [856px](folio-handoffs/landing-856.png) |
| Desktop opening | [1440px](folio-handoffs/before-landing-1440.png) | [1440px](folio-handoffs/landing-1440.png) |
| Chapter index | [390px](folio-handoffs/before-index-390.png) | [390px](folio-handoffs/index-390.png) |

Before captures use the exact `5b9addd` public preview at the same 888px viewport height. Public after captures use the follow-up Vercel preview. Authenticated workspace screenshots use clearly labelled API fixtures, not live research results.

- [Phone evidence reveal](folio-handoffs/sample-390.png), [tablet](folio-handoffs/sample-856.png), [desktop](folio-handoffs/sample-1440.png).
- [Preserved Conditions composition](folio-handoffs/conditions-1440.png).
- [Desktop sign-in](folio-handoffs/signin-1440.png), [phone](folio-handoffs/signin-390.png).
- [Desktop workspace](folio-handoffs/workspace-1440-fixture.png), [phone workspace](folio-handoffs/workspace-390-fixture.png), [mobile sidebar](folio-handoffs/sidebar-390-fixture.png).
- [Phone public-workflow recording](folio-handoffs/public-phone-390.webm).

## Limits

Physical iPhone Safari/Android frame pacing and assistive-technology reading remain unverified. Browser automation does not substitute for that device pass. Authenticated screenshots and automated research flows use fixtures; real OAuth/provider execution was not exercised or modified. The existing main-chunk warning remains (~545KB minified / 178KB gzip). No merge into main or production deployment.
