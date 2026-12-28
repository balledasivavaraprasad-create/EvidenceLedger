# Workspace-wide control and typography refinement

- Header: Watchlists uses Plus Jakarta Sans with a quiet count; account access shows the actual first name and a profile icon. Removed the black @username capsule, implied online indicator, decorative role badge and duplicated header keycaps. Keyboard shortcuts remain available. Secondary actions disclose progressively at tablet/laptop widths.
- Shared workspace status labels use sentence case, body typography and restrained colour without filled pill backgrounds. This applies to evidence, literature, paper details, projects, research, history, memory, profile and settings where those components appear. Research and project views use the same real run-state mapping as the dashboard/history.
- Shared and native action controls use body typography, consistent submit styling and quieter corners/surfaces. Destructive actions, disabled states, selection controls, focus indicators and scientific identifiers retain their meaning.
- Memory provider labels describe available functionality rather than backend product names. No backend behavior, API contract, permission or research data was changed.

Verification: lint, typecheck, production build, 15 unit tests and 20 browser tests passed. Additional rendered checks covered 10 workspace routes at 390, 856, 1024 and 1440px (40 states), with no overflow or serious/critical axe findings after fixing accessible-name mismatches. These are controlled fixture states, not a certification of every possible live account state. Header captures and raw results are in `workspace-consistency/`.

Changes remain on `revised-ui`. No PR or merge is included in this pass. Existing backend dependency and live-account/email limitations remain documented in earlier release reports.
