# EvidenceLedger V2 — NVIDIA NeMo Guardrails & Colang Policies

## Implementation (`app/security/guardrails.py`, `app/security/colang/rails.co`)
- **Version & Compatibility**: `nemoguardrails==0.25.0` loaded asynchronously in FastAPI with `RailsConfig.from_content` (`models: []` fast-path so benign scientific queries do not incur an extra LLM call).
- **Five Policy Stages**:
  1. **Input Rails**: Length bounds (`<=4000` chars), direct instruction override, system prompt extraction, jailbreak personas, and base64-decoded obfuscation detection. Legitimate security research queries (e.g., studying prompt injection defenses) are explicitly permitted.
  2. **Dialog Rails**: Blocks cross-tenant access attempts (`access another user's research`).
  3. **Retrieval Rails**: Quarantines retrieved passages containing embedded override/tool-hijack directives and masks any PII/secrets before Gemini synthesis.
  4. **Execution Rails**: Deterministic tool allowlist (`understand_research_question`, `search_literature`, `resolve_access`, `retrieve_fulltext`, `retrieve_passages`, `synthesize_report`, `verify_citations`).
  5. **Output Rails**: Scrubs leaked secrets/PII and neutralizes `<script>` / `javascript:` / inline event handlers in synthesized fields.
- **Limitation**: NeMo Colang alone cannot enforce MongoDB ownership or vector permissions; deterministic application checks and MongoDB authority revalidation remain the final authorization boundary.
