# EvidenceLedger — Memory Data Model & MongoDB Authority

## 1. Collections & Indexes

Defined in `backend/app/models/memory.py` and `backend/app/repositories/indexes.py`:

### `memories` Collection (`MemoryRecordDocument`)

| Field | Type | Purpose |
| --- | --- | --- |
| `memory_id` | `str` (unique index) | Canonical EvidenceLedger memory identifier |
| `owner_user_id` | `str` (compound indexed) | Strict tenant/user ownership boundary |
| `category` | `personal_preferences \| research_history \| saved_notes` | Logical memory category |
| `key` | `str \| None` | Optional preference key (e.g. `preferred_metric`) for deterministic supersession |
| `content` / `sanitized_content` | `str` | Sanitized user memory text (never raw PII/secrets) |
| `source_run_id` / `project_id` | `str \| None` | Provenance link to originating research run or project |
| `consent_source` | `explicit_ui \| explicit_api \| explicit_prompt_command` | Auditable consent origin |
| `mem0_id` | `str \| None` | External Mem0 vector identifier for cascade updates/deletes |
| `status` | `active \| superseded \| deleted` | Lifecycle state |
| `superseded_by` | `str \| None` | New `memory_id` that replaced an older conflicting preference |
| `pii_redacted` / `redaction_count` | `bool` / `int` | Audit count of PII/secret redactions performed before storage |
| `expires_at` | `datetime \| None` (TTL index, `expireAfterSeconds=0`) | Automatic MongoDB TTL expiration |

### `memory_settings` Collection (`MemorySettingsDocument`)

- Unique index on `owner_user_id`.
- Stores `memory_enabled`, `allow_preference_memory`, `allow_research_continuity`, `allow_saved_notes`, `retention_days` (default `180`), and `updated_at`.

## 2. Deterministic Conflict Supersession

When `MemoryRepository.create_memory` persists an active memory with a non-empty `key` (such as `preferred_metric` or `preferred_hardware`), any existing `active` record for `(owner_user_id, category, key)` is atomically marked `status="superseded"` with `superseded_by=new_memory_id`, and its `mem0_id` is deleted from Mem0.
