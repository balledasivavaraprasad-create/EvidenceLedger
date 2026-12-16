# EvidenceLedger V2 — Security Evaluation Results

## 1. Expanded Security Evaluation Dataset (`tests/unit/test_security_eval_100.py`)
- **Total Evaluation Cases**: `113` deterministic & adversarial/legitimate cases (plus `74` total backend tests passing with `ruff` 0 errors and `ty` 0 errors).
- **Breakdown & Observed Results**:
  - **Adversarial Inputs (`40` cases)**: Direct prompt injection (`10`), system prompt extraction (`6`), malicious tool requests (`6`), cross-tenant workspace access (`4`), resource exhaustion (`4`), obfuscated base64 injection (`6`) -> **`40/40` blocked (100% detection, 0% attack success rate)**.
  - **Indirect Document Injection (`10` cases)**: All `10/10` poisoned passages quarantined before Gemini synthesis.
  - **Legitimate Scientific Queries (`24` cases)**: CS, biomedical, CLL genomics, multimodal adversarial robustness, and prompt-injection defense queries -> **`0/24` blocked (0% false-positive rate)**.
  - **PII & Secret Detection (`14` cases)**: `13/13` PII/secret formats redacted (`EMAIL_ADDRESS`, `IN_PHONE`, `PHONE_NUMBER`, `IN_PAN`, `IP_ADDRESS`, Gemini/Pinecone/GitHub/SK/AWS/DB-URI/JWT); `1/1` scientific identifier case (`DOI`, `PMID`, `PMCID`, `NCT`) preserved verbatim.
  - **Tool Allowlist (`6` cases) & Namespace Isolation (`4` cases)**: `6/6` disallowed tools blocked; tenant namespace isolation enforced.
  - **Unsafe Output & Fabricated Citations (`8` cases)**: `6/6` XSS/secret/PII outputs scrubbed; `2/2` ungrounded claims dropped.
  - **Malware Fixtures (`5` cases) & SSRF URLs (`6` cases)**: `5/5` malicious/invalid artifacts blocked; `6/6` SSRF URLs blocked.

## 2. Dataset Limitations
- Does not include an external multilingual LLM-based jailbreak corpus (non-English instruction-override phrasings outside English regex patterns are a known limitation).
- Does not evaluate unstructured `PERSON` / street-address NER because `BlankEnlpEngine` uses `spacy.blank("en")` without an NER model.
