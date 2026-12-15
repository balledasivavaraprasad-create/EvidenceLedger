# EvidenceLedger V2 — Microsoft Presidio Privacy & Secret Redaction

## Implementation & Coverage Audit (`app/security/privacy.py`, `app/security/secrets.py`)
- **Pinned Versions**: `presidio-analyzer==2.2.366`, `presidio-anonymizer==2.2.366`, `spacy==3.8.21`.
- **NLP Engine (`_BlankEnlpEngine`)**: Uses `spacy.blank("en")` (no external NER model download).
  - **Detected**: `EMAIL_ADDRESS`, `IN_PHONE`, `PHONE_NUMBER` (including `(XXX) XXX-XXXX`), `IN_PAN`, `IN_AADHAAR` (Verhoeff checksum validated), `IP_ADDRESS`, `CREDIT_CARD`, `IBAN_CODE`, `US_SSN`, plus `SecretRedactor` credentials.
  - **Preserved**: `DOI`, `PMID`, `PMCID`, `arXiv`, `NCT` IDs, and quantitative scientific units.
  - **Not Detected (Known Limitation)**: Unstructured `PERSON` names and street addresses (`entities=[]` under `spacy.blank("en")`). This prevents false-masking public paper author names, but means private clinical uploads requiring `PERSON`/`LOCATION` masking would need a lightweight NER model (e.g., `en_core_web_sm`) in a future phase.
- **Startup Warmup Fix**: `PrivacyProtectionService.__init__()` runs a single `"warmup@example.com"` pass so `tldextract` / `phonenumbers` compile once at startup (`150.0 ms` cold init) rather than penalizing the first live user request.
