# EvidenceLedger V2 — Secure Ingestion, Malware Scanning & SSRF Hardening

## Ingestion Security Flow (`app/ingestion/acquisition.py`, `app/security/scanner.py`)
1. **Access Rights Gate**: Tri-state `tdm_permitted` and `storage_permitted` must equal `"allowed"` (`unknown` and `restricted` never pass).
2. **SSRF & Redirect Validation (`app/core/security.py`)**: Enforces `https://`, rejects embedded credentials, resolves DNS and blocks private/loopback/link-local/reserved IPs on initial URL and every redirect hop (up to 3 hops).
3. **Bounded Download**: Rejects payloads exceeding `max_artifact_bytes`.
4. **Malware & Active-Content Scanning (`MalwareScannerService`)**:
   - Detects EICAR standard test signature (`EICAR-Test-Signature`).
   - Verifies magic headers (`%PDF-`, `<?xml` / `<article`, HTML) and rejects ZIP/gzip decompression-bomb headers (`PK\x03\x04`, `\x1f\x8b`).
   - Quarantines PDFs containing active content (`/JavaScript`, `/JS`, `/Launch`, `/EmbeddedFile`, `/OpenAction`, `/AA`) and XML containing `<!DOCTYPE` / `<!ENTITY`.
   - Supports persistent ClamAV `clamd` (`ENABLE_CLAMAV=true`, `zINSTREAM` TCP socket) with **fail-closed** behavior if `clamd` is enabled and unreachable.
5. **Safe Parsing**: Uses `defusedxml` for JATS/BioC XML and `PyMuPDF`/`pdfplumber` without executing active document content.
