# Interaction and iconography delivery

Branch codex/interaction-engineering, built on codex/living-folio-visual.

## Implemented

- Added a delegated InteractionLayer with route-scoped GSAP cleanup. It enhances native controls while preserving immediate navigation, submission and execution.
- Shared tokens drive 100ms press, 180ms hover, 260ms control and 340ms panel feedback. Disabled controls remain stationary. Focus and error styles preserve readable contrast.
- Landing CTA magnetism is limited to fine-pointer desktop input and four horizontal/three vertical pixels. Pointer exit returns the control to its resting position. Glass highlights update once per animation frame while the pointer moves over designated surfaces.
- SelectionGroup provides one moving indicator for Quick/Deep research, using interruptible GSAP motion and resize observation. Its original domain icons also update the research submission control.
- Native disclosures expand and collapse from their current measured height. Repeated activation reverses the destination, and closing returns focus to the summary when needed. Reduced motion uses immediate native toggling.
- Source drawers now share spatial entrance and exit movement. Desktop panels move horizontally and mobile sheets vertically. Command surfaces and citation popovers retain native focus, Escape and outside-dismissal behavior with matched exit feedback.
- Buttons, password visibility changes, inserted command results, validation messages and real success notices receive bounded feedback. Completed execution-stage checkmarks draw once when rendered. Existing backend events continue to determine status.
- Exact matching claim text is highlighted inside retrieved source text. Existing table-cell mapping remains intact. Highlighting does not infer verification or manufacture source text.
- Reading surfaces stay stable. Motion is attached to controls, state changes, selection and disclosure, with keyboard/touch equivalents and live reduced-motion handling.

The implementation retains the established layout, palette, typography, responsive film assets and existing React/GSAP stack. Backend and package manifests are unchanged.

## Icon family evaluation

| Family | License/source | Decision |
| --- | --- | --- |
| Lucide | [ISC, with MIT notices for Feather-derived icons](https://lucide.dev/license) | Primary family. Existing dependency, 24-unit geometry and broad symbol coverage fit the current product. Standardized application icons through one import facade and a 1.5-unit stroke policy. |
| Phosphor | [MIT React package](https://github.com/phosphor-icons/react/blob/master/LICENSE), with multiple weights and tree-shaking | Attractive weight choices, but replacing the established family would add package and mapping work without a demonstrated bundle advantage. |
| Iconoir | [MIT, React and other frameworks](https://iconoir.com/docs/faq) | Fine linear aesthetic. Retaining the current family avoids a second geometry system and package. |
| Tabler | [MIT, 24-unit grid](https://tabler.io/icons) | Strong symbol breadth. Its similar geometry offers limited advantage over the installed primary family for these controls. |
| Hugeicons | [MIT renderer and free packs, separate paid packs](https://github.com/hugeicons/hugeicons) | Broad coverage, but the renderer/pack model introduces another icon pipeline. |
| Animate Icons | [MIT package and animation-controller API](https://www.npmjs.com/package/@animateicons/react) | Evaluated as an animated alternative. Existing GSAP/CSS state handling supplies the required behavior without another icon animation API. |

All application icon imports now pass through src/components/icons/index.tsx. Standard navigation and security symbols remain recognizable. Brand marks and scientific charts remain distinct from control icons.

Ten original SVG symbols were authored on a 24-unit grid with matching caps, joins and optical spacing. They represent claim/evidence relationships, provenance, verification, hybrid retrieval, orchestration, contextual memory, Quick Research, Deep Research, comparison and traceability. The icons are used in research controls, discovery, evidence guides, source inspection, memory and navigation. Decorative sparkle symbols were removed.

Icon movement includes bounded control-state reveals, search focus feedback, selector movement, disclosure chevrons, actual loading spinners and completion strokes. Icons do not all run continuously.

## Browser recordings

Both recordings use clearly named UI test fixtures. Research findings and source text shown in these clips demonstrate UI behavior, rather than live provider execution.

- [Desktop workflow, approximately 9 seconds](interaction-engineering/workspace-1440-fixture.webm)
- [Mobile workflow, approximately 9 seconds](interaction-engineering/workspace-390-fixture.webm)

They show question entry, repeated profile selection, example disclosure, command search/dismissal, citation preview and evidence inspection.

Screenshots show the [desktop controls](interaction-engineering/workspace-1440.png), [mobile controls](interaction-engineering/workspace-390.png), [desktop source drawer](interaction-engineering/evidence-1440.png) and [mobile source sheet](interaction-engineering/evidence-390.png).

## Verification

- Targeted interaction tests passed for rapid disclosure reversal, moving-indicator alignment, reduced-motion toggling, command focus containment and IME input.
- The final regression run passed lint, TypeScript, 15 unit tests, production build and all six Playwright scenarios. Existing axe checks cover landing, authentication, dashboard, comparison and command palette.
- Desktop and mobile recordings recorded no JavaScript page errors or document overflow.
- Exact source highlighting produced one matching highlighted span at each recorded width.
- Magnetic feedback measured approximately -3.94px horizontal/-0.63px vertical while hovered and returned to the identity transform after release.
- Opening mobile film loading remains 14 frames and 456,874 transferred bytes. Reduced-motion mode requests zero film frames.
- Main JavaScript build output is 544.32 kB, approximately 177.64 kB gzip. Vite's existing chunk-size warning remains.
- A final icon CSS correction lets a completed entry animation yield to subsequent hover feedback. It changes animation fill behavior, with no application-state changes.

See [targeted output](interaction-engineering/targeted.txt), [final regression output](interaction-engineering/regression.txt) and [browser measurements](interaction-engineering/observations.json).

## Remaining limits

Physical device GPU pacing and Safari/Firefox-specific discrete transition behavior require device review. Native modal/popover semantics preserve dismissal and focus where discrete exit transitions are unsupported, while the visual exit can be immediate. Headless workflow recordings establish behavior rather than a physical-device frame-rate guarantee.

Live authenticated provider execution was outside fixture-based browser verification. The build warning remains. Production deployment and merging into main await approval.
