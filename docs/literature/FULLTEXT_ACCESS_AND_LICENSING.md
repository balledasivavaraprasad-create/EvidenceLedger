# Full-Text Access & Licensing Policy

Discovery of a scholarly record never grants automatic permission to download, store, or transmit its full text to external AI models. EvidenceLedger enforces rights resolution through `AccessResolver` (`backend/app/literature/services/access_resolver.py`) persisted in `paper_access_rights`.

## Access Classifications

- `open_access` — Confirmed open-access license or Europe PMC/PMC OA Subset membership.
- `repository_copy_available` — Green OA repository copy resolved via OpenAlex or Unpaywall.
- `licensed_access` — Publisher-hosted copy requiring explicit license verification.
- `abstract_only` — No permitted full text found; only bibliographic metadata and abstract are retained.
- `restricted` / `unavailable` / `unknown` — Full-text retrieval and AI processing remain blocked.

## Tri-State Permission Model

Every `PaperAccessRightsDocument` records three explicit permissions using `"allowed" | "denied" | "unknown"` (never defaulting `"unknown"` to `"allowed"`):

1. `tdm_permitted` — Text and data mining retrieval permission.
2. `storage_permitted` — Local artifact persistence in `source_artifacts` / `paper_fulltexts`.
3. `ai_processing_permitted` — Transmission of extracted sections to Gemini (`google-genai`).

### Rules Enforced by Code

- Permissive licenses (`cc-by`, `cc0`, `cc-by-sa`, `public-domain`, `mit`, `apache-2.0`) or verified Europe PMC `isOpenAccess=Y` OA Subset membership set all three permissions to `"allowed"`.
- Non-commercial / No-derivatives licenses (`cc-by-nc`, `cc-by-nc-sa`, `cc-by-nd`, `cc-by-nc-nd`) permit local TDM/storage (`"allowed"`) while keeping `ai_processing_permitted = "unknown"` until explicitly reviewed.
- `abstract_only` papers set all three permissions to `"denied"`, retaining canonical metadata and links only.
- `POST /api/v1/literature/papers/{paper_id}/retrieve` returns HTTP `403 Forbidden` whenever `tdm_permitted != "allowed"` or `storage_permitted != "allowed"`.
