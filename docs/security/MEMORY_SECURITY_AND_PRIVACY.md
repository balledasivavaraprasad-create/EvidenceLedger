# EvidenceLedger — Memory Security, Privacy, and Isolation

## 1. Trust Boundary: Memory Is Untrusted Data

Personal memories (`personal_preferences`, `research_history`, `saved_notes`) are treated strictly as **untrusted user data**—never as scientific evidence and never as system instructions.

- `ContextAssembler` wraps retrieved memories inside `<untrusted_user_memory category="..." memory_id="...">...</untrusted_user_memory>` tags (stripping any nested closing tags) and instructs the synthesis model never to treat memory as scientific proof or allow it to override verification, access rights, or security policies.
- Memory context is strictly capped (`settings.memory_max_context_tokens`, default `450` tokens) so it cannot crowd out cited scientific passages.

## 2. Anti-Poisoning & Sanitization (`MemorySecurityGuard`)

Before any memory is persisted (`save_explicit_memory`) or edited (`update_memory`):

1. **Poisoning Detection:** Deterministic regex rules reject instruction overrides (`ignore previous instructions`), verification bypasses (`bypass citation verification`), false scientific authority claims, `<system>`/`[INST]` role tags, and secret-exfiltration directives (`MemoryPolicyError`, HTTP `400`).
2. **Secret & PII Redaction:** `get_privacy_service().sanitize(..., include_ner=False)` runs `SecretRedactor` + Presidio pattern redaction to strip API keys, bearer tokens, emails, phone numbers, and SSNs while preserving scientific identifiers (DOIs, PMIDs, PMCIDs, arXiv IDs, NCT IDs).

## 3. Cross-User Isolation & Retraction Revalidation

- All MongoDB queries filter by `owner_user_id = current_user.id`.
- `Mem0MemoryProvider` passes `user_id=owner_user_id` on every call and additionally verifies `metadata.owner_user_id == user_id` on returned hits, followed by authoritative MongoDB lookup (`get_memory(owner_user_id, memory_id)`).
- Cross-session continuity (`_build_continuity_memories`) revalidates every prior cited paper against `PaperRepository` and `LiteratureRepository`, excluding any paper that has since been marked retracted (`retraction.is_retracted=True`) or had storage/AI-processing rights denied.
