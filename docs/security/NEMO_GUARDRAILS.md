# EvidenceLedger V2 — NVIDIA NeMo Guardrails & Colang Policies

## Honest Implementation Architecture (`app/security/guardrails.py`, `app/security/colang/rails.co`)
- **NeMo Package**: `nemoguardrails==0.25.0`. `RailsConfig.from_content` parses and validates `colang/rails.co` (`models: []`).
- **Runtime Enforcement Distinction**: `LLMRails.generate_async()` is **not** invoked on every request to avoid adding an extra LLM round-trip and model cost. Instead, `NeMoGuardrailsService` enforces **deterministic Python policies** (`evaluate_input`, `evaluate_retrieval_passages`, `evaluate_tool_execution`, `evaluate_output`) across all 5 rail stages in `< 1 ms`.
- **Capabilities**:
  - Input & Dialog: length bounds (`<=4000`), direct instruction override, system prompt extraction (`system/hidden/developer prompt/instructions`), jailbreak personas, base64-decoded obfuscation, cross-tenant access, while permitting legitimate security research.
  - Retrieval, Execution & Output: quarantines indirect document injections, enforces deterministic tool allowlist, strips `<script>`/`javascript:`/`on*=`, and scrubs PII/secrets.
- **Limitation**: Pattern-based deterministic rails do not catch novel non-English or paraphrased semantic jailbreaks; MongoDB ownership and Pinecone server-controlled namespaces remain the final authorization boundary.
