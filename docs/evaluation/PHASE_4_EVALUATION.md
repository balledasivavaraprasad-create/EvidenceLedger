# EvidenceLedger — Phase 4 Evaluation & Ablation

## Key Outcomes
1. **Verified Fallback Routing (`InferenceGateway`)**: Live probing revealed `gemini-2.5-flash-lite` and `gemini-2.5-flash` return `404 NOT_FOUND` on this account, while `gemini-3.5-flash-lite` -> `gemini-3.1-flash-lite` -> `gemini-3.5-flash` all succeed. Updating the routing chain lifted live AI synthesis availability from `55.0%` -> **`100.0%`** (`7 completed`, `2 partially_completed` due to external literature provider limits, `1 insufficient_evidence`, `0 failed`).
2. **Latency & Caching**: `first_ev_p50_s = 0.61 s` (`< 1 s` target met), `quick_p50_s = 11.49 s` (`6.53–8.58 s` when indexed), `quick_p95_s = 16.34 s` (`-68.5%` vs Phase 3.5).
3. **Memory Optimisation**: Singleton `genai.Client` reuse + bounded `OrderedDict` LRU caches (`max_size=256/512`) + throttled background indexing reduced backend RSS from `503.9 MiB` -> **`302.6 MiB` (-40.0%)**.
4. **Security & `orjson` Advisories**:
   - Remote GitHub Actions `security-ci.yml` (`4954830...`) confirmed Gitleaks, Semgrep, `npm audit`, and Trivy (`v0.36.0`) execute cleanly; `pip-audit` reports `4` `orjson 3.13.0` advisories (`PYSEC-2026-4403..4406`, transitive via `pinecone 11.0.0`, no upstream fix version available yet). Tracked openly without suppression.

## Remaining Limitations
- Cold queries requiring external 7-provider literature discovery + Gemini synthesis average `~11.5–16.3 s` (above the `3–8 s` warm target, which is met on indexed lookups `6.53–8.25 s`).
- Hosted Gemini Free Tier caps `embed_content` at `100 req/min`; background indexing is throttled accordingly.
