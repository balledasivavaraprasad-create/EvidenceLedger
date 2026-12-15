# EvidenceLedger V2 — Microsoft Presidio Privacy & Secret Redaction

## Implementation & Coverage Audit (`app/security/privacy.py`, `app/security/secrets.py`)
- **Pinned Versions**: `presidio-analyzer==2.2.366`, `presidio-anonymizer==2.2.366`, `spacy==3.8.21`, `en_core_web_sm==3.8.0` (pinned wheel in `pyproject.toml` and `uv.lock`).
- **Contextual NER (`SpacyNlpEngine`)**:
  - Loads `en_core_web_sm` at singleton initialization (`ner_model_loaded=True`), with automatic fallback to `_BlankEnNlpEngine` (`spacy.blank("en")`) only if the model wheel is absent.
  - **Detected (Pattern + NER)**: `EMAIL_ADDRESS`, `IN_PHONE`, `PHONE_NUMBER`, `IN_PAN`, `IN_AADHAAR` (Verhoeff checksum validated), `IP_ADDRESS`, `CREDIT_CARD`, `IBAN_CODE`, `US_SSN`, `PERSON`, `LOCATION`, plus `SecretRedactor` credentials.
  - **Scientific Preservation**:
    - `DOI`, `PMID`, `PMCID`, `arXiv`, `NCT` IDs are allowlisted via `_SCIENTIFIC_ALLOWLIST_PATTERNS` and never masked.
    - Bibliographic context guard (`_BIBLIOGRAPHIC_LINE_RE`) prevents false-masking `PERSON`/`LOCATION` around `et al.`, `authors:`, `cited by`, `published in`, `preprint`, or `proceedings`.
    - Public literature retrieval passages call `sanitize(..., include_ner=False)` (`guardrails.py`) so scientific author names in retrieved papers remain intact while secrets/contact PII are scrubbed.
- **Measured Performance & Memory**:
  - Cold NER init: `341.7 ms`, `+72.8 MiB` RSS delta (local benchmark).
  - Warm container latency (`evidenceledger-backend-1`, 50 iterations): `p50 = 1.68 ms`, `p95 = 2.27 ms`, `p99 = 2.70 ms`.
- **Startup Warmup**: `PrivacyProtectionService.__init__()` runs a single `"warmup@example.com"` pass so `tldextract`, `phonenumbers`, and `en_core_web_sm` initialize once at startup.
