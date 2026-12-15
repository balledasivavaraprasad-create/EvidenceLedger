# EvidenceLedger V2 — Microsoft Presidio Privacy & Secret Redaction

## Implementation (`app/security/privacy.py`, `app/security/secrets.py`)
- **Pinned Versions**: `presidio-analyzer==2.2.366`, `presidio-anonymizer==2.2.366`, `spacy==3.8.21`.
- **Singleton Reuse**: `get_privacy_service()` initializes `AnalyzerEngine` (with `BlankEnlpEngine` using `spacy.blank("en")` — zero external model download) and `AnonymizerEngine` once per process (`69.5 ms` cold init; `1.17 ms` warm p50).
- **Custom Indian Recognizers**:
  - `IN_PAN`: `[A-Z]{5}[0-9]{4}[A-Z]`
  - `IN_AADHAAR`: 12-digit recognizer with **Verhoeff checksum validation** (`is_valid_verhoeff`), preventing false positives on random 12-digit numbers.
  - `IN_PHONE`: `(?:\+91[\s-]?)?[6-9]\d{9}` with phone context.
- **Scientific Allowlist Protection**: `_protected_spans` preserves `DOI`, `PMID`, `PMCID`, `arXiv` IDs, `NCT` trial IDs, and quantitative units (`347 tokens/s`, `-6 mm Hg`).
- **Outbound Boundaries Protected**: `UnifiedResearchOrchestrator` (before query understanding, search, and synthesis), `EmbeddingService` (before Gemini and Pinecone Inference embeddings), and `scrub_user_pii` (`app/ingestion/guardrails.py`).
