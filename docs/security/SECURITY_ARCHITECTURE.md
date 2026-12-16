# EvidenceLedger V2 — Security Architecture

## Central Policy Interface (`app/security/policy.py`)
All Phase 2 controls emit structured `SecurityPolicyDecision` records containing:
- `policy_id`, `stage` (`input | dialog | retrieval | execution | ingestion | output`), `action` (`allow | mask | quarantine | block | review`), `reason_code`, `risk_level`, `policy_version="2.0.0"`, `latency_ms`, and sanitized `audit_metadata` (never raw PII or secrets).

## Layered Fast Path
1. **Deterministic Input & Length Validation** (`NeMoGuardrailsService.evaluate_input`)
2. **Runtime Secret Detection** (`SecretRedactor`: Gemini/Pinecone/GitHub/AWS keys, JWTs, DB URIs, private keys)
3. **Context-Aware PII Masking** (`PrivacyProtectionService` using cached Microsoft Presidio `2.2.366`)
4. **SSRF + File Signature + Malware Scanning** (`validate_outbound_url` + `MalwareScannerService`)
5. **Retrieval & Execution Rails** (`evaluate_retrieval_passages`, `evaluate_tool_execution`, MongoDB authority revalidation)
6. **Output Rail** (`evaluate_output`: secret/PII scrub + XSS/unsafe HTML removal + citation verification)
