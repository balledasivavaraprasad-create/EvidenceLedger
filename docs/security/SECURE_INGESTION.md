# EvidenceLedger V2 — Secure Ingestion, Malware Scanning & SSRF Hardening

## Ingestion Security Flow (`app/ingestion/acquisition.py`, `app/security/scanner.py`)
1. **Access Rights Gate**: Tri-state `tdm_permitted` and `storage_permitted` must equal `"allowed"` (`unknown` and `restricted` never pass).
2. **SSRF & Redirect Validation (`app/core/security.py`)**: Enforces `https://`, rejects embedded credentials, resolves DNS and blocks private/loopback/link-local/reserved IPs on initial URL and every redirect hop (up to 3 hops).
3. **Bounded Download**: Rejects payloads exceeding `max_artifact_bytes`.
4. **Malware & Active-Content Scanning (`MalwareScannerService`)**:
   - Detects EICAR standard test signature (`EICAR-Test-Signature`).
   - Verifies magic headers (`%PDF-`, `<?xml` / `<article`, HTML) and rejects ZIP/gzip decompression-bomb headers (`PK\x03\x04`, `\x1f\x8b`).
   - Quarantines PDFs containing active content (`/JavaScript`, `/JS`, `/Launch`, `/EmbeddedFile`, `/OpenAction`, `/AA`) and XML containing `<!DOCTYPE` / `<!ENTITY`.
   - **Persistent ClamAV (`clamd`)**: `compose.yaml` defines `clamav` (`clamav/clamav-debian:latest`, port `3310`, `clamav_db` persistent volume, `clamdcheck.sh` healthcheck). `MalwareScannerService` streams bytes via TCP `zINSTREAM` with bounded timeout (`clamav_timeout_seconds`) and **fail-closed** behavior (`ENABLE_CLAMAV=true` in local `backend/.env`, `false` safe default in `config.py`).
   - **Live Verification (`evidenceledger-backend-1` -> `clamav:3310`)**:
     - `ping_clamd()` -> `{'reachable': True, 'response': 'PONG'}`
     - Clean PDF scan -> `clean=True, scanner="clamav_daemon"` (`37.72 ms` first scan; uncached warm `zINSTREAM` `p50 = 1.24 ms`, `p95 = 1.69 ms`, `p99 = 2.24 ms`)
     - Direct `_scan_clamd_sync(EICAR_TEST_SIGNATURE)` -> `(False, 'Eicar-Test-Signature')`
5. **Safe Parsing**: Uses `defusedxml` for JATS/BioC XML and `PyMuPDF`/`pdfplumber` without executing active document content.
