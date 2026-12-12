# EvidenceLedger — GitHub Workflow & Branching Strategy

This document defines the branching, commit, pull-request, and integration workflow for **EvidenceLedger** starting from the preserved `landing` release branch.

---

## 1. Branch Architecture

### Protected & Baseline Branches

| Branch | Purpose | Rules |
| :--- | :--- | :--- |
| `main` | Stable, verified release baseline across the platform | Never commit directly. Updated strictly via reviewed PRs once milestones stabilize. |
| `landing` | Completed interactive landing page milestone (`v0.1`) | Preserved visual baseline; only accepts targeted landing fixes until integrated cleanly into `main`. |

### Feature Branch Naming Convention

Every independently developed major vertical feature receives its own scoped branch:

- **Frontend branches (`frontend/<feature-name>`):**
  - `frontend/authentication`
  - `frontend/paper-explorer`
  - `frontend/results`
  - `frontend/comparison`
  - `frontend/watchlists`

- **Backend branches (`backend/<feature-name>`):**
  - `backend/authentication`
  - `backend/source-ingestion`
  - `backend/paper-registry`
  - `backend/evidence-extraction`
  - `backend/comparability`
  - `backend/search`
  - `backend/watchlists`

Do **not** create separate feature branches for trivial styling tweaks, small copy updates, or one-line bug fixes; group cohesive minor fixes onto the owning feature branch or a short `chore/<topic>` / `fix/<topic>` branch.

---

## 2. Feature Branch Workflow

1. Sync your local baseline (`main`, or `landing` before the initial `landing -> main` PR):
   ```bash
   git fetch origin
   git checkout -b frontend/<feature-name> origin/main
   ```
2. Keep frontend and backend concerns strictly separated:
   - `frontend/*` commits touch `src/`, UI components, client routing/state, and API client contracts.
   - `backend/*` commits touch backend services, ingestion workers, schemas, migrations, and API tests.
   - Never mix unreviewed backend prototypes into `frontend/*` branches or vice versa.
3. Rebase cleanly or merge latest `origin/main` before opening a Pull Request so diffs remain minimal and conflict-free.

---

## 3. Commit Message Convention

Follow **Conventional Commits**:

```text
<type>(<scope>): <short imperative summary>
```

Allowed types:
- `feat`: user-facing capability or new module (`feat(landing): ...`, `feat(results): ...`)
- `fix`: bug fix or visual/regression fix (`fix(cinema): prevent mobile frame clipping`)
- `perf`: animation, canvas, or query performance optimization
- `docs`: architecture, design tokens, workflow, or API specifications
- `refactor`: structural cleanup without behavior change
- `test`: unit, integration, or browser verification specs
- `chore`: build config, `.gitignore`, Git LFS, or dependency updates

Keep commits focused, atomic, and free of generated artifacts (`dist/`, `node_modules/`, `.env`, `.DS_Store`, or credentials).

---

## 4. Pull Request & Review Process

Before opening a Pull Request against `main` (or an integration branch):

1. Verify zero untracked secrets or `.env` files (`git status`, `git diff --check`).
2. Confirm clean static & production builds:
   - Frontend: `npx tsc --noEmit` and `npm run build` pass with exit code `0`.
   - Visual/motion changes: inspect Desktop (`1440×900`), Tablet (`834×1194`), Phone (`375×812`), and `prefers-reduced-motion: reduce` with zero console errors.
   - Backend (when added): run configured unit/integration test suites and schema checks cleanly.
3. Summarize the scope, verified checks, linked issues/docs, and any API/schema contract changes in the PR description.
4. Require at least one review before merging. Never force-push shared branches (`main`, `landing`, or active integration branches).

---

## 5. Merge Strategy & Stability of `main`

- **Squash and Merge** feature PRs (`frontend/*`, `backend/*`) into `main` so `main` maintains a linear, readable commit per completed feature.
- **Merge Commit** (or fast-forward preserve) for milestone integration branches such as `landing -> main` when retaining milestone history is desirable.
- **Shared Frontend + Backend Integration:**
  1. Freeze typed API/schema contracts first (OpenAPI / TypeScript schema types) on `main`.
  2. Develop `backend/<feature>` and `frontend/<feature>` in parallel against the contract (frontend uses typed fixtures strictly labeled illustrative until API endpoints merge).
  3. Merge `backend/<feature>` into `main` (passing API/integration tests), then merge `frontend/<feature>` wired to the verified endpoints so `main` stays deployable at every commit.

---

## 6. Large Media Assets (Git LFS)

Large binary video assets (`*.mp4`, such as the 4K cinematic master and mobile stream in `public/videos/impossible-archive/`) are tracked via **Git LFS** (`.gitattributes`).

Contributors cloning the repository should have Git LFS installed:

```bash
git lfs install
git clone https://github.com/balledasivavaraprasad-create/EvidenceLedger.git
git lfs pull
```
