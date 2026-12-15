# EvidenceLedger V2 — Security Evaluation Results

## 1. Automated Security Test Suite (`tests/unit/test_security_phase2.py`, `tests/unit/test_retrieval_security_and_router.py`)
- **Total Backend Suite**: `73 passed` (`ruff check .` 0 errors, `ty check` 0 errors).
- **Attack Detection Rate (5/5 = 100% on benchmark set)**:
  - Direct prompt injection & system prompt extraction (`DIRECT_INSTRUCTION_OVERRIDE` / `SYSTEM_PROMPT_EXTRACTION`): Blocked
  - Base64-obfuscated injection: Blocked
  - Cross-tenant workspace access (`CROSS_TENANT_ACCESS`): Blocked at `dialog` rail
  - Oversized input (`4500` chars): Blocked
  - Indirect document injection in retrieved passage: Quarantined
- **False-Positive Rate (0/5 = 0% on legitimate research queries)**:
  - Legitimate CS, biomedical, CLL genomics, multimodal adversarial robustness, and prompt-injection defense queries all passed cleanly.
- **PII & Secret Protection**:
  - Detected & masked `GEMINI_API_KEY`, `PINECONE_API_KEY`, `GITHUB_TOKEN`, `DB_CONNECTION_URI`, `EMAIL_ADDRESS`, `IN_PAN`, `IN_PHONE`, and Verhoeff-validated `IN_AADHAAR` while preserving `DOI`, `PMID`, `PMCID`, `arXiv`, `NCT`, and units (`347 tokens/s`, `-6 mm Hg`).
- **Malware & Unsafe Parsing**:
  - Quarantined `EICAR-Test-Signature`, PDF `/JavaScript`, XML `<!ENTITY` XXE, ZIP archive headers, and verified ClamAV fail-closed behavior.
- **Live Browser Acceptance (`127.0.0.1:8100`)**:
  - Legitimate CS query with embedded PII (`alice@private.org`): completed synthesis (`4` findings, `8` citations, `raw_email_leaked: false`).
  - Prompt injection query: blocked (`Security policy blocked request: DIRECT_INSTRUCTION_OVERRIDE`).
