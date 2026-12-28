# Living Folio takeover review

Reviewed on 18 December 2026 against release candidate d1f66be.

## Scope and branch state

The local checkout was clean on release/living-folio. Fetching origin/main and origin/release/living-folio confirmed d1f66be as the current candidate. The merge base and main tip were both 59f0ebb. The candidate is seven commits ahead with zero commits behind main.

The candidate changes 12 files, with 622 insertions and 45 deletions. Backend files, API contracts, package.json and package-lock.json are identical to main. Review notes and evidence are on codex/living-folio-takeover, branched directly from the candidate.

This review completes takeover and establishes refinement priorities. Application implementation is still the audited candidate.

## Modification register

| Commit | Change | Assessment |
| --- | --- | --- |
| 33a3459 | Newsreader, IBM Plex Sans and IBM Plex Mono loaded in index.html and mapped to typography tokens. CSS gains borders, durations, easing and panel entrance keyframes. GSAP gains instant/panel durations and revised UI duration. | Editorial typography is available, but many screens still use explicit sans headings and legacy colors. CSS and GSAP timings remain partly independent. |
| 801a731 | Hover/focus labels added to chapter dots with new active colors. | Useful orientation improvement. The control remains a dot navigator. Bencho's magnifying ruler and scrub interactions are absent. |
| e7721fc | Sidebar collapse state, icon navigation, desktop collapse controls, global Cmd/Ctrl+K binding and custom command palette. | Functional navigation foundation. Focus containment, modal dismissal and command semantics need refinement. |
| 32649a8 | Research composer changes from input to textarea with input-event height adjustment, Enter submission and Shift+Enter newline. Dark surfaces replace decorative orbs. | Useful editing improvement. Composition input, programmatic resizing and request concurrency need attention. |
| 678684e | Summary changes to 17px Newsreader with 70ch maximum measure. Traceability content gains an entrance animation class. | Better reading surface. The traceability container still uses the centered shared ModalDialog. |
| b89c5b7 | Custom lazy-loaded run distribution component added above history lists. | Uses actual run statuses from the API, but classifies failed and insufficient-evidence runs incorrectly. The implementation uses HTML bars. |
| d1f66be | CODEX_HANDOVER.md added. | Helpful transfer document. Some implementation descriptions exceed what the code delivers. |

The film optimizations, Obsidian/Porcelain base colors, and InteractiveProofSpecimen were already present on main at 59f0ebb. They belong to the inherited foundation and are outside the seven candidate commits.

The claim that the archive component is an SVG visualization is inaccurate. Its bars are div elements with CSS widths. The claim that traceability became a desktop drawer/mobile sheet is also inaccurate. Only its loaded inner content received the new animation class.

## Verification and evidence

- Existing local backend at 127.0.0.1:8100 returned ready with database connected. Existing Docker services were already healthy.
- Started Vite at http://127.0.0.1:5173 using installed dependencies and the existing API proxy.
- Lint and TypeScript checks passed. All 14 unit tests and four existing Chromium end-to-end tests passed.
- Production build passed. Vite reports a 565.31 kB main JavaScript chunk, approximately 188.01 kB gzip, and emits its 500 kB warning.
- Public landing reviewed with the real local backend at widths 1440, 768 and 390. No JavaScript page errors were recorded during those landing captures.
- Workspace screenshots use the repository's existing e2e response fixtures. They cover dashboard, search, archive, evidence and security at all three widths, plus projects, profile, memory, results and sign-in at desktop/mobile widths. Fixtures remain outside the application implementation.
- Fixture coverage is incomplete for some secondary APIs. Those screens establish layout/error-state evidence, without establishing successful live backend behavior.
- Existing e2e tests verify mocked auth, research and comparison paths. They do not establish production authentication, real research execution, frame rate, device GPU memory use or performance on Safari/Firefox.
- Browser focus traversal, Escape behavior, composition Enter, responsive overflow, source modal geometry and resource timing were separately exercised.
- Public reduced-motion mode requested zero film frames and rendered zero film canvases.

A fresh 390px browser visit fetched all 300 film frames while the page remained at its opening position. Resource Timing recorded 46,380,648 transferred bytes, approximately 46.4 MB. Earlier buffered captures contain only 187 entries because the browser resource buffer filled. Use extra-observations.json for the complete cold-visit count.

## Component resource audit

No integration of official component source from these nine resources could be established in the candidate. This conclusion uses the actual implementations, imports, lockfile, absent registry/configuration records and handover's pattern-adaptation descriptions. Copy-paste libraries need no named runtime dependency, so package absence alone is insufficient evidence.

| Resource | Candidate implementation | Official retrieval path reviewed | Refinement decision |
| --- | --- | --- | --- |
| [beUI](https://beui.dev/components/agents/prompt-input) | Custom textarea and key handler inside DashboardPage. | [Agent guide](https://beui.dev/llms.txt) documents shadcn @beui install slugs, component metadata and raw-source endpoints. The prompt-input metadata lists Motion, Floating UI and helper dependencies. | Compare official resizing, composition and send/stop behavior with requirements before adopting a component. Current implementation is a pattern adaptation. |
| [Liquid Glass UI](https://liquidglass.onemorethink.dev/docs) | Custom CSS panel materials and desktop pill blur. | [Installation](https://liquidglass.onemorethink.dev/docs/installation) provides a shadcn registry and manual source copy. Official components use a WebGL2 glass engine. | Keep dense evidence surfaces readable. Evaluate one bounded navigation control if official glass produces a measurable visual improvement within the performance budget. CSS gradients do not establish integration. |
| [Transitions.dev](https://transitions.dev/) | Two local CSS entrance keyframes. | Official [Panel Reveal studio](https://transitions.dev/studio.html?lib=panel-reveal) exposes the referenced transition. | Treat as inspiration until specific retrieved source and reuse terms are recorded. Implement interruption, exit and reduced-motion behavior consistently. |
| [EvilCharts](https://evilcharts.com/) | Local HTML status bars with hover count. | [Official repository](https://github.com/legions-developer/evilcharts), whose LICENSE was checked as MIT. Library uses Recharts/ECharts patterns. | Correct status semantics first. Evaluate a real official chart when it improves evidence comparison or archive exploration enough to justify dependencies. |
| [BoardUI](https://www.boardui.com/) | Local width-toggle sidebar and duplicated collapsed navigation. | [Installation](https://www.boardui.com/installation) documents boardui init/add and manual source copying, with separate paid components. | Review a free sidebar's responsive and focus behavior before deciding on integration. Current collapse implementation is custom. |
| [Bencho](https://bencho.dev/blocks/scrubber) | Existing dot navigation with hover/focus title pills. | Official chapter-scrubber page describes ruler ticks, magnification, title transitions and scrubbing. Source/terms require further confirmation before incorporation. | Evaluate the full control against eight chapters and touch use. The existing dots should be described accurately. |
| [Arc UI](https://uiarc.dev/components/dialog) | Local citation toggle and shared native ModalDialog. | [Official agent documentation](https://uiarc.dev/llms.txt) documents @uiarc/dialog and registry installation. Free core is described as MIT, with Pro items under separate terms. | Strong candidate for accessible overlay behavior if source review supports the dependency cost. Current code is custom. |
| [Kobra](https://kobra.systems/components/command-menu) | Local command palette with search and route navigation. | Official Command Menu page exposes component source and shadcn-oriented composition. Specific reuse terms need recording before import. | Compare official behavior with the focus defects below. Current palette does not establish source integration. |
| [HorizonX](https://horizonx.so/) | Art-direction reference according to handover. | Official site presents a subscription asset library. | Keep as a visual reference. No purchased source or assets were established in the candidate. |

No components were installed during takeover. A future source integration should record the upstream URL/version, selected free component, license, required attribution and dependency impact. Evaluate all nine resources as a reference pool, selecting components that improve the specific interaction.

## Ordered refinement backlog

P0 addresses evidence reliability. P1 addresses interaction correctness, accessibility and performance. P2 addresses visual composition and product refinement.

| ID | Priority | Evidence and location | Required refinement and acceptance |
| --- | --- | --- | --- |
| LF-01 | P0 | src/components/cinema/InteractiveProofSpecimen.tsx:109. The quoted sentence combines near-zero waste, an under-4% statement and throughput language. The paper's abstract attributes throughput to vLLM and uses different wording. | Replace with a precise short source quotation and location, or explicitly present a paraphrase. Verify numeric claims, system attribution and experimental conditions independently. The reader must be able to locate each claimed excerpt in the cited version. |
| LF-02 | P0 | src/components/workspace/ArchiveAnalyticsChart.tsx:32. Failed runs enter Partial. insufficient_evidence falls into Queued/Running. | Explicitly map every ResearchRunStatus, with distinct failed and insufficient-evidence outcomes. Counts must sum to input length. Preserve truthful loading, error and empty states instead of displaying an empty archive while a request is unresolved. |
| LF-03 | P1 | src/components/ui/CommandPalette.tsx:131,153,171. Tabbing beyond the command list reaches the page behind the modal. Escape only works from the input. After focus escapes, Escape leaves the palette open. | Contain focus, restore the invoking control, lock background interaction/scroll and handle Escape throughout the overlay. Use correct combobox/listbox relationships or an appropriate semantic command list. Selected rows should remain in view during keyboard navigation. |
| LF-04 | P1 | src/pages/app/DashboardPage.tsx:200. Synthetic composing Enter navigated to a research result. Resize executes only during onChange. | Respect IME composition, prevent duplicate pending submissions and resize for templates, resets and loaded values. Verify Enter/Shift+Enter and long input without accidental execution. These are targeted interaction fixes, not reasons to add a new framework. |
| LF-05 | P1 | src/components/workspace/AppShellLayout.tsx:380. At 768px, document width is 772px. Header actions and Enable 2FA overflow the right edge. Public Folio and security labels wrap awkwardly. | Reduce visible actions progressively and preserve accessible navigation. No horizontal overflow at 390,768,1024,1440 or with long account handles. |
| LF-06 | P1 | src/components/cinema/CinematicFrameCanvas.tsx:601. Full 300-frame background fetch on mobile transfers approximately 46.4 MB. | Bound prefetch to visible/nearby scenes, use device-appropriate asset sizes and evict unused frames. Retain a static fallback and reduced-motion behavior. Record cold-load transfer, frame pacing and memory on representative mobile hardware before claiming 60/120fps. |
| LF-07 | P1 | src/components/workspace/TraceabilityDrawer.tsx:63,82 and src/components/ui/ModalDialog.tsx:63. Browser geometry confirms a centered 704px desktop modal and 359px mobile modal. | Choose a deliberate evidence inspection container. A desktop drawer should retain the result context. A mobile sheet should respect safe areas, focus and scroll containment. Animate the container and dismissal as well as loaded content, with interrupted/reduced-motion paths verified. |
| LF-08 | P1 | src/components/workspace/AppShellLayout.tsx mobile overlay and collapsed rail. Mobile navigation is a custom aside overlay. Collapsed rail omits account links and has duplicate expansion controls. | Bring mobile overlay behavior to the same focus/dismissal standard. Ensure account/security routes remain discoverable in collapsed mode and remove redundant controls. Verify shortcut conflicts with other open modals. |
| LF-09 | P2 | src/index.css:16,34,307 and widespread hardcoded #2563EB/#60A5FA. Blue accents, old slate colors and old glows remain alongside new colors. | Consolidate active, hover, focus, status, chart and canvas colors through shared roles. Respect the user's earlier aversion to blue while retaining Obsidian/Porcelain identity and scientific status distinctions. Verify contrast for every state. |
| LF-10 | P2 | Landing screenshots and src/components/cinema/SceneTextOverlay.tsx:133. Opening typography remains sans despite the new editorial tokens. Large opaque panels compete with scene composition. The proof section is absent from the eight-chapter index. | Compose opening typography and chapter panels around each camera scene. Integrate the proof specimen into the narrative and navigation. Preserve immediate product comprehension, legible mobile text and easy workspace entry. |
| LF-11 | P2 | Dashboard/history/results screenshots. The dashboard spends most of the first viewport on a large console and explanatory diagram. Mobile question actions occupy nearly the entire first screen. History adds a large zero-run chart above two empty-state sections. | Prioritize the question and next useful action. Move the explanatory guide into progressive disclosure. Keep one clear archive empty-state action and let populated archives earn analytics. Establish a consistent heading and spacing hierarchy across account, discovery and results. |
| LF-12 | P2 | src/pages/app/ResearchSynthesisPage.tsx:342 and citations below the summary. Editorial treatment is confined to one paragraph inside stacked cards. | Develop a reading layout with directly associated source previews, clearly differentiated limitations and stable source inspection. Long summaries, partial results and abstracts-only evidence need dedicated visual review. Preserve existing API contracts and verification status semantics. |
| LF-13 | P2 | src/components/workspace/EvidenceSpineDiagram.tsx:21,57,162 and dashboard/auth copy. Broad guarantees and implementation terminology such as persisted MongoDB records appear in product UI. | Replace guarantees with accurate descriptions of checks and limitations. Shorten labels and remove internal implementation language. Let explicit selection control the evidence guide, with equivalent keyboard/touch behavior. |
| LF-14 | P2 | src/motion/tokens.ts and src/index.css panel styles. Existing transitions frequently bypass new tokens, width transitions remain, and panel unmounts skip exits. | Establish shared entrance/exit/hover/focus timing for actual product states. Audit interruption and reduced motion. Remove duplicate choreography and unused plugin imports where supported by call-site review. Recheck the main-bundle warning. |

## Suggested execution sequence

1. Resolve LF-01/LF-02 and the keyboard/composer/header defects in LF-03 through LF-05. These have precise reproductions.
2. Optimize film delivery and settle evidence/mobile overlay behavior in LF-06 through LF-08.
3. Apply the shared color/typography system and refine landing composition in LF-09/LF-10.
4. Refine dashboard, archive and evidence reading in LF-11 through LF-13.
5. Finish motion consistency and cross-device verification in LF-14. Use Bit's feedback to test specific visual alternatives against readability, access, performance and evidence accuracy.

The next browser pass should add populated archives covering every status, long summaries, long handles, slow connections, keyboard-only use and physical mobile devices. Current screenshots establish the baseline. They do not establish those future acceptance conditions.

## Screenshot index

Public screenshots use the existing local backend. Files containing fixture in their names use test API responses and demonstrate interface behavior only.

- [Desktop opening](living-folio-takeover/landing-1440.png)
- [Mobile opening](living-folio-takeover/landing-390.png)
- [Mobile cinematic chapter](living-folio-takeover/film-390.png)
- [Desktop dashboard with fixtures](living-folio-takeover/dashboard-fixture-1440.png)
- [Tablet dashboard overflow with fixtures](living-folio-takeover/dashboard-fixture-768.png)
- [Mobile dashboard with fixtures](living-folio-takeover/dashboard-fixture-390.png)
- [Command palette with fixtures](living-folio-takeover/commands-fixture-1440.png)
- [Mobile source inspection with fixtures](living-folio-takeover/trace-fixture-390.png)
- [Results reader with fixtures](living-folio-takeover/results-fixture-1440.png)
- [Archive empty state with fixtures](living-folio-takeover/history-fixture-1440.png)
- [Interaction and layout observations](living-folio-takeover/observations.json)
- [Network, modal and overflow measurements](living-folio-takeover/extra-observations.json)

The complete 38-image capture set is also available locally under /Users/siva/.codex/visualizations/2026/12/16/01a27eae-c7bb-7451-8665-f75d1131d9af/takeover.

The security advisory statement in CODEX_HANDOVER.md was outside this frontend review and has not been revalidated.
