# EvidenceLedger — Backup & Recovery Runbook (Phase 6F)

## 1. Authoritative vs Derived Data

- **Authoritative:** MongoDB (`evidenceledger` database, 22 collections including `papers`, `source_artifacts`, `document_chunks`, `evidence_records`, `research_runs`, `users`, `memories`, `memory_settings`) and `artifact_data` volume.
- **Derived:** Pinecone indexes (`evidenceledger-dense-v1`, `evidenceledger-sparse-v1`, and `mem0-personal-memory` namespace) can be rebuilt from MongoDB canonical records.

## 2. Verified Backup & Restore Drill (Phase 6F)

Executed against live `evidenceledger-mongodb-1`:
- `mongodump --db=evidenceledger --archive=/tmp/el_backup_test.archive --gzip`
- `mongorestore --archive=/tmp/el_backup_test.archive --gzip --nsFrom='evidenceledger.*' --nsTo='evidenceledger_restore_drill.*'`
- **Verified Result:** All `22` collections restored cleanly (`BACKUP_RESTORE_COLS: 22 22`), followed by clean drop of the drill database.

## 3. Schedule & Retention

- Daily automated `mongodump` (or Atlas continuous cloud backup) with encrypted off-host storage and 30-day retention.
- Account deletion (`DELETE /api/v1/memories` + user deletion) cascades across MongoDB and Mem0/Pinecone.
