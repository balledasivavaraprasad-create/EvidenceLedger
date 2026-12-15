# EvidenceLedger — Phase 3 Evaluation & Ablation Report

## Ablation Summary (Phase 2 Baseline vs Phase 3 Harness)

| Capability | Phase 2 Baseline | Phase 3 Harness | Measured Effect |
|---|---|---|---|
| **Execution Durability** | `asyncio.create_task` (lost on restart) | MongoDB atomic leases + heartbeats + checkpoints | Container restart (`0.98 s`) reclaimed & completed run (`attempts=2, checkpoints=6`) |
| **Query & Planning** | Always 2-variant linear flow; duplicate Gemini call | 9 intents, constraints, simple vs multi-dim planner | Simple lookup runs in 1 pass; eliminates redundant `~6.19 s` Gemini query call |
| **Token Accounting** | `prompt_tokens=0` (untracked) | `TokenBudgetManager` + Gemini `usage_metadata` | Exact measured tokens (`5,381` quick / `6,677` deep) + budget enforcement |
| **Context Engineering** | Raw passage concatenation | `ContextAssembler` (dedup, section priority, qualifier compression) | Preserves numbers/units/negations under `6K`/`12K` token caps (`736` tokens on 5-passage multi-domain set including `<untrusted_source_document>` wrappers) |
| **Claim Verification** | `passage_id in passage_map` only | Numerical + condition + lexical verification + bounded repair (`<=2`) | `verify_claims_and_repair` (`0.154 ms`) repaired 1 mis-cited claim, removed 1 fabricated `12.5x` claim, preserved contradictory claim (`1` repaired live in Quick run) |
| **Tool Governance** | Direct method calls in orchestrator | `ResearchToolRegistry` + NeMo execution rail + budgets + timeouts | Blocks disallowed tools (`execute_shell`), enforces schemas & budgets |

## Remaining Limitations
1. When an upstream external literature provider times out during a run, `status` reports `partially_completed` with `provider_failures` transparently rather than hiding the failure.
2. When Gemini returns transient `5xx` errors after 1 retry, `synthesize_and_verify` degrades to `partially_completed` with retrieved citations preserved.
3. Semantic claim verification uses deterministic numerical, condition, and lexical overlap checks rather than per-claim LLM entailment calls to keep verification latency under `1 ms` and avoid extra LLM cost.
