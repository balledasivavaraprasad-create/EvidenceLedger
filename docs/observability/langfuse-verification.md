# Langfuse verification

Credentials are configured only in the ignored local `backend/.env` (mode 0600). No secret values are committed. Render/production configuration has not been changed by this pass.

The backend already traces research runs and stages through OpenTelemetry. The Langfuse v5 default export filter excluded the custom `evidenceledger.backend` scope; the fix composes the SDK default filter with an explicit allowlist for that scope. Unrelated HTTP/database spans remain filtered. Background batching is preserved.

Five actual Crossref searches were executed with the existing `CrossrefProvider`, two returned papers per query. Each trace has a root span and nested RETRIEVER observation with genuine query/source metadata and measured timing. These are local provider verification runs, not production account research completions or LLM generations. No model usage/cost is invented.

Session: `evidenceledger-trace-verification-20261221T051115Z`.

| Topic | Trace | Returned sources |
| --- | --- | --- |
| LLM serving | `b470ec5d95a32dab9cc36ed78a9d5c0b` | 2 |
| Heart failure | `3ce466a30d9ac30368cfc66521140c2f` | 2 |
| Urban heat | `7513556ed62eb18f4099dc623871eb09` | 2 |
| Energy efficiency | `cec979ae7e46f81a11e6e73cf572faa3` | 2 |
| Battery materials | `80c6cd00631ae575cca13c1b5f83648b` | 2 |

Every trace was read back through the Langfuse Observations API. Verified: one parent SPAN, one child RETRIEVER with matching parent ID, nonempty input/output and DEFAULT (successful) level.

An earlier real lookup failed because Crossref returned a null publication year. That attempt remains a genuine error trace. The parser now skips missing/invalid date candidates and preserves partial dates without inventing a year. The five successful searches were rerun after the fix.

Validation: Ruff passes; 11 targeted backend tests pass across telemetry, literature providers, research orchestration and ingestion. Existing dependency deprecation warnings remain.

Current documentation consulted:
- https://langfuse.com/docs/observability/sdk/advanced-features#filtering-by-instrumentation-scope
- https://langfuse.com/docs/observability/best-practices

Deployment limitation: the production Render service needs this code and the three Langfuse environment variables before its custom research spans will appear. The separate route-performance branch remains unchanged.
