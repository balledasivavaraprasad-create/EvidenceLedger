# CODEX_HANDOVER — EvidenceLedger (`release/living-folio`)

## 1. Summary of Transformation
Implemented **The Living Folio — Obsidian & Porcelain** across the landing page, typography, motion tokens, application shell, research composer, editorial results reader, and archive analytics on cumulative branch `release/living-folio` (branched from `main` at `59f0ebb`), without altering backend contracts or zero-cost deployment constraints.

## 2. Library Evaluation & Component Integration Register
- **beUI** (`Prompt Input` pattern): Adapted into an auto-growing `<textarea>` composer with `Enter` submit / `Shift+Enter` newline in `src/pages/app/DashboardPage.tsx`.
- **Liquid Glass UI** (CSS material adaptation): Replaced GPU-heavy scrolling `backdrop-filter: blur(22px)` + `mask-composite` on animated chapter panels with zero-blur Obsidian & Porcelain surfaces (`src/index.css`), keeping lightweight blur only on desktop static pill nav (`.liquid-glass-pill`) for 60/120fps scroll performance across mobile, Android, and Windows.
- **Transitions.dev** (`Panel Reveal` pattern): Implemented `.el-panel-reveal` (`src/index.css`) with desktop slide-in and mobile bottom-sheet motion in `src/components/workspace/TraceabilityDrawer.tsx` and `src/components/ui/CommandPalette.tsx`.
- **EvilCharts** (chart pattern, zero extra bundle dependency): Built lazy-loaded `src/components/workspace/ArchiveAnalyticsChart.tsx` in `src/pages/app/ResearchHistoryPage.tsx` backed strictly by real run statuses.
- **BoardUI** (`Sidebar` pattern): Added collapsible desktop obsidian rail (`PanelLeftClose`/`PanelLeftOpen`) in `src/components/workspace/AppShellLayout.tsx`.
- **Bencho** (`Chapter Scrubber` pattern): Added hover/focus chapter title labels to `src/components/cinema/SceneProgressIndicator.tsx`.
- **Arc UI** (`Popover` / `Dialog` pattern): Accessible interactive citation toggle in `src/components/cinema/InteractiveProofSpecimen.tsx` (Scene 04 static specimen) and `TraceabilityDrawer.tsx`.
- **Kobra** (`Command Menu` pattern): Built `src/components/ui/CommandPalette.tsx` (`Cmd+K` / `Ctrl+K`) wired to all authenticated workspace routes and Public Folio.
- **HorizonX**: Used strictly as editorial art-direction reference (no restricted assets/code imported).

## 3. Modified & Added Files
- `index.html`: Loads `Newsreader`, `IBM Plex Sans`, and `IBM Plex Mono`.
- `src/index.css`: Obsidian & Porcelain palette (`#101215`, `#22262C`, `#F5F3EE`, `#FCFBF8`, `#ECEAE4`, `#151719`, `#535960`, `#3457A5`, `#28745B`, `#A88B5C`), motion tokens, and `.el-panel-reveal`.
- `src/motion/tokens.ts`: Unified `DURATION` (`instant`, `micro`, `ui`, `panel`, `editorial`, `draw`) and `EASE.folioCss`.
- `src/components/cinema/CinematicFrameCanvas.tsx`, `LiquidGlassPanel.tsx`, `SceneTextOverlay.tsx` (on `main` `59f0ebb`): Viewport-matched `createImageBitmap` decode, frame-budgeted texture uploads, touch pointer-damping skip, and `inert` removal.
- `src/components/cinema/InteractiveProofSpecimen.tsx` & `src/pages/CinematicLandingPage.tsx`: Static PagedAttention (`arXiv:2309.06180`) interactive claim-to-passage specimen.
- `src/components/cinema/SceneProgressIndicator.tsx`: Scrubber chapter label pills.
- `src/components/ui/CommandPalette.tsx` & `src/components/workspace/AppShellLayout.tsx`: Collapsible sidebar and `Cmd+K`/`Ctrl+K` command palette.
- `src/pages/app/DashboardPage.tsx`: Auto-growing composer without decorative blur orbs.
- `src/pages/app/ResearchSynthesisPage.tsx` & `src/components/workspace/TraceabilityDrawer.tsx`: `Newsreader` editorial summary (`max-w-[70ch]`) and `.el-panel-reveal`.
- `src/components/workspace/ArchiveAnalyticsChart.tsx` & `src/pages/app/ResearchHistoryPage.tsx`: Lazy-loaded real run distribution chart.

## 4. Git Branch & Commits (`release/living-folio`)
- `33a3459` — Phase A: Living Folio Obsidian & Porcelain typography and motion tokens
- `801a731` — Phase B: Bencho-inspired chapter scrubber labels on landing progress rail
- `e7721fc` — Phase C: Collapsible Obsidian/Porcelain AppShell and Cmd+K CommandPalette
- `32649a8` — Phase D: Obsidian & Porcelain auto-growing research composer
- `678684e` — Phase E: Newsreader editorial summary and Panel Reveal traceability drawer
- `b89c5b7` — Phase F: Lazy-loaded EvilCharts-inspired archive distribution analytics

## 5. Verification Results (Latest Run on `release/living-folio`)
- `npm run lint` (`oxlint src`): **0 warnings, 0 errors** across 85 files.
- `npm run typecheck` (`tsc -b --pretty false`): **Passed** (exit 0).
- `npm run test` (`vitest run`): **5 test files, 14/14 tests passed**.
- `npm run build` (`tsc -b && vite build`): **Passed** (`ArchiveAnalyticsChart` code-split into `2.32 kB` chunk).

## 6. Remaining Limitations & Codex Next Steps
1. **Browser visual & Playwright E2E pass**: Not re-run on `release/living-folio` in this turn; Codex should run `npm run test:e2e` and inspect screenshots at `1440px`, `768px`, and `390px`.
2. **Inline citation popovers inside `ResearchSynthesisPage`**: Currently citations list passages below the summary; adding per-citation inline popover previews inside `syn.citations` is a clean next polish item.
3. **Security CI `orjson 3.13.0`**: Upstream PyPI still has `3.13.0` as latest (no patched release yet for `PYSEC-2026-4403..4406`).

## 7. Run & Test Instructions
```bash
# Frontend dev & checks
npm install
npm run lint && npm run typecheck && npm run test && npm run build
npm run dev

# Backend checks
cd backend && uv run ruff check . && uv run ty check && uv run pytest tests/unit tests/integration -q
```
