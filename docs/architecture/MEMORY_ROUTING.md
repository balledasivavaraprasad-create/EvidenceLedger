# EvidenceLedger — Deterministic Memory Routing (`MemoryRouter`)

## 1. Design Principles

- **Zero LLM Calls:** `MemoryRouter` (`backend/app/memory/router.py`) uses deterministic compiled regular expressions and runs in `< 0.01 ms` p99.
- **Fast No-Memory Path:** Standalone scientific questions (`"What is PagedAttention?"`, `"Compare FP8 vs INT4 quantization on H100"`) set `should_read=False`, bypassing MongoDB and Mem0 lookups entirely.
- **Zero Silent Writes:** Ordinary statements (`"I am testing FP8 on H100 today"`) do **not** trigger memory persistence (`explicit_write_intent=False`). Only explicit commands (`"Remember that ..."`, `"Save preference: ..."`, `"Save note: ..."`) or explicit UI/API calls with `confirm_consent=True` write persistent memory.

## 2. Routing Outcomes

| Query Class | `should_read` | `continuity_requested` | `explicit_write_intent` | Categories |
| --- | --- | --- | --- | --- |
| Standalone factual / comparison | `False` | `False` | `False` | `[]` |
| Continuity (`continue previous research`, `what did I find earlier`) | `True` | `True` | `False` | `research_history`, `personal_preferences`, `saved_notes` |
| Preference-cued (`using my preferred metric`) | `True` | `False` | `False` | `personal_preferences`, `saved_notes` |
| Project-scoped run (`has_project_context=True`) | `True` | `False` | `False` | `personal_preferences`, `research_history`, `saved_notes` |
| Explicit preference command (`Remember that ...`) | `False` | `False` | `True` | `personal_preferences` (writes with inferred `key`) |
| Explicit note command (`Save note: ...`) | `False` | `False` | `True` | `saved_notes` |
