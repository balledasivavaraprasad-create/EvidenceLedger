# EvidenceLedger V2 — NVIDIA NeMo Guardrails & Colang Policies

## Runtime Architecture (`app/security/guardrails.py`, `app/security/colang/rails.co`)
- **NeMo Package**: `nemoguardrails==0.25.0`. `RailsConfig.from_content` parses and validates `colang/rails.co` (`models: []`, `rails.input.flows: ["el input rail"]`).
- **Real Colang Runtime Execution**: `NeMoGuardrailsService` instantiates `Guardrails(self.rails_config, llm=_GuardFastLLM())` and registers the system action `@action(is_system_action=True) el_check_input_policy`.
  - `await guardrails.evaluate_input_runtime(question)` (invoked in `UnifiedResearchOrchestrator`) executes `await self._rails.generate_async(messages=[{"role": "user", "content": cleaned}])` through the `el input rail` Colang subflow.
  - `_GuardFastLLM` is a zero-network local adapter (`"ALLOW"`) so Colang input flows execute without downloading `fastembed` ONNX models or adding extra external LLM API calls.
- **5-Stage Rail Coverage**:
  - **Input & Dialog**: length bounds (`<=4000`), direct instruction override, system prompt extraction, jailbreak personas, base64-decoded obfuscation, cross-tenant access, while permitting legitimate security research (`40/40` adversarial cases blocked, `0/24` false positives).
  - **Retrieval, Execution & Output**: quarantines indirect document injections (`include_ner=False` on public passages), enforces deterministic tool allowlist, strips `<script>`/`javascript:`/`on*=`, and scrubs PII/secrets.
- **Measured Runtime Overhead (Inside `evidenceledger-backend-1`, 30 iterations)**: `p50 = 4.84 ms`, `p95 = 5.19 ms`, `p99 = 5.35 ms`.
- **Remaining Limitation**: Deterministic + Colang action policies do not evaluate novel non-English or heavily paraphrased semantic jailbreaks without enabling an external judge LLM; MongoDB ownership and Pinecone server-controlled namespaces remain the final authorization boundary.
